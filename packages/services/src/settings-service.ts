/**
 * Settings Service
 *
 * Load and manage repository settings.
 */

import { existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import type { RepoSettings, RepoMetadata } from "@chimera-lab/core";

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
}
