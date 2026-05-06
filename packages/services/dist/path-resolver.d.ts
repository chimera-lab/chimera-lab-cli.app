/**
 * Path Resolver
 *
 * Centralized path discovery for organizations and repositories.
 */
import type { RepoModel, RepoSuffix } from "@chimera-lab/core";
/**
 * Path Resolver
 *
 * Discovers organization structure and repository paths.
 */
export declare class PathResolver {
    private orgPath;
    /**
     * Get organization root path
     *
     * Priority:
     * 1. Environment variable CHIMERA_LAB_CLI_ORG_PATH
     * 2. Walk up from current directory to find org marker
     */
    getOrgPath(): Promise<string | null>;
    /**
     * Get current repository path
     *
     * Finds the git root of the current directory.
     */
    getRepoPath(): Promise<string | null>;
    /**
     * Get repository suffix from name
     */
    getSuffix(repoName: string): RepoSuffix | undefined;
    /**
     * Discover all repositories in an organization
     */
    getRepos(orgPath?: string): Promise<RepoModel[]>;
    /**
     * Get nested repositories within a parent directory
     */
    private getNestedRepos;
    /**
     * Check if directory is an organization root
     */
    private isOrgRoot;
    /**
     * Check if directory is a git repository
     */
    private isGitRepo;
}
export declare function getPathResolver(): PathResolver;
//# sourceMappingURL=path-resolver.d.ts.map