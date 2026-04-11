/**
 * Config migration service for repository settings and metadata.
 */

import { copyFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import {
  RepoMetadataSchema,
  RepoSettingsSchema,
  type RepoMetadata,
  type RepoSettings,
} from "@chimera-lab/core";
import { readJsonFile } from "./json-io.js";
import { SettingsService } from "./settings-service.js";
import { isRecord } from "./type-guards.js";

const CURRENT_SETTINGS_VERSION = 1;
const CURRENT_METADATA_VERSION = 1;

interface MigrationStepResult<T> {
  fromVersion: number;
  toVersion: number;
  changed: boolean;
  target: T;
  notes: string[];
}

export interface RepoMigrationResult {
  dryRun: boolean;
  settings: MigrationStepResult<RepoSettings> | null;
  metadata: MigrationStepResult<RepoMetadata> | null;
  backups: string[];
}

export class ConfigMigrationService {
  private readonly repoPath: string;
  private readonly settingsService: SettingsService;

  constructor(repoPath: string) {
    this.repoPath = repoPath;
    this.settingsService = new SettingsService(repoPath);
  }

  migrate(options: { apply?: boolean; backupSuffix?: string } = {}): RepoMigrationResult {
    const apply = options.apply === true;
    const backupSuffix = options.backupSuffix ?? ".bak";
    const backups: string[] = [];

    const settingsPath = join(this.repoPath, ".chimera-lab", "settings.json");
    const metadataPath = join(this.repoPath, ".chimera-lab", "meta.json");

    const settings = existsSync(settingsPath)
      ? this.migrateSettingsFile(settingsPath)
      : null;
    const metadata = existsSync(metadataPath)
      ? this.migrateMetadataFile(metadataPath)
      : null;

    if (apply) {
      if (settings && settings.changed) {
        const backup = `${settingsPath}${backupSuffix}`;
        copyFileSync(settingsPath, backup);
        this.settingsService.saveSettings(settings.target);
        backups.push(backup);
      }

      if (metadata && metadata.changed) {
        const backup = `${metadataPath}${backupSuffix}`;
        copyFileSync(metadataPath, backup);
        this.settingsService.saveMetadata(metadata.target);
        backups.push(backup);
      }
    }

    return {
      dryRun: !apply,
      settings,
      metadata,
      backups,
    };
  }

  private migrateSettingsFile(path: string): MigrationStepResult<RepoSettings> {
    const parsed = readJsonFile(path);
    const raw = parsed.data;
    const notes: string[] = [];

    const source = isRecord(raw) ? { ...raw } : {};
    const fromVersion = this.extractVersion(source);

    if (fromVersion > CURRENT_SETTINGS_VERSION) {
      throw new Error(
        `settings.json version ${fromVersion} is newer than supported ${CURRENT_SETTINGS_VERSION}`
      );
    }

    if (fromVersion < 1) {
      throw new Error(
        "settings.json version 0 is no longer supported. Set `version: 1` and rerun migration."
      );
    }

    const migrated = RepoSettingsSchema.parse(source);
    return {
      fromVersion,
      toVersion: CURRENT_SETTINGS_VERSION,
      changed: fromVersion !== CURRENT_SETTINGS_VERSION,
      target: migrated,
      notes,
    };
  }

  private migrateMetadataFile(path: string): MigrationStepResult<RepoMetadata> {
    const parsed = readJsonFile(path);
    const raw = parsed.data;
    const notes: string[] = [];

    const source = isRecord(raw) ? { ...raw } : {};
    const fromVersion = this.extractVersion(source);

    if (fromVersion > CURRENT_METADATA_VERSION) {
      throw new Error(
        `meta.json version ${fromVersion} is newer than supported ${CURRENT_METADATA_VERSION}`
      );
    }

    if (fromVersion < 1) {
      throw new Error(
        "meta.json version 0 is no longer supported. Set `version: 1` and rerun migration."
      );
    }

    const migrated = RepoMetadataSchema.parse(source);
    return {
      fromVersion,
      toVersion: CURRENT_METADATA_VERSION,
      changed: fromVersion !== CURRENT_METADATA_VERSION,
      target: migrated,
      notes,
    };
  }

  private extractVersion(input: Record<string, unknown>): number {
    const value = input["version"];
    if (typeof value === "number" && Number.isInteger(value) && value > 0) {
      return value;
    }
    return 0;
  }
}
