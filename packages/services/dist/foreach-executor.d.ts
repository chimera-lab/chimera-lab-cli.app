/**
 * Foreach Executor
 *
 * Execute shell commands across multiple submodules with parallelism and error control.
 */
/**
 * Submodule info for foreach execution
 */
export interface SubmoduleInfo {
    name: string;
    path: string;
    sha1: string;
    toplevel: string;
}
/**
 * Options for foreach execution
 */
export interface ForeachOptions {
    /** Shell command to execute */
    command: string;
    /** Repository root path */
    cwd: string;
    /** Traverse nested submodules */
    recursive?: boolean;
    /** Number of parallel groups (submodules within groups run sequentially to avoid git locks) */
    jobs?: number;
    /** Continue after failures: true = always, number = if exit code <= N */
    continueOnError?: boolean | number;
    /** Suppress per-submodule headers */
    quiet?: boolean;
    /** Include template submodules (.chimera-lab/.template) - excluded by default */
    includeTemplates?: boolean;
    /** Regex pattern to ignore submodules (matched against path) */
    ignorePattern?: string;
}
/**
 * Result of executing command in a single submodule
 */
export interface SubmoduleExecResult {
    name: string;
    path: string;
    success: boolean;
    exitCode: number;
    stdout: string;
    stderr: string;
    duration: number;
    skipped: boolean;
}
/**
 * Aggregated result from foreach execution
 */
export interface ForeachResult {
    results: SubmoduleExecResult[];
    totalCount: number;
    successCount: number;
    failedCount: number;
    skippedCount: number;
    aborted: boolean;
}
/**
 * Callback for streaming execution updates
 */
export type ForeachProgressCallback = (event: "start" | "stdout" | "stderr" | "done", submodule: SubmoduleInfo, data?: string | SubmoduleExecResult) => void;
/**
 * Executor for running commands across submodules
 */
export declare class ForeachExecutor {
    private readonly git;
    private readonly toplevel;
    constructor(repoPath: string);
    /**
     * List submodules for foreach execution.
     *
     * Uses manual JS recursion (non-recursive `git submodule status` per directory) instead
     * of `git submodule status --recursive` to avoid git writing `fatal:` messages to stderr
     * for unpopulated sub-submodules, which causes simple-git to throw and silently return [].
     */
    listSubmodules(recursive: boolean, includeTemplates?: boolean, ignorePattern?: string): Promise<SubmoduleInfo[]>;
    /**
     * Internal recursive helper.
     * @param pathPrefix - path from org root to the directory being scanned (empty = org root)
     */
    private _listSubmodulesAt;
    /**
     * Count the number of execution groups for a given set of submodules and job count.
     * Reflects the same chunking logic used during execution.
     */
    countGroups(submodules: SubmoduleInfo[], jobs: number): number;
    /**
     * Execute command in a single submodule
     */
    private executeInSubmodule;
    /**
     * Group submodules by their immediate parent directory
     * Submodules with the same parent run sequentially (to avoid git lock conflicts)
     * Submodules with different parents can run in parallel
     *
     * When maxGroupSize is provided, groups larger than that limit are split into
     * chunks of that size, each chunk becoming an independent group.
     */
    private groupByParent;
    /**
     * Execute submodules in a group sequentially
     */
    private executeGroupSequentially;
    /**
     * Check if execution should continue after an error
     */
    private shouldContinue;
    /**
     * Execute command across all submodules with concurrency control
     */
    execute(options: ForeachOptions, onProgress?: ForeachProgressCallback): Promise<ForeachResult>;
}
//# sourceMappingURL=foreach-executor.d.ts.map