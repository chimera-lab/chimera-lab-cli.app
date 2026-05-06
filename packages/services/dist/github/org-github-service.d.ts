/**
 * OrgGitHubService
 *
 * Fetches org-level GitHub repository data with disk cache.
 * Works with or without a token (graceful degradation).
 */
export interface OrgRepoStats {
    name: string;
    fullName: string;
    description: string | null;
    language: string | null;
    stars: number;
    forks: number;
    openIssues: number;
    pushedAt: string | null;
    htmlUrl: string;
    topics: string[];
    isArchived: boolean;
    isFork: boolean;
}
export interface PinnedRepo {
    name: string;
    description: string | null;
    stars: number;
    language: string | null;
    htmlUrl: string;
}
export interface ReleaseInfo {
    repo: string;
    tagName: string;
    publishedAt: string | null;
    htmlUrl: string;
}
export declare class OrgGitHubService {
    private readonly owner;
    private readonly token;
    private readonly baseUrl;
    constructor(owner: string, token?: string);
    /** Fetch all public org repos, sorted by stars desc */
    getOrgRepos(): Promise<OrgRepoStats[]>;
    /** Fetch pinned repos via GraphQL */
    getPinnedRepos(): Promise<PinnedRepo[]>;
    /** Fetch latest release for each non-archived, non-fork repo; return top `count` by publish date */
    getRecentReleases(owner: string, count: number): Promise<ReleaseInfo[]>;
    private loadCache;
    private saveCache;
}
/**
 * Read org owner from:
 * 1. `.chimera-lab/meta.json` → `org.github_owner` or `org.name`
 * 2. `git remote get-url origin` → parse GitHub owner
 * 3. Fallback: `"chimera-lab"`
 */
export declare function getOrgOwner(): string;
//# sourceMappingURL=org-github-service.d.ts.map