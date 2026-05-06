/**
 * Organization Service
 *
 * High-level operations for organization management.
 */
import type { RepoModel, RepoSuffix, OrgConfig } from "@chimera-lab/core";
import { PathResolver } from "./path-resolver.js";
/**
 * Repository filter options
 */
export interface RepoFilter {
    /** Filter by suffix type */
    suffix?: RepoSuffix;
    /** Filter by pattern (glob or regex) */
    pattern?: string;
    /** Include template repos */
    includeTemplates?: boolean;
    /** Include planned/placeholder repos */
    includePlanned?: boolean;
}
/**
 * Organization statistics
 */
export interface OrgStats {
    totalRepos: number;
    bySuffix: Record<string, number>;
    byLevel: Record<number, number>;
    templateCount: number;
}
/**
 * Organization Service
 */
export declare class OrgService {
    private readonly resolver;
    private cachedRepos;
    constructor(resolver?: PathResolver);
    /**
     * Get all repositories
     */
    getAllRepos(): Promise<RepoModel[]>;
    /**
     * Get repositories matching filter
     */
    getReposByFilter(filter: RepoFilter): Promise<RepoModel[]>;
    /**
     * Get topic repositories
     */
    getTopicRepos(): Promise<RepoModel[]>;
    /**
     * Get repositories by template type
     */
    getReposByTemplate(templateName: string): Promise<RepoModel[]>;
    /**
     * Get organization statistics
     */
    getStats(): Promise<OrgStats>;
    /**
     * Get repositories discovered from a specific root path (bypasses cache).
     */
    getReposFromPath(rootPath: string): Promise<RepoModel[]>;
    /**
     * Render topic repositories as a hierarchical markdown bullet list.
     *
     * @param options.depth  Maximum nesting depth to render (0 = root topics only).
     * @param options.rootPath  Absolute (or cwd-relative) path to scan instead of the auto-detected org root.
     */
    getTopicBulletList(options?: {
        depth?: number;
        rootPath?: string;
    }): Promise<string>;
    /**
     * Get organization configuration
     */
    getOrgConfig(): Promise<OrgConfig | null>;
    /**
     * Clear cached data
     */
    clearCache(): void;
}
export declare function getOrgService(): OrgService;
//# sourceMappingURL=org-service.d.ts.map