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
export declare class ResourceStore<T> {
    private readonly config;
    constructor(config: ResourceStoreConfig<T>);
    loadGroups(repoPath: string): Record<string, T[]>;
    saveGroups(repoPath: string, groups: Record<string, T[]>): void;
    /** Returns true if this store has a dedicated sync section in meta.json. */
    hasSyncSection(): boolean;
    /**
     * Load synced groups from meta.json (`repo.<syncSection>`).
     * Only valid when `hasSyncSection()` is true.
     */
    loadSyncGroups(repoPath: string): Record<string, T[]>;
    /**
     * Save synced groups to meta.json (`repo.<syncSection>`).
     * Only valid when `hasSyncSection()` is true.
     */
    saveSyncGroups(repoPath: string, groups: Record<string, T[]>): void;
    resolveEffective(repoPath: string, orgPath?: string | null, group?: string): Record<string, T[]>;
    upsertItem(repoPath: string, item: T, group: string): void;
    removeItem(repoPath: string, group: string, predicate: (item: T) => boolean): T | undefined;
    /**
     * Returns true if the repo's settings file explicitly contains the section
     * key. Used to activate opt-in inheritance (vs. inherit-all fallback).
     */
    private hasSettingsSection;
    private loadMetaGroups;
    private saveMetaGroups;
    private loadSettingsGroups;
    private saveSettingsGroups;
    private filterByGroup;
    private mergeGroups;
    /**
     * Opt-in merge: only inherit org groups whose names are explicitly listed as
     * keys in repoGroups. Groups from org that repo does not list are excluded.
     */
    private mergeGroupsOptIn;
    private mergeItems;
}
//# sourceMappingURL=resource-store.d.ts.map