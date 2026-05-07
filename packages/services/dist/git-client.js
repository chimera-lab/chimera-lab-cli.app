/**
 * Git Client
 *
 * Wrapper for git operations using simple-git.
 */
import { rmSync } from "node:fs";
import { join } from "node:path";
import { simpleGit } from "simple-git";
/**
 * Git Client
 */
export class GitClient {
    git;
    constructor(repoPath, options) {
        this.git = simpleGit(repoPath, options);
    }
    /**
     * Check if directory is a git repository
     */
    async isRepo() {
        return this.git.checkIsRepo();
    }
    /**
     * Get repository root
     */
    async getRoot() {
        return (await this.git.revparse(["--show-toplevel"])).trim();
    }
    /**
     * Get current branch
     */
    async getCurrentBranch() {
        const result = await this.git.branch();
        return result.current;
    }
    /**
     * Get default branch
     */
    async getDefaultBranch() {
        try {
            const result = await this.git.raw([
                "symbolic-ref",
                "refs/remotes/origin/HEAD",
                "--short",
            ]);
            return result.trim().replace("origin/", "");
        }
        catch {
            // Fallback to main
            return "main";
        }
    }
    /**
     * Get status
     */
    async getStatus() {
        const status = await this.git.status();
        return {
            modified: status.modified,
            created: status.created,
            deleted: status.deleted,
            staged: status.staged,
            isClean: status.isClean(),
        };
    }
    /**
     * Stage files
     */
    async add(files) {
        await this.git.add(files);
    }
    /**
     * Commit changes
     */
    async commit(message) {
        const result = await this.git.commit(message);
        return result.commit;
    }
    /**
     * Push to remote
     */
    async push(remote = "origin", branch) {
        const args = branch ? [remote, branch] : [remote];
        await this.git.push(args);
    }
    /**
     * Pull from remote
     */
    async pull(remote = "origin", branch) {
        await this.git.pull(remote, branch);
    }
    /**
     * Get remote URL
     */
    async getRemoteUrl(remote = "origin") {
        try {
            const remotes = await this.git.getRemotes(true);
            const target = remotes.find((r) => r.name === remote);
            return target?.refs.fetch ?? null;
        }
        catch {
            return null;
        }
    }
    /**
     * List submodules
     */
    async listSubmodules() {
        try {
            const output = await this.git.raw(["submodule", "status"]);
            const lines = output.trim().split("\n").filter(Boolean);
            const submodules = [];
            for (const line of lines) {
                const match = line.match(/^[\s+-]?([a-f0-9]+)\s+(\S+)/);
                if (match) {
                    const path = match[2] ?? "";
                    const name = path.split("/").pop() ?? path;
                    // Get URL from .gitmodules
                    let url = "";
                    let branch;
                    try {
                        url = (await this.git.raw(["config", "-f", ".gitmodules", `submodule.${path}.url`])).trim();
                        branch =
                            (await this.git.raw([
                                "config",
                                "-f",
                                ".gitmodules",
                                `submodule.${path}.branch`,
                            ])).trim() || undefined;
                    }
                    catch {
                        // Ignore config read errors
                    }
                    submodules.push({ name, path, url, branch });
                }
            }
            return submodules;
        }
        catch {
            return [];
        }
    }
    /**
     * Update submodules
     */
    async updateSubmodules(init, recursive) {
        const args = ["submodule", "update"];
        if (init)
            args.push("--init");
        if (recursive)
            args.push("--recursive");
        await this.git.raw(args);
    }
    /**
     * Pull a submodule to the latest remote commit on its configured branch.
     * Equivalent to `git submodule update --remote -- <path>`.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     */
    async updateSubmoduleRemote(submodulePath) {
        await this.git.raw(["submodule", "update", "--remote", "--", submodulePath]);
    }
    /**
     * Initialize specific submodules (or all when omitted)
     */
    async initSubmodules(paths, recursive = false) {
        const args = ["submodule", "update", "--init"];
        if (recursive)
            args.push("--recursive");
        if (paths && paths.length > 0) {
            args.push("--", ...paths);
        }
        await this.git.raw(args);
    }
    /**
     * Deinitialize specific submodules
     */
    async deinitSubmodules(paths) {
        if (paths.length === 0) {
            return;
        }
        await this.git.raw(["submodule", "deinit", "-f", "--", ...paths]);
    }
    /**
     * Get submodule status
     */
    async submoduleStatus() {
        try {
            const output = await this.git.raw(["submodule", "status"]);
            const lines = output.trim().split("\n").filter(Boolean);
            return lines.map((line) => {
                const prefix = line.charAt(0);
                const match = line.match(/^[\s+-]?([a-f0-9]+)\s+(\S+)/);
                const commit = match?.[1];
                const path = match?.[2] ?? "";
                const name = path.split("/").pop() ?? path;
                return {
                    name,
                    path,
                    initialized: prefix !== "-",
                    upToDate: prefix === " " || !prefix.match(/[-+]/),
                    commit,
                };
            });
        }
        catch {
            return [];
        }
    }
    /**
     * Check if there are uncommitted changes
     */
    async hasChanges() {
        const status = await this.getStatus();
        return !status.isClean;
    }
    /**
     * Get submodule paths for use in glob ignore patterns.
     * Uses `git ls-files --stage` to find gitlink entries (mode 160000),
     * which is reliable even when .gitmodules is inconsistent with the index.
     * Returns paths with /** suffix for glob compatibility.
     */
    async getSubmoduleIgnorePatterns() {
        const paths = await this.listSubmodulePathsFromIndex();
        return paths.map((p) => `${p}/**`);
    }
    /**
     * Get plain submodule paths (sorted).
     */
    async getSubmodulePaths() {
        const paths = await this.listSubmodulePathsFromIndex();
        return paths.sort((a, b) => a.localeCompare(b));
    }
    /**
     * List submodule paths from the git index (mode 160000 entries).
     * Does not rely on .gitmodules parsing — avoids fatal errors from
     * inconsistent or partially-registered submodule configurations.
     */
    async listSubmodulePathsFromIndex() {
        try {
            const output = await this.git.raw(["ls-files", "--stage"]);
            const paths = [];
            for (const line of output.split("\n")) {
                // Format: <mode> <hash> <stage>\t<path>
                if (line.startsWith("160000 ")) {
                    const tab = line.indexOf("\t");
                    if (tab >= 0) {
                        const p = line.slice(tab + 1).trim();
                        if (p)
                            paths.push(p);
                    }
                }
            }
            return paths;
        }
        catch {
            return [];
        }
    }
    /**
     * List repository files using git ls-files.
     */
    async listFiles(options = {}) {
        const args = ["ls-files", "-z"];
        const { cached = true, others = true, modified = false, excludeStandard = true, } = options;
        if (cached) {
            args.push("--cached");
        }
        if (others) {
            args.push("--others");
        }
        if (modified) {
            args.push("--modified");
        }
        if (excludeStandard && others) {
            args.push("--exclude-standard");
        }
        const output = await this.git.raw(args);
        return Array.from(new Set(output
            .split("\0")
            .map((entry) => entry.trim())
            .filter(Boolean))).sort((left, right) => left.localeCompare(right));
    }
    /**
     * Resolve a git revision hash.
     */
    async getRevisionHash(revision = "HEAD") {
        try {
            return (await this.git.revparse([revision])).trim();
        }
        catch {
            return null;
        }
    }
    /**
     * Get diff for file
     */
    async getDiff(file) {
        return this.git.diff(file ? [file] : []);
    }
    /**
     * Get raw git instance for advanced operations
     */
    getRawGit() {
        return this.git;
    }
    /**
     * Checkout a local branch. If the branch doesn't exist locally yet, create it
     * tracking origin/<branch> (detached HEAD → branch).
     */
    async checkout(branch) {
        try {
            await this.git.checkout(branch);
        }
        catch {
            // Branch doesn't exist locally — create it tracking the remote
            await this.git.raw(["checkout", "-B", branch, `origin/${branch}`]);
        }
    }
    /**
     * Fetch latest from remote for a submodule.
     * @param absoluteSubmodulePath - absolute filesystem path to the submodule directory
     */
    async fetchSubmodule(absoluteSubmodulePath) {
        const subGit = simpleGit(absoluteSubmodulePath);
        await subGit.fetch();
    }
    /**
     * Read the configured branch for a submodule from .gitmodules.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     */
    async getSubmoduleBranch(submodulePath) {
        try {
            const result = await this.git.raw([
                "config",
                "-f",
                ".gitmodules",
                `submodule.${submodulePath}.branch`,
            ]);
            return result.trim() || null;
        }
        catch {
            return null;
        }
    }
    /**
     * Get the remote HEAD hash for a submodule (after fetching).
     * @param absoluteSubmodulePath - absolute path to the submodule directory
     * @param branch - remote branch to resolve (default: uses FETCH_HEAD)
     */
    async getSubmoduleRemoteHash(absoluteSubmodulePath, branch) {
        try {
            const subGit = simpleGit(absoluteSubmodulePath);
            const ref = branch ? `origin/${branch}` : "FETCH_HEAD";
            const result = await subGit.revparse([ref]);
            return result.trim() || null;
        }
        catch {
            return null;
        }
    }
    /**
     * Get the actual git directory (resolves gitdir references for submodules).
     * Equivalent to `git rev-parse --git-dir`.
     */
    async getGitDir() {
        const result = await this.git.raw(["rev-parse", "--git-dir"]);
        const gitDir = result.trim();
        // resolve relative paths (e.g. ".git") against the repo root
        if (gitDir === ".git" || !gitDir.startsWith("/")) {
            const root = await this.getRoot();
            return join(root, gitDir);
        }
        return gitDir;
    }
    /**
     * Re-register a submodule on a different branch.
     * Deinits and removes the existing submodule, then re-adds it on the given branch.
     * Rolls back staged index changes when the re-add fails.
     * @param submodulePath - relative path of the submodule (e.g. ".chimera-lab/.template")
     * @param remoteUrl - remote URL for the submodule
     * @param branch - target branch to track
     */
    async reRegisterSubmodule(submodulePath, remoteUrl, branch) {
        // Snapshot existing .gitmodules entry so we can roll back on failure
        let savedUrl = "";
        let savedBranch = "";
        try {
            savedUrl = (await this.git.raw(["config", "-f", ".gitmodules", `submodule.${submodulePath}.url`])).trim();
            savedBranch = (await this.git.raw(["config", "-f", ".gitmodules", `submodule.${submodulePath}.branch`])).trim();
        }
        catch {
            // No existing entry — nothing to snapshot
        }
        // Deinit
        try {
            await this.git.raw(["submodule", "deinit", "-f", "--", submodulePath]);
        }
        catch {
            // Best effort
        }
        // Remove from git index (stages the deletion)
        try {
            await this.git.raw(["rm", "-f", submodulePath]);
        }
        catch {
            // Best effort
        }
        // Remove cached modules dir.
        // Use `git rev-parse --git-dir` instead of joining from the work-tree root,
        // because when this repo is itself a submodule, `.git` is a gitdir file (not
        // a directory), so `join(root, ".git", "modules", ...)` would produce an
        // invalid path and throw ENOTDIR.
        const gitDir = await this.getGitDir();
        const modulesDir = join(gitDir, "modules", ...submodulePath.split("/"));
        rmSync(modulesDir, { recursive: true, force: true });
        // Re-add on the specified branch — roll back staged index changes on failure
        try {
            await this.git.raw(["submodule", "add", "--branch", branch, remoteUrl, submodulePath]);
            await this.git.raw(["submodule", "update", "--init", "--", submodulePath]);
        }
        catch (err) {
            // Roll back: unstage the deletion so the working tree is not left dirty
            try {
                await this.git.raw(["checkout", "HEAD", "--", submodulePath]);
            }
            catch {
                // Best effort restore
            }
            try {
                if (savedUrl) {
                    await this.git.raw([
                        "config", "-f", ".gitmodules", `submodule.${submodulePath}.url`, savedUrl,
                    ]);
                }
                if (savedBranch) {
                    await this.git.raw([
                        "config", "-f", ".gitmodules", `submodule.${submodulePath}.branch`, savedBranch,
                    ]);
                }
            }
            catch {
                // Best effort restore
            }
            throw err;
        }
    }
}
//# sourceMappingURL=git-client.js.map