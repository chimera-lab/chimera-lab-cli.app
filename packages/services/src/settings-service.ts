/**
 * Settings Service
 *
 * Load and manage repository settings with Zod validation.
 */

import { existsSync, mkdirSync, statSync } from "node:fs";
import { join } from "node:path";
import {
  type RepoSettings,
  type RepoMetadata,
  type LabelDefinition,
  type MilestoneDefinition,
  RepoSettingsSchema,
  RepoMetadataSchema,
} from "@chimera-lab/core";
import {
  readValidatedJsonFile,
  writeJsonFile,
  type JsonIOError,
} from "./json-io.js";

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
  private static readonly settingsCache = new Map<
    string,
    { mtimeMs: number; result: LoadResult<RepoSettings> }
  >();
  private static readonly metadataCache = new Map<
    string,
    { mtimeMs: number; result: LoadResult<RepoMetadata> }
  >();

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

    const mtimeMs = statSync(settingsPath).mtimeMs;
    const cached = SettingsService.settingsCache.get(settingsPath);
    if (cached && cached.mtimeMs === mtimeMs) {
      return cached.result;
    }

    const result = readValidatedJsonFile(settingsPath, RepoSettingsSchema);
    if (result.data) {
      const loadResult: LoadResult<RepoSettings> = {
        data: result.data,
        validation: { valid: true, errors: [] },
        raw: result.raw,
      };

      SettingsService.settingsCache.set(settingsPath, {
        mtimeMs,
        result: loadResult,
      });

      return loadResult;
    }

    const loadResult: LoadResult<RepoSettings> = {
      data: null,
      validation: this.formatJsonIoError(result.error),
      raw: result.raw,
    };

    SettingsService.settingsCache.set(settingsPath, {
      mtimeMs,
      result: loadResult,
    });

    return loadResult;
  }

  /**
   * Format JSON I/O error to ValidationResult
   */
  private formatJsonIoError(error?: JsonIOError): ValidationResult {
    if (!error) {
      return {
        valid: false,
        errors: [{ path: "", message: "Unknown JSON error" }],
      };
    }

    if (error.issues && error.issues.length > 0) {
      return {
        valid: false,
        errors: error.issues,
      };
    }

    return {
      valid: false,
      errors: [{ path: "", message: error.message }],
    };
  }

  /**
   * Save repository settings
   */
  saveSettings(settings: RepoSettings): void {
    this.ensureSettingsDir();
    const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
    const result = writeJsonFile(settingsPath, settings, {
      pretty: true,
      trailingNewline: true,
      atomic: true,
    });

    if (!result.success) {
      throw new Error(result.error?.message ?? "Failed to save settings.json");
    }

    SettingsService.settingsCache.delete(settingsPath);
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

    const mtimeMs = statSync(metaPath).mtimeMs;
    const cached = SettingsService.metadataCache.get(metaPath);
    if (cached && cached.mtimeMs === mtimeMs) {
      return cached.result;
    }

    const result = readValidatedJsonFile(metaPath, RepoMetadataSchema);
    if (result.data) {
      const loadResult: LoadResult<RepoMetadata> = {
        data: result.data,
        validation: { valid: true, errors: [] },
        raw: result.raw,
      };

      SettingsService.metadataCache.set(metaPath, {
        mtimeMs,
        result: loadResult,
      });

      return loadResult;
    }

    const loadResult: LoadResult<RepoMetadata> = {
      data: null,
      validation: this.formatJsonIoError(result.error),
      raw: result.raw,
    };

    SettingsService.metadataCache.set(metaPath, {
      mtimeMs,
      result: loadResult,
    });

    return loadResult;
  }

  /**
   * Save repository metadata
   */
  saveMetadata(metadata: RepoMetadata): void {
    this.ensureSettingsDir();
    const metaPath = join(this.getSettingsDir(), METADATA_FILE);
    const result = writeJsonFile(metaPath, metadata, {
      pretty: true,
      trailingNewline: true,
      atomic: true,
    });

    if (!result.success) {
      throw new Error(result.error?.message ?? "Failed to save meta.json");
    }

    SettingsService.metadataCache.delete(metaPath);
  }

  /**
   * Clear settings and metadata cache entries for this repository.
   */
  clearCache(): void {
    SettingsService.settingsCache.delete(join(this.getSettingsDir(), SETTINGS_FILE));
    SettingsService.metadataCache.delete(join(this.getSettingsDir(), METADATA_FILE));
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
      version: current.version,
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
      version: current.version,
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

    if (settings.version && settings.version !== 1) {
      result.version = settings.version;
    }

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

    if (metadata.version && metadata.version !== 1) {
      result.version = metadata.version;
    }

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
      this.saveSettings(minimized);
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
      this.saveMetadata(minimized);
    }
  }

  // ---------------------------------------------------------------------------
  // Org → Repo inheritance helpers
  // ---------------------------------------------------------------------------

  /**
   * Resolve effective label definitions for this repository.
   *
   * Inheritance rule (per group):
   *   1. Start with org-level labels for the group (if orgPath provided).
   *   2. Merge repo-level labels on top (same name → override, new → append).
   *
   * @param orgPath - Absolute path to the organization root (optional).
   * @param group   - Group name to resolve. When omitted, all groups are merged.
   */
  resolveEffectiveLabels(
    orgPath?: string | null,
    group?: string
  ): LabelDefinition[] {
    const orgGroups: Record<string, LabelDefinition[]> =
      (orgPath ? new SettingsService(orgPath).loadSettings()?.labels : undefined) ?? {};
    const repoGroups: Record<string, LabelDefinition[]> =
      this.loadSettings()?.labels ?? {};

    const mergeGroup = (
      orgList: LabelDefinition[],
      repoList: LabelDefinition[]
    ): LabelDefinition[] => {
      const map = new Map(orgList.map((l) => [l.name.toLowerCase(), l]));
      for (const l of repoList) map.set(l.name.toLowerCase(), l);
      return Array.from(map.values());
    };

    if (group !== undefined) {
      return mergeGroup(orgGroups[group] ?? [], repoGroups[group] ?? []);
    }

    // Flatten all groups; de-duplicate by name across groups (last group wins)
    const allGroupNames = [
      ...new Set([...Object.keys(orgGroups), ...Object.keys(repoGroups)]),
    ];
    const all = new Map<string, LabelDefinition>();
    for (const g of allGroupNames) {
      const merged = mergeGroup(orgGroups[g] ?? [], repoGroups[g] ?? []);
      for (const l of merged) all.set(l.name.toLowerCase(), l);
    }
    return Array.from(all.values());
  }

  /**
   * Resolve effective milestone definitions for this repository.
   *
   * Inheritance rule (per group):
   *   1. Start with org-level milestones for the group (if orgPath provided).
   *   2. Merge repo-level milestones on top (same title → override, new → append).
   *
   * @param orgPath - Absolute path to the organization root (optional).
   * @param group   - Group name to resolve. When omitted, all groups are merged.
   */
  resolveEffectiveMilestones(
    orgPath?: string | null,
    group?: string
  ): MilestoneDefinition[] {
    const orgGroups: Record<string, MilestoneDefinition[]> =
      (orgPath ? new SettingsService(orgPath).loadSettings()?.milestones : undefined) ?? {};
    const repoGroups: Record<string, MilestoneDefinition[]> =
      this.loadSettings()?.milestones ?? {};

    const mergeGroup = (
      orgList: MilestoneDefinition[],
      repoList: MilestoneDefinition[]
    ): MilestoneDefinition[] => {
      const map = new Map(orgList.map((m) => [m.title.toLowerCase(), m]));
      for (const m of repoList) map.set(m.title.toLowerCase(), m);
      return Array.from(map.values());
    };

    if (group !== undefined) {
      return mergeGroup(orgGroups[group] ?? [], repoGroups[group] ?? []);
    }

    // Flatten all groups; de-duplicate by title across groups (last group wins)
    const allGroupNames = [
      ...new Set([...Object.keys(orgGroups), ...Object.keys(repoGroups)]),
    ];
    const all = new Map<string, MilestoneDefinition>();
    for (const g of allGroupNames) {
      const merged = mergeGroup(orgGroups[g] ?? [], repoGroups[g] ?? []);
      for (const m of merged) all.set(m.title.toLowerCase(), m);
    }
    return Array.from(all.values());
  }

  /**
   * Add or update a label definition in this repository's settings.json.
   * If a label with the same name already exists in the group it is replaced.
   *
   * @param label - Label definition to upsert.
   * @param group - Target group name (defaults to "default").
   */
  upsertLabelDefinition(label: LabelDefinition, group = "default"): void {
    const settings = this.loadSettings() ?? {};
    const labelGroups: Record<string, LabelDefinition[]> = settings.labels ?? {};
    const groupLabels = [...(labelGroups[group] ?? [])];
    const idx = groupLabels.findIndex(
      (l) => l.name.toLowerCase() === label.name.toLowerCase()
    );
    if (idx >= 0) {
      groupLabels[idx] = label;
    } else {
      groupLabels.push(label);
    }
    this.saveSettings({ ...settings, labels: { ...labelGroups, [group]: groupLabels } });
  }

  /**
   * Add or update a milestone definition in this repository's settings.json.
   * If a milestone with the same title already exists in the group it is replaced.
   *
   * @param milestone - Milestone definition to upsert.
   * @param group     - Target group name (defaults to "default").
   */
  upsertMilestoneDefinition(milestone: MilestoneDefinition, group = "default"): void {
    const settings = this.loadSettings() ?? {};
    const msGroups: Record<string, MilestoneDefinition[]> = settings.milestones ?? {};
    const groupMs = [...(msGroups[group] ?? [])];
    const idx = groupMs.findIndex(
      (m) => m.title.toLowerCase() === milestone.title.toLowerCase()
    );
    if (idx >= 0) {
      groupMs[idx] = milestone;
    } else {
      groupMs.push(milestone);
    }
    this.saveSettings({ ...settings, milestones: { ...msGroups, [group]: groupMs } });
  }
}
