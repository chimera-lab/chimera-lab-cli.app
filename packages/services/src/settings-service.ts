/**
 * Settings Service
 *
 * Load and manage repository settings with Zod validation.
 */

import { existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import {
  type RepoSettings,
  type RepoMetadata,
  RepoSettingsSchema,
  RepoMetadataSchema,
} from "@chimera-lab/core";
import type { ZodError, ZodIssue } from "zod";

/**
 * Validation result for settings/metadata
 */
export interface ValidationResult {
  valid: boolean;
  errors: Array<{
    path: string;
    message: string;
  }>;
}

/**
 * Load result with validation info
 */
export interface LoadResult<T> {
  data: T | null;
  validation: ValidationResult;
  raw?: unknown;
}

/**
 * Settings directory name
 */
const SETTINGS_DIR = ".chimera-lab";

/**
 * Settings file names
 */
const SETTINGS_FILE = "settings.json";
const METADATA_FILE = "meta.json";

/**
 * Settings Service
 */
export class SettingsService {
  private readonly repoPath: string;

  constructor(repoPath: string) {
    this.repoPath = repoPath;
  }

  /**
   * Get settings directory path
   */
  getSettingsDir(): string {
    return join(this.repoPath, SETTINGS_DIR);
  }

  /**
   * Check if settings directory exists
   */
  hasSettingsDir(): boolean {
    return existsSync(this.getSettingsDir());
  }

  /**
   * Ensure settings directory exists
   */
  ensureSettingsDir(): void {
    const dir = this.getSettingsDir();
    if (!existsSync(dir)) {
      mkdirSync(dir, { recursive: true });
    }
  }

  /**
   * Load repository settings
   */
  loadSettings(): RepoSettings | null {
    const result = this.loadSettingsWithValidation();
    return result.data;
  }

  /**
   * Load repository settings with validation info
   */
  loadSettingsWithValidation(): LoadResult<RepoSettings> {
    const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
    if (!existsSync(settingsPath)) {
      return {
        data: null,
        validation: { valid: true, errors: [] },
      };
    }

    try {
      const content = readFileSync(settingsPath, "utf-8");
      const raw = JSON.parse(content);
      const result = RepoSettingsSchema.safeParse(raw);

      if (result.success) {
        return {
          data: result.data,
          validation: { valid: true, errors: [] },
          raw,
        };
      }

      return {
        data: null,
        validation: this.formatZodError(result.error),
        raw,
      };
    } catch (e) {
      return {
        data: null,
        validation: {
          valid: false,
          errors: [{ path: "", message: `JSON parse error: ${e}` }],
        },
      };
    }
  }

  /**
   * Format Zod error to ValidationResult
   */
  private formatZodError(error: ZodError): ValidationResult {
    return {
      valid: false,
      errors: error.issues.map((issue: ZodIssue) => ({
        path: issue.path.join("."),
        message: issue.message,
      })),
    };
  }

  /**
   * Save repository settings
   */
  saveSettings(settings: RepoSettings): void {
    this.ensureSettingsDir();
    const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
    writeFileSync(settingsPath, JSON.stringify(settings, null, 2) + "\n");
  }

  /**
   * Load repository metadata
   */
  loadMetadata(): RepoMetadata | null {
    const result = this.loadMetadataWithValidation();
    return result.data;
  }

  /**
   * Load repository metadata with validation info
   */
  loadMetadataWithValidation(): LoadResult<RepoMetadata> {
    const metaPath = join(this.getSettingsDir(), METADATA_FILE);
    if (!existsSync(metaPath)) {
      return {
        data: null,
        validation: { valid: true, errors: [] },
      };
    }

    try {
      const content = readFileSync(metaPath, "utf-8");
      const raw = JSON.parse(content);
      const result = RepoMetadataSchema.safeParse(raw);

      if (result.success) {
        return {
          data: result.data,
          validation: { valid: true, errors: [] },
          raw,
        };
      }

      return {
        data: null,
        validation: this.formatZodError(result.error),
        raw,
      };
    } catch (e) {
      return {
        data: null,
        validation: {
          valid: false,
          errors: [{ path: "", message: `JSON parse error: ${e}` }],
        },
      };
    }
  }

  /**
   * Save repository metadata
   */
  saveMetadata(metadata: RepoMetadata): void {
    this.ensureSettingsDir();
    const metaPath = join(this.getSettingsDir(), METADATA_FILE);
    writeFileSync(metaPath, JSON.stringify(metadata, null, 2) + "\n");
  }

  /**
   * Get a specific setting value
   */
  getSetting<K extends keyof RepoSettings>(key: K): RepoSettings[K] | undefined {
    const settings = this.loadSettings();
    return settings?.[key];
  }

  /**
   * Update a specific setting value
   */
  updateSetting<K extends keyof RepoSettings>(
    key: K,
    value: RepoSettings[K]
  ): void {
    const settings = this.loadSettings() ?? {};
    settings[key] = value;
    this.saveSettings(settings);
  }

  /**
   * Get validation rules from settings
   */
  getValidationConfig(): RepoSettings["validation"] | undefined {
    return this.getSetting("validation");
  }

  /**
   * Get disabled rules
   */
  getDisabledRules(): string[] {
    const validation = this.getValidationConfig();
    return validation?.disabledRules ?? [];
  }

  /**
   * Validate both settings and metadata files
   */
  validate(): { settings: ValidationResult; metadata: ValidationResult } {
    return {
      settings: this.loadSettingsWithValidation().validation,
      metadata: this.loadMetadataWithValidation().validation,
    };
  }

  /**
   * Expand settings with all default values
   */
  expandSettings(): RepoSettings {
    const current = this.loadSettings() ?? {};
    return RepoSettingsSchema.parse({
      ...(current.template ? { template: current.template } : {}),
      validation: {
        disabledRules: current.validation?.disabledRules ?? [],
        ruleConfig: current.validation?.ruleConfig ?? {},
      },
      metadata: current.metadata ?? {},
    });
  }

  /**
   * Expand metadata with all default values
   */
  expandMetadata(): RepoMetadata {
    const current = this.loadMetadata() ?? {};
    return RepoMetadataSchema.parse({
      description: current.description ?? "",
      tags: current.tags ?? [],
      authors: current.authors ?? [],
      createdAt: current.createdAt ?? new Date().toISOString(),
      updatedAt: current.updatedAt ?? new Date().toISOString(),
    });
  }

  /**
   * Minimize settings (remove null/empty/default values)
   */
  minimizeSettings(settings: RepoSettings): Partial<RepoSettings> {
    const result: Partial<RepoSettings> = {};

    if (settings.template) {
      result.template = settings.template;
    }

    if (settings.validation) {
      const validation: RepoSettings["validation"] = {};
      if (
        settings.validation.disabledRules &&
        settings.validation.disabledRules.length > 0
      ) {
        validation.disabledRules = settings.validation.disabledRules;
      }
      if (
        settings.validation.ruleConfig &&
        Object.keys(settings.validation.ruleConfig).length > 0
      ) {
        validation.ruleConfig = settings.validation.ruleConfig;
      }
      if (Object.keys(validation).length > 0) {
        result.validation = validation;
      }
    }

    if (settings.metadata && Object.keys(settings.metadata).length > 0) {
      result.metadata = settings.metadata;
    }

    return result;
  }

  /**
   * Minimize metadata (remove empty values)
   */
  minimizeMetadata(metadata: RepoMetadata): Partial<RepoMetadata> {
    const result: Partial<RepoMetadata> = {};

    if (metadata.description) {
      result.description = metadata.description;
    }
    if (metadata.tags && metadata.tags.length > 0) {
      result.tags = metadata.tags;
    }
    if (metadata.authors && metadata.authors.length > 0) {
      result.authors = metadata.authors;
    }
    if (metadata.createdAt) {
      result.createdAt = metadata.createdAt;
    }
    if (metadata.updatedAt) {
      result.updatedAt = metadata.updatedAt;
    }

    return result;
  }

  /**
   * Save expanded settings
   */
  saveExpandedSettings(): void {
    this.saveSettings(this.expandSettings());
  }

  /**
   * Save minimized settings
   */
  saveMinimizedSettings(): void {
    const current = this.loadSettings();
    if (current) {
      const minimized = this.minimizeSettings(current);
      this.saveSettings(minimized as RepoSettings);
    }
  }

  /**
   * Save expanded metadata
   */
  saveExpandedMetadata(): void {
    this.saveMetadata(this.expandMetadata());
  }

  /**
   * Save minimized metadata
   */
  saveMinimizedMetadata(): void {
    const current = this.loadMetadata();
    if (current) {
      const minimized = this.minimizeMetadata(current);
      this.saveMetadata(minimized as RepoMetadata);
    }
  }
}
