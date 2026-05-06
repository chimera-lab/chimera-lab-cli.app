/**
 * Foreach Executor
 *
 * Execute shell commands across multiple submodules with parallelism and error control.
 */
import { spawn } from "child_process";
import path from "path";
import fs from "fs";
import { GitClient } from "./git-client.js";
/**
 * Default submodule paths to ignore in foreach operations
 */
const DEFAULT_IGNORE_PATTERNS = [".chimera-lab/.template"];
/**
 * Executor for running commands across submodules
 */
export class ForeachExecutor {
    git;
    toplevel;
    constructor(repoPath) {
        this.git = new GitClient(repoPath);
        this.toplevel = repoPath;
    }
    /**
     * List submodules for foreach execution.
     *
     * Uses manual JS recursion (non-recursive `git submodule status` per directory) instead
     * of `git submodule status --recursive` to avoid git writing `fatal:` messages to stderr
     * for unpopulated sub-submodules, which causes simple-git to throw and silently return [].
     */
    async listSubmodules(recursive, includeTemplates = false, ignorePattern) {
        return this._listSubmodulesAt("", recursive, includeTemplates, ignorePattern);
    }
    /**
     * Internal recursive helper.
     * @param pathPrefix - path from org root to the directory being scanned (empty = org root)
     */
    async _listSubmodulesAt(pathPrefix, recursive, includeTemplates, ignorePattern) {
        const ignoreRegex = ignorePattern ? new RegExp(ignorePattern) : null;
        const currentDir = pathPrefix ? path.join(this.toplevel, pathPrefix) : this.toplevel;
        const git = pathPrefix ? new GitClient(currentDir) : this.git;
        let output;
        try {
            // Non-recursive call — safe, never triggers fatal: stderr for nested unpopulated submodules
            output = await git.getRawGit().raw(["submodule", "status"]);
        }
        catch {
            return [];
        }
        const lines = output.trim().split("\n").filter(Boolean);
        const results = [];
        for (const line of lines) {
            // Format: [ +-]<sha1> <path> (<description>)
            // Examples:
            //  abc1234 path/to/submodule (heads/main)
            // +def5678 another/submodule (v1.0.0-1-gabcd)
            // -9e55e7d uninitialized/submodule
            const match = line.match(/^([ +-]?)([a-f0-9]+)\s+(\S+)/);
            if (!match)
                continue;
            const statusChar = match[1] ?? " ";
            const sha1 = match[2] ?? "";
            const relPath = match[3] ?? ""; // relative to currentDir
            const isPopulated = statusChar !== "-";
            const fullSubPath = pathPrefix ? `${pathPrefix}/${relPath}` : relPath;
            const name = relPath.split("/").pop() ?? relPath;
            if (!fullSubPath)
                continue;
            // Skip template submodules unless explicitly included
            if (!includeTemplates && DEFAULT_IGNORE_PATTERNS.some((p) => fullSubPath === p || fullSubPath.endsWith(`/${p}`))) {
                continue;
            }
            // Skip submodules matching ignore pattern
            if (ignoreRegex && ignoreRegex.test(fullSubPath)) {
                continue;
            }
            // Skip unpopulated submodules (statusChar '-' = not checked out)
            if (!isPopulated) {
                continue;
            }
            // Check if submodule directory exists on disk
            const fullPath = path.join(this.toplevel, fullSubPath);
            if (!fs.existsSync(fullPath)) {
                continue;
            }
            results.push({
                name,
                path: fullSubPath,
                sha1,
                toplevel: this.toplevel,
            });
            // Recurse into populated submodules only (unpopulated = empty dir, nothing to visit)
            if (recursive && isPopulated) {
                const childResults = await this._listSubmodulesAt(fullSubPath, recursive, includeTemplates, ignorePattern);
                results.push(...childResults);
            }
        }
        return results;
    }
    /**
     * Count the number of execution groups for a given set of submodules and job count.
     * Reflects the same chunking logic used during execution.
     */
    countGroups(submodules, jobs) {
        return Object.keys(this.groupByParent(submodules, jobs)).length;
    }
    /**
     * Execute command in a single submodule
     */
    executeInSubmodule(submodule, command, onProgress) {
        return new Promise((resolve) => {
            const startTime = Date.now();
            const submodulePath = path.join(this.toplevel, submodule.path);
            // Environment variables matching git submodule foreach
            const env = {
                ...process.env,
                name: submodule.name,
                sm_path: submodule.path,
                displaypath: submodule.path,
                sha1: submodule.sha1,
                toplevel: submodule.toplevel,
            };
            onProgress?.("start", submodule);
            let stdout = "";
            let stderr = "";
            const child = spawn("sh", ["-c", command], {
                cwd: submodulePath,
                env,
                stdio: ["ignore", "pipe", "pipe"],
            });
            child.stdout?.on("data", (data) => {
                const str = data.toString();
                stdout += str;
                onProgress?.("stdout", submodule, str);
            });
            child.stderr?.on("data", (data) => {
                const str = data.toString();
                stderr += str;
                onProgress?.("stderr", submodule, str);
            });
            child.on("close", (code) => {
                const duration = Date.now() - startTime;
                const result = {
                    name: submodule.name,
                    path: submodule.path,
                    success: code === 0,
                    exitCode: code ?? 1,
                    stdout,
                    stderr,
                    duration,
                    skipped: false,
                };
                onProgress?.("done", submodule, result);
                resolve(result);
            });
            child.on("error", (err) => {
                const duration = Date.now() - startTime;
                const result = {
                    name: submodule.name,
                    path: submodule.path,
                    success: false,
                    exitCode: 1,
                    stdout,
                    stderr: stderr + err.message,
                    duration,
                    skipped: false,
                };
                onProgress?.("done", submodule, result);
                resolve(result);
            });
        });
    }
    /**
     * Group submodules by their immediate parent directory
     * Submodules with the same parent run sequentially (to avoid git lock conflicts)
     * Submodules with different parents can run in parallel
     *
     * When maxGroupSize is provided, groups larger than that limit are split into
     * chunks of that size, each chunk becoming an independent group.
     */
    groupByParent(submodules, maxGroupSize) {
        const groups = {};
        for (const sub of submodules) {
            // Get immediate parent directory (all segments except the last one)
            const segments = sub.path.split("/");
            const parent = segments.length > 1 ? segments.slice(0, -1).join("/") : ".";
            if (!groups[parent]) {
                groups[parent] = [];
            }
            groups[parent].push(sub);
        }
        if (!maxGroupSize || maxGroupSize <= 1) {
            return groups;
        }
        // Split groups that exceed maxGroupSize into numbered chunks
        const result = {};
        for (const [parent, subs] of Object.entries(groups)) {
            if (subs.length <= maxGroupSize) {
                result[parent] = subs;
            }
            else {
                for (let i = 0; i < subs.length; i += maxGroupSize) {
                    const chunk = subs.slice(i, i + maxGroupSize);
                    const chunkKey = `${parent}#${Math.floor(i / maxGroupSize)}`;
                    result[chunkKey] = chunk;
                }
            }
        }
        return result;
    }
    /**
     * Execute submodules in a group sequentially
     */
    async executeGroupSequentially(submodules, command, continueOnError, onProgress, isAborted) {
        const results = [];
        for (const sub of submodules) {
            if (isAborted?.()) {
                results.push({
                    name: sub.name,
                    path: sub.path,
                    success: false,
                    exitCode: 0,
                    stdout: "",
                    stderr: "",
                    duration: 0,
                    skipped: true,
                });
                continue;
            }
            const result = await this.executeInSubmodule(sub, command, onProgress);
            results.push(result);
            if (!result.success && !this.shouldContinue(result.exitCode, continueOnError)) {
                // Mark remaining in this group as skipped
                const remaining = submodules.slice(submodules.indexOf(sub) + 1);
                for (const r of remaining) {
                    results.push({
                        name: r.name,
                        path: r.path,
                        success: false,
                        exitCode: 0,
                        stdout: "",
                        stderr: "",
                        duration: 0,
                        skipped: true,
                    });
                }
                break;
            }
        }
        return results;
    }
    /**
     * Check if execution should continue after an error
     */
    shouldContinue(exitCode, continueOnError) {
        if (continueOnError === true) {
            return true;
        }
        if (typeof continueOnError === "number") {
            return exitCode <= continueOnError;
        }
        return false;
    }
    /**
     * Execute command across all submodules with concurrency control
     */
    async execute(options, onProgress) {
        const submodules = await this.listSubmodules(options.recursive ?? false, options.includeTemplates ?? false, options.ignorePattern);
        const jobs = Math.max(1, options.jobs ?? 1);
        const results = [];
        let aborted = false;
        if (jobs === 1) {
            // Sequential execution
            for (const sub of submodules) {
                if (aborted) {
                    results.push({
                        name: sub.name,
                        path: sub.path,
                        success: false,
                        exitCode: 0,
                        stdout: "",
                        stderr: "",
                        duration: 0,
                        skipped: true,
                    });
                    continue;
                }
                const result = await this.executeInSubmodule(sub, options.command, onProgress);
                results.push(result);
                if (!result.success && !this.shouldContinue(result.exitCode, options.continueOnError)) {
                    aborted = true;
                }
            }
        }
        else {
            // Group submodules by immediate parent directory to avoid git lock conflicts
            // Siblings run sequentially, cousins (different parents) run in parallel
            // Groups larger than `jobs` are split into chunks of `jobs` to improve slot utilisation
            const groups = this.groupByParent(submodules, jobs);
            // Sort groups by size descending so larger groups start first
            // This prevents sequential tail where a large group finishes alone
            const groupNames = Object.keys(groups).sort((a, b) => groups[b].length - groups[a].length);
            // Execute groups in parallel, but submodules within each group sequentially
            const executingGroups = new Set();
            const pendingGroups = [...groupNames];
            while (pendingGroups.length > 0 || executingGroups.size > 0) {
                // Start new groups up to job limit
                while (!aborted && pendingGroups.length > 0 && executingGroups.size < jobs) {
                    const groupName = pendingGroups.shift();
                    const groupSubs = groups[groupName];
                    const groupPromise = this.executeGroupSequentially(groupSubs, options.command, options.continueOnError, onProgress, () => aborted);
                    executingGroups.add(groupPromise);
                    groupPromise.then((groupResults) => {
                        executingGroups.delete(groupPromise);
                        results.push(...groupResults);
                        // Check if any result should abort
                        for (const r of groupResults) {
                            if (!r.success && !r.skipped && !this.shouldContinue(r.exitCode, options.continueOnError)) {
                                aborted = true;
                                break;
                            }
                        }
                    });
                }
                // If aborted, skip remaining groups
                if (aborted && pendingGroups.length > 0) {
                    for (const groupName of pendingGroups) {
                        for (const sub of groups[groupName]) {
                            results.push({
                                name: sub.name,
                                path: sub.path,
                                success: false,
                                exitCode: 0,
                                stdout: "",
                                stderr: "",
                                duration: 0,
                                skipped: true,
                            });
                        }
                    }
                    pendingGroups.length = 0;
                }
                // Wait for at least one group to complete
                if (executingGroups.size > 0) {
                    await Promise.race([...executingGroups]);
                }
            }
        }
        // Sort results by original order
        const pathOrder = new Map(submodules.map((s, i) => [s.path, i]));
        results.sort((a, b) => (pathOrder.get(a.path) ?? 0) - (pathOrder.get(b.path) ?? 0));
        return {
            results,
            totalCount: results.length,
            successCount: results.filter((r) => r.success).length,
            failedCount: results.filter((r) => !r.success && !r.skipped).length,
            skippedCount: results.filter((r) => r.skipped).length,
            aborted,
        };
    }
}
//# sourceMappingURL=foreach-executor.js.map