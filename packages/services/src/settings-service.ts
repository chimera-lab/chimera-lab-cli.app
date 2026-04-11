/**
 * Settings Service
 *
 * Load and manage repository settings with validation, minimization, and expansion.
 */

import { existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import {
  type RepoSettings,
  type RepoMetadata,
  RepoSettingsSchema,
  RepoMetadataSchema,
} from "@chimera-lab/core";

/**
 * Validation result
 */
export interface ValidationResult {
  valid: boolean;
  errors: ValidationError[];
}

/**
 * Validation error detail
 */
export interface ValidationError {
  path: string;
  message: string;
  code: string;
}

/**
 * Convert Zod issues to ValidationErrors
 */
function zodIssuesToErrors(
  issues: Array<{ path: (string | number)[]; message: string; code: string }>
): ValidationError[] {
  return issues.map((issue) => ({
    path: issue.path.join(".") || "(root)",
    message: issue.message,
    code: issue.code,
  }));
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
    const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
    if (!existsSync(settingsPath)) {
      return null;
    }

    try {
      const content = readFileSync(settingsPath, "utf-8");
      return JSON.parse(content) as RepoSettings;
    } catch {
      return null;
    }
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
    const metaPath = join(this.getSettingsDir(), METADATA_FILE);
    if (!existsSync(metaPath)) {
      return null;
    }

    try {
      const content = readFileSync(metaPath, "utf-8");
      return JSON.parse(content) as RepoMetadata;
    } catch {
      return null;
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

  // ============================================================================
  // Validation Methods
  // ============================================================================

  /**
   * Validate settings.json against schema
   */
  validateSettings(): ValidationResult {
    const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);

    if (!existsSync(settingsPath)) {
      return {
        valid: false,
        errors: [{ path: "(file)", message: "settings.json not found", code: "not_found" }],
      };
    }

    try {
      const content = readFileSync(settingsPath, "utf-8");
      const data = JSON.parse(content);
      const result = RepoSettingsSchema.safeParse(data);

      if (result.success) {
        return { valid: true, errors: [] };
      }

      return {
        valid: false,
        errors: zodIssuesToErrors(result.error.issues),
      };
    } catch (e) {
      const message = e instanceof Error ? e.message : "Unknown parse error";
      return {
        valid: false,
        errors: [{ path: "(file)", message, code: "parse_error" }],
      };
    }
  }

  /**
   * Validate meta.json against schema
   */
  validateMetadata(): ValidationResult {
    const metaPath = join(this.getSettingsDir(), METADATA_FILE);

    if (!existsSync(metaPath)) {
      return {
        valid: false,
        errors: [{ path: "(file)", message: "meta.json not found", code: "not_found" }],
      };
    }

    try {
      const content = readFileSync(metaPath, "utf-8");
      const data = JSON.parse(content);
      const result = RepoMetadataSchema.safeParse(data);

      if (result.success) {
        return { valid: true, errors: [] };
      }

      return {
        valid: false,
        errors: zodIssuesToErrors(result.error.issues),
      };
    } catch (e) {
      const message = e instanceof Error ? e.message : "Unknown parse error";
      return {
        valid: false,
        errors: [{ path: "(file)", message, code: "parse_error" }],
      };
    }
  }

  /**
   * Load settings with validation
   */
  loadSettingsValidated(): { data: RepoSettings | null; validation: ValidationResult } {
    const validation = this.validateSettings();
    const data = validation.valid ? this.loadSettings() : null;
    return { data, validation };
  }

  /**
   * Load metadata with validation
   */
  loadMetadataValidated(): { data: RepoMetadata | null; validation: ValidationResult } {
    const validation = this.validateMetadata();
    const data = validation.valid ? this.loadMetadata() : null;
    return { data, validation };
  }

  // ============================================================================
  // Minimize Methods (remove defaults, keep only custom values)
  // ============================================================================

  /**
   * Minimize settings by removing default/empty values
   */
  minimizeSettings(settings: RepoSettings): RepoSettings {
    const minimized: RepoSettings = {};

    // Only include non-default values
    if (settings.template) {
      minimized.template = settings.template;
    }

    if (settings.validation) {
      const validation: RepoSettings["validation"] = {};

      if (settings.validation.disabledRules?.length) {
        validation.disabledRules = settings.validation.disabledRules;
      }

      if (settings.validation.ruleConfig && Object.keys(settings.validation.ruleConfig).length) {
        validation.ruleConfig = settings.validation.ruleConfig;
      }

      if (Object.keys(validation).length) {
        minimized.validation = validation;
      }
    }

    if (settings.metadata && Object.keys(settings.metadata).length) {
      minimized.metadata = settings.metadata;
    }

    return minimized;
  }

  /**
   * Minimize and save settings
   */
  minimizeAndSaveSettings(): RepoSettings | null {
    const settings = this.loadSettings();
    if (!settings) return null;

    const minimized = this.minimizeSettings(settings);
    this.saveSettings(minimized);
    return minimized;
  }

  /**
   * Minimize metadata by removing empty values
   */
  minimizeMetadata(metadata: RepoMetadata): RepoMetadata {
    const minimized: RepoMetadata = {};

    if (metadata.description?.trim()) {
      minimized.description = metadata.description;
    }

    if (metadata.tags?.length) {
      minimized.tags = metadata.tags;
    }

    if (metadata.authors?.length) {
      minimized.authors = metadata.authors;
    }

    if (metadata.createdAt) {
      minimized.createdAt = metadata.createdAt;
    }

    if (metadata.updatedAt) {
      minimized.updatedAt = metadata.updatedAt;
    }

    return minimized;
  }

  /**
   * Minimize and save metadata
   */
  minimizeAndSaveMetadata(): RepoMetadata | null {
    const metadata = this.loadMetadata();
    if (!metadata) return null;

    const minimized = this.minimizeMetadata(metadata);
    this.saveMetadata(minimized);
    return minimized;
  }

  // ============================================================================
  // Expand Methods (add all default options)
  // ============================================================================

  /**
   * Expand settings with all available options (defaults)
   */
  expandSettings(settings: RepoSettings = {}): RepoSettings {
    return {
      template: settings.template ?? undefined,
      validation: {
        disabledRules: settings.validation?.disabledRules ?? [],
        ruleConfig: settings.validation?.ruleConfig ?? {},
      },
      metadata: settings.metadata ?? {},
    };
  }

  /**
   * Expand and save settings
   */
  expandAndSaveSettings(): RepoSettings {
    const settings = this.loadSettings() ?? {};
    const expanded = this.expandSettings(settings);
    this.saveSettings(expanded);
    return expanded;
  }

  /**
   * Expand metadata with all available options (defaults)
   */
  expandMetadata(metadata: RepoMetadata = {}): RepoMetadata {
    return {
      description: metadata.description ?? "",
      tags: metadata.tags ?? [],
      authors: metadata.authors ?? [],
      createdAt: metadata.createdAt ?? new Date().toISOString(),
      updatedAt: metadata.updatedAt ?? new Date().toISOString(),
    };
  }

  /**
   * Expand and save metadata
   */
  expandAndSaveMetadata(): RepoMetadata {
    const metadata = this.loadMetadata() ?? {};
    const expanded = this.expandMetadata(metadata);
    this.saveMetadata(expanded);
    return expanded;
  }

  // ============================================================================
  // Init Methods
  // ============================================================================

  /**
   * Initialize settings.json with minimal structure
   */
  initSettings(options: { template?: string } = {}): RepoSettings {
    const settings: RepoSettings = {};

    if (options.template) {
      settings.template = options.template;
    }

    this.saveSettings(settings);
    return settings;
  }

  /**
   * Initialize meta.json with basic structure
   */
  initMetadata(options: { description?: string; authors?: string[] } = {}): RepoMetadata {
    const metadata: RepoMetadata = {
      description: options.description ?? "",
      tags: [],
      authors: options.authors ?? [],
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };

    this.saveMetadata(metadata);
    return metadata;
  }
}
