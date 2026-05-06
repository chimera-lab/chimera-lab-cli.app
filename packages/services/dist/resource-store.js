import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { readJsonFile, writeJsonFile } from "./json-io.js";
import { asRecord } from "./type-guards.js";
import { SettingsService } from "./settings-service.js";
const CHIMERA_LAB_DIR = ".chimera-lab";
const META_FILE = "meta.json";
export class ResourceStore {
    config;
    constructor(config) {
        this.config = config;
    }
    loadGroups(repoPath) {
        if (this.config.file === "meta") {
            return this.loadMetaGroups(repoPath);
        }
        return this.loadSettingsGroups(repoPath);
    }
    saveGroups(repoPath, groups) {
        if (this.config.file === "meta") {
            this.saveMetaGroups(repoPath, groups);
        }
        else {
            this.saveSettingsGroups(repoPath, groups);
        }
    }
    /** Returns true if this store has a dedicated sync section in meta.json. */
    hasSyncSection() {
        return this.config.syncSection !== undefined;
    }
    /**
     * Load synced groups from meta.json (`repo.<syncSection>`).
     * Only valid when `hasSyncSection()` is true.
     */
    loadSyncGroups(repoPath) {
        const section = this.config.syncSection;
        if (!section)
            return {};
        const metaPath = join(repoPath, CHIMERA_LAB_DIR, META_FILE);
        if (!existsSync(metaPath))
            return {};
        const parsed = readJsonFile(metaPath);
        const meta = asRecord(parsed.data);
        if (!meta)
            return {};
        const repo = asRecord(meta["repo"]);
        const sectionData = repo ? asRecord(repo[section]) : null;
        if (!sectionData)
            return {};
        const groups = {};
        for (const [key, value] of Object.entries(sectionData)) {
            if (Array.isArray(value)) {
                groups[key] = value.filter((item) => typeof item === "object" && item !== null);
            }
        }
        return groups;
    }
    /**
     * Save synced groups to meta.json (`repo.<syncSection>`).
     * Only valid when `hasSyncSection()` is true.
     */
    saveSyncGroups(repoPath, groups) {
        const section = this.config.syncSection;
        if (!section)
            return;
        const metaDir = join(repoPath, CHIMERA_LAB_DIR);
        mkdirSync(metaDir, { recursive: true });
        const metaPath = join(metaDir, META_FILE);
        const existing = readJsonFile(metaPath).data;
        const existingMeta = asRecord(existing);
        const meta = existingMeta
            ? { ...existingMeta }
            : {};
        const existingRepo = asRecord(meta["repo"]);
        const repo = existingRepo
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
    resolveEffective(repoPath, orgPath, group) {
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
        const useOptIn = this.config.file === "settings" && this.hasSettingsSection(repoPath);
        const merged = useOptIn
            ? this.mergeGroupsOptIn(orgGroups, repoGroups)
            : this.mergeGroups(orgGroups, repoGroups);
        return group !== undefined ? this.filterByGroup(merged, group) : merged;
    }
    upsertItem(repoPath, item, group) {
        const groups = this.loadGroups(repoPath);
        const groupItems = [...(groups[group] ?? [])];
        const key = this.config.matchKey(item);
        const idx = groupItems.findIndex((existing) => this.config.matchKey(existing) === key);
        if (idx >= 0) {
            groupItems[idx] = item;
        }
        else {
            groupItems.push(item);
        }
        this.saveGroups(repoPath, { ...groups, [group]: groupItems });
    }
    removeItem(repoPath, group, predicate) {
        const groups = this.loadGroups(repoPath);
        const groupItems = groups[group];
        if (!groupItems)
            return undefined;
        const idx = groupItems.findIndex(predicate);
        if (idx < 0)
            return undefined;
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
    hasSettingsSection(repoPath) {
        const svc = new SettingsService(repoPath);
        const settings = svc.loadSettings();
        if (!settings)
            return false;
        return this.config.section in settings;
    }
    loadMetaGroups(repoPath) {
        const metaPath = join(repoPath, CHIMERA_LAB_DIR, META_FILE);
        if (!existsSync(metaPath))
            return {};
        const parsed = readJsonFile(metaPath);
        const meta = asRecord(parsed.data);
        if (!meta)
            return {};
        const repo = asRecord(meta["repo"]);
        const sectionData = repo ? asRecord(repo[this.config.section]) : null;
        if (!sectionData)
            return {};
        const groups = {};
        for (const [key, value] of Object.entries(sectionData)) {
            if (Array.isArray(value)) {
                groups[key] = value.filter((item) => typeof item === "object" && item !== null);
            }
        }
        return groups;
    }
    saveMetaGroups(repoPath, groups) {
        const metaDir = join(repoPath, CHIMERA_LAB_DIR);
        mkdirSync(metaDir, { recursive: true });
        const metaPath = join(metaDir, META_FILE);
        const existing = readJsonFile(metaPath).data;
        const existingMeta = asRecord(existing);
        const meta = existingMeta
            ? { ...existingMeta }
            : {};
        const existingRepo = asRecord(meta["repo"]);
        const repo = existingRepo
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
    loadSettingsGroups(repoPath) {
        const svc = new SettingsService(repoPath);
        const settings = svc.loadSettings();
        if (!settings)
            return {};
        const section = settings[this.config.section];
        const groups = asRecord(section);
        if (!groups)
            return {};
        const result = {};
        for (const [key, value] of Object.entries(groups)) {
            if (Array.isArray(value)) {
                result[key] = value.filter((item) => typeof item === "object" && item !== null);
            }
        }
        return result;
    }
    saveSettingsGroups(repoPath, groups) {
        const svc = new SettingsService(repoPath);
        const settings = svc.loadSettings() ?? {};
        settings[this.config.section] = groups;
        svc.saveSettings(settings);
    }
    filterByGroup(groups, group) {
        const items = groups[group];
        if (!items)
            return {};
        return { [group]: items };
    }
    mergeGroups(orgGroups, repoGroups) {
        const allGroupNames = new Set([
            ...Object.keys(orgGroups),
            ...Object.keys(repoGroups),
        ]);
        const merged = {};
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
    mergeGroupsOptIn(orgGroups, repoGroups) {
        const merged = {};
        for (const name of Object.keys(repoGroups)) {
            const orgItems = orgGroups[name] ?? [];
            const repoItems = repoGroups[name] ?? [];
            merged[name] = this.mergeItems(orgItems, repoItems);
        }
        return merged;
    }
    mergeItems(orgItems, repoItems) {
        const map = new Map();
        for (const item of orgItems) {
            map.set(this.config.matchKey(item), item);
        }
        for (const item of repoItems) {
            map.set(this.config.matchKey(item), item);
        }
        return Array.from(map.values());
    }
}
//# sourceMappingURL=resource-store.js.map