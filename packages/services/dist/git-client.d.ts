/**
 * Git Client
 *
 * Wrapper for git operations using simple-git.
 */
import { type SimpleGit, type SimpleGitOptions } from "simple-git";
/**
 * Git command result
 */
export interface GitCommandResult {
    success: boolean;
    output: string;
    error?: string;
}
export interface GitListFilesOptions {
    cached?: boolean;
    others?: boolean;
    modified?: boolean;
    excludeStandard?: boolean;
}
/**
 * Git Client
 */
export declare class GitClient {
    private readonly git;
    constructor(repoPath: string, options?: Partial<SimpleGitOptions>);
    /**
     * Check if directory is a git repository
     */
    isRepo(): Promise<boolean>;
    /**
     * Get repository root
     */
    getRoot(): Promise<string>;
    /**
     * Get current branch
     */
    getCurrentBranch(): Promise<string>;
    /**
     * Get default branch
     */
    getDefaultBranch(): Promise<string>;
    /**
     * Get status
     */
    getStatus(): Promise<{
        modified: string[];
        created: string[];
        deleted: string[];
        staged: string[];
        isClean: boolean;
    }>;
    /**
     * Stage files
     */
    add(files: string | string[]): Promise<void>;
    /**
     * Commit changes
     */
    commit(message: string): Promise<string>;
    /**
     * Push to remote
     */
    push(remote?: string, branch?: string): Promise<void>;
    /**
     * Pull from remote
     */
    pull(remote?: string, branch?: string): Promise<void>;
    /**
     * Get remote URL
     */
    getRemoteUrl(remote?: string): Promise<string | null>;
    /**
     * List submodules
     */
    listSubmodules(): Promise<Array<{
        name: string;
        path: string;
        url: string;
        branch?: string;
    }>>;
    /**
     * Update submodules
     */
    updateSubmodules(init?: boolean, recursive?: boolean): Promise<void>;
    /**
     * Pull a submodule to the latest remote commit on its configured branch.
     * Equivalent to `git submodule update --remote -- <path>`.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     */
    updateSubmoduleRemote(submodulePath: string): Promise<void>;
    /**
     * Initialize specific submodules (or all when omitted)
     */
    initSubmodules(paths?: string[], recursive?: boolean): Promise<void>;
    /**
     * Deinitialize specific submodules
     */
    deinitSubmodules(paths: string[]): Promise<void>;
    /**
     * Get submodule status
     */
    submoduleStatus(): Promise<Array<{
        name: string;
        path: string;
        initialized: boolean;
        upToDate: boolean;
        commit?: string;
    }>>;
    /**
     * Check if there are uncommitted changes
     */
    hasChanges(): Promise<boolean>;
    /**
     * Get submodule paths for use in glob ignore patterns.
     * Uses `git ls-files --stage` to find gitlink entries (mode 160000),
     * which is reliable even when .gitmodules is inconsistent with the index.
     * Returns paths with /** suffix for glob compatibility.
     */
    getSubmoduleIgnorePatterns(): Promise<string[]>;
    /**
     * Get plain submodule paths (sorted).
     */
    getSubmodulePaths(): Promise<string[]>;
    /**
     * List submodule paths from the git index (mode 160000 entries).
     * Does not rely on .gitmodules parsing — avoids fatal errors from
     * inconsistent or partially-registered submodule configurations.
     */
    listSubmodulePathsFromIndex(): Promise<string[]>;
    /**
     * List repository files using git ls-files.
     */
    listFiles(options?: GitListFilesOptions): Promise<string[]>;
    /**
     * Resolve a git revision hash.
     */
    getRevisionHash(revision?: string): Promise<string | null>;
    /**
     * Get diff for file
     */
    getDiff(file?: string): Promise<string>;
    /**
     * Get raw git instance for advanced operations
     */
    getRawGit(): SimpleGit;
    /**
     * Checkout a local branch. If the branch doesn't exist locally yet, create it
     * tracking origin/<branch> (detached HEAD → branch).
     */
    checkout(branch: string): Promise<void>;
    /**
     * Fetch latest from remote for a submodule.
     * @param absoluteSubmodulePath - absolute filesystem path to the submodule directory
     */
    fetchSubmodule(absoluteSubmodulePath: string): Promise<void>;
    /**
     * Read the configured branch for a submodule from .gitmodules.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     */
    getSubmoduleBranch(submodulePath: string): Promise<string | null>;
    /**
     * Get the remote HEAD hash for a submodule (after fetching).
     * @param absoluteSubmodulePath - absolute path to the submodule directory
     * @param branch - remote branch to resolve (default: uses FETCH_HEAD)
     */
    getSubmoduleRemoteHash(absoluteSubmodulePath: string, branch?: string): Promise<string | null>;
    /**
     * Get the actual git directory (resolves gitdir references for submodules).
     * Equivalent to `git rev-parse --git-dir`.
     */
    getGitDir(): Promise<string>;
    /**
     * Re-register a submodule on a different branch.
     * Deinits and removes the existing submodule, then re-adds it on the given branch.
     * Rolls back staged index changes when the re-add fails.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     * @param remoteUrl - remote URL for the submodule
     * @param branch - target branch to track
     */
    reRegisterSubmodule(submodulePath: string, remoteUrl: string, branch: string): Promise<void>;
}
//# sourceMappingURL=git-client.d.ts.map