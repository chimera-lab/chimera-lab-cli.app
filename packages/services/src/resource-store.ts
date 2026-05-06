import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { readJsonFile, writeJsonFile } from "./json-io.js";
import { asRecord } from "./type-guards.js";
import { SettingsService } from "./settings-service.js";

const CHIMERA_LAB_DIR = ".chimera-lab";
const META_FILE = "meta.json";

export interface ResourceStoreConfig<T> {
  /** Which file to store definitions in */
  file: "meta" | "settings";
  /** Section key within the file (e.g. "issues", "labels", "milestones") */
  section: string;
  /** Whether org-level inheritance applies */
  orgInheritance: boolean;
  /** Extract a matching key from an item (e.g. title.toLowerCase()) */
  matchKey: (item: T) => string;
  /**
   * If set, the `sync` command writes fetched items to meta.json under
   * `repo.<syncSection>` instead of the definitions file. Synced state is
   * kept separate from canonical definitions.
   */
  syncSection?: string;
}

export class ResourceStore<T> {
  private readonly config: ResourceStoreConfig<T>;

  constructor(config: ResourceStoreConfig<T>) {
    this.config = config;
  }

  loadGroups(repoPath: string): Record<string, T[]> {
    if (this.config.file === "meta") {
      return this.loadMetaGroups(repoPath);
    }
    return this.loadSettingsGroups(repoPath);
  }

  saveGroups(repoPath: string, groups: Record<string, T[]>): void {
    if (this.config.file === "meta") {
      this.saveMetaGroups(repoPath, groups);
    } else {
      this.saveSettingsGroups(repoPath, groups);
    }
  }

  /** Returns true if this store has a dedicated sync section in meta.json. */
  hasSyncSection(): boolean {
    return this.config.syncSection !== undefined;
  }

  /**
   * Load synced groups from meta.json (`repo.<syncSection>`).
   * Only valid when `hasSyncSection()` is true.
   */
  loadSyncGroups(repoPath: string): Record<string, T[]> {
    const section = this.config.syncSection;
    if (!section) return {};
    const metaPath = join(repoPath, CHIMERA_LAB_DIR, META_FILE);
    if (!existsSync(metaPath)) return {};

    const parsed = readJsonFile(metaPath);
    const meta = asRecord(parsed.data);
    if (!meta) return {};

    const repo = asRecord(meta["repo"]);
    const sectionData = repo ? asRecord(repo[section]) : null;
    if (!sectionData) return {};

    const groups: Record<string, T[]> = {};
    for (const [key, value] of Object.entries(sectionData)) {
      if (Array.isArray(value)) {
        groups[key] = value.filter(
          (item): item is T => typeof item === "object" && item !== null
        );
      }
    }
    return groups;
  }

  /**
   * Save synced groups to meta.json (`repo.<syncSection>`).
   * Only valid when `hasSyncSection()` is true.
   */
  saveSyncGroups(repoPath: string, groups: Record<string, T[]>): void {
    const section = this.config.syncSection;
    if (!section) return;

    const metaDir = join(repoPath, CHIMERA_LAB_DIR);
    mkdirSync(metaDir, { recursive: true });
    const metaPath = join(metaDir, META_FILE);

    const existing = readJsonFile(metaPath).data;
    const existingMeta = asRecord(existing);
    const meta: Record<string, unknown> = existingMeta
      ? { ...existingMeta }
      : {};

    const existingRepo = asRecord(meta["repo"]);
    const repo: Record<string, unknown> = existingRepo
      ? { ...existingRepo }
      : {};

    repo[section] = groups;
    meta["repo"] = repo;

    const result = writeJsonFile(metaPath, meta, {
      pretty: true,
      trailingNewline: true,
      atomic: true,
    });

    if (!result.success) {
      throw new Error(result.error?.message ?? `Failed to write ${metaPath}`);
    }
  }

  resolveEffective(
    repoPath: string,
    orgPath?: string | null,
    group?: string
  ): Record<string, T[]> {
    const repoGroups = this.loadGroups(repoPath);

    if (!this.config.orgInheritance || !orgPath) {
      return group !== undefined
        ? this.filterByGroup(repoGroups, group)
        : repoGroups;
    }

    const orgGroups = this.loadGroups(orgPath);

    // Opt-in: if repo explicitly declares the section key in its definitions
    // file, only inherit the org groups the repo lists by name.
    // If repo has no section key at all, inherit all org groups (backward compat).
    const useOptIn =
      this.config.file === "settings" && this.hasSettingsSection(repoPath);
    const merged = useOptIn
      ? this.mergeGroupsOptIn(orgGroups, repoGroups)
      : this.mergeGroups(orgGroups, repoGroups);

    return group !== undefined ? this.filterByGroup(merged, group) : merged;
  }

  upsertItem(repoPath: string, item: T, group: string): void {
    const groups = this.loadGroups(repoPath);
    const groupItems = [...(groups[group] ?? [])];
    const key = this.config.matchKey(item);
    const idx = groupItems.findIndex(
      (existing) => this.config.matchKey(existing) === key
    );
    if (idx >= 0) {
      groupItems[idx] = item;
    } else {
      groupItems.push(item);
    }
    this.saveGroups(repoPath, { ...groups, [group]: groupItems });
  }

  removeItem(
    repoPath: string,
    group: string,
    predicate: (item: T) => boolean
  ): T | undefined {
    const groups = this.loadGroups(repoPath);
    const groupItems = groups[group];
    if (!groupItems) return undefined;

    const idx = groupItems.findIndex(predicate);
    if (idx < 0) return undefined;

    const removed = groupItems[idx];
    const updated = [...groupItems];
    updated.splice(idx, 1);
    this.saveGroups(repoPath, { ...groups, [group]: updated });
    return removed;
  }

  // -- Private helpers --------------------------------------------------------

  /**
   * Returns true if the repo's settings file explicitly contains the section
   * key. Used to activate opt-in inheritance (vs. inherit-all fallback).
   */
  private hasSettingsSection(repoPath: string): boolean {
    const svc = new SettingsService(repoPath);
    const settings = svc.loadSettings();
    if (!settings) return false;
    return this.config.section in (settings as Record<string, unknown>);
  }

  private loadMetaGroups(repoPath: string): Record<string, T[]> {
    const metaPath = join(repoPath, CHIMERA_LAB_DIR, META_FILE);
    if (!existsSync(metaPath)) return {};

    const parsed = readJsonFile(metaPath);
    const meta = asRecord(parsed.data);
    if (!meta) return {};

    const repo = asRecord(meta["repo"]);
    const sectionData = repo ? asRecord(repo[this.config.section]) : null;
    if (!sectionData) return {};

    const groups: Record<string, T[]> = {};
    for (const [key, value] of Object.entries(sectionData)) {
      if (Array.isArray(value)) {
        groups[key] = value.filter(
          (item): item is T => typeof item === "object" && item !== null
        );
      }
    }
    return groups;
  }

  private saveMetaGroups(repoPath: string, groups: Record<string, T[]>): void {
    const metaDir = join(repoPath, CHIMERA_LAB_DIR);
    mkdirSync(metaDir, { recursive: true });
    const metaPath = join(metaDir, META_FILE);

    const existing = readJsonFile(metaPath).data;
    const existingMeta = asRecord(existing);
    const meta: Record<string, unknown> = existingMeta
      ? { ...existingMeta }
      : {};

    const existingRepo = asRecord(meta["repo"]);
    const repo: Record<string, unknown> = existingRepo
      ? { ...existingRepo }
      : {};

    repo[this.config.section] = groups;
    meta["repo"] = repo;

    const result = writeJsonFile(metaPath, meta, {
      pretty: true,
      trailingNewline: true,
      atomic: true,
    });

    if (!result.success) {
      throw new Error(result.error?.message ?? `Failed to write ${metaPath}`);
    }
  }

  private loadSettingsGroups(repoPath: string): Record<string, T[]> {
    const svc = new SettingsService(repoPath);
    const settings = svc.loadSettings();
    if (!settings) return {};

    const section = (settings as Record<string, unknown>)[this.config.section];
    const groups = asRecord(section);
    if (!groups) return {};

    const result: Record<string, T[]> = {};
    for (const [key, value] of Object.entries(groups)) {
      if (Array.isArray(value)) {
        result[key] = value.filter(
          (item): item is T => typeof item === "object" && item !== null
        );
      }
    }
    return result;
  }

  private saveSettingsGroups(
    repoPath: string,
    groups: Record<string, T[]>
  ): void {
    const svc = new SettingsService(repoPath);
    const settings = svc.loadSettings() ?? {};
    (settings as Record<string, unknown>)[this.config.section] = groups;
    svc.saveSettings(settings);
  }

  private filterByGroup(
    groups: Record<string, T[]>,
    group: string
  ): Record<string, T[]> {
    const items = groups[group];
    if (!items) return {};
    return { [group]: items };
  }

  private mergeGroups(
    orgGroups: Record<string, T[]>,
    repoGroups: Record<string, T[]>
  ): Record<string, T[]> {
    const allGroupNames = new Set([
      ...Object.keys(orgGroups),
      ...Object.keys(repoGroups),
    ]);

    const merged: Record<string, T[]> = {};
    for (const name of allGroupNames) {
      const orgItems = orgGroups[name] ?? [];
      const repoItems = repoGroups[name] ?? [];
      merged[name] = this.mergeItems(orgItems, repoItems);
    }
    return merged;
  }

  /**
   * Opt-in merge: only inherit org groups whose names are explicitly listed as
   * keys in repoGroups. Groups from org that repo does not list are excluded.
   */
  private mergeGroupsOptIn(
    orgGroups: Record<string, T[]>,
    repoGroups: Record<string, T[]>
  ): Record<string, T[]> {
    const merged: Record<string, T[]> = {};
    for (const name of Object.keys(repoGroups)) {
      const orgItems = orgGroups[name] ?? [];
      const repoItems = repoGroups[name] ?? [];
      merged[name] = this.mergeItems(orgItems, repoItems);
    }
    return merged;
  }

  private mergeItems(orgItems: T[], repoItems: T[]): T[] {
    const map = new Map<string, T>();
    for (const item of orgItems) {
      map.set(this.config.matchKey(item), item);
    }
    for (const item of repoItems) {
      map.set(this.config.matchKey(item), item);
    }
    return Array.from(map.values());
  }
}
