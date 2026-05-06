/**
 * Path Resolver
 *
 * Centralized path discovery for organizations and repositories.
 */
import { existsSync, readdirSync, statSync } from "node:fs";
import { join, basename, dirname } from "node:path";
import { simpleGit } from "simple-git";
/**
 * Known repository suffixes
 */
const KNOWN_SUFFIXES = [
    ".topic",
    ".project",
    ".app",
    ".package",
    ".scaffold",
    ".template",
    ".overview",
    ".diy",
];
/**
 * Path Resolver
 *
 * Discovers organization structure and repository paths.
 */
export class PathResolver {
    orgPath = null;
    /**
     * Get organization root path
     *
     * Priority:
     * 1. Environment variable CHIMERA_LAB_CLI_ORG_PATH
     * 2. Walk up from current directory to find org marker
     */
    async getOrgPath() {
        if (this.orgPath)
            return this.orgPath;
        // Check environment variable
        const envPath = process.env["CHIMERA_LAB_CLI_ORG_PATH"];
        if (envPath && existsSync(envPath)) {
            this.orgPath = envPath;
            return this.orgPath;
        }
        // Walk all the way up from CWD to filesystem root, collecting every
        // directory that looks like an org root. Return the outermost one so that
        // directories that contain many repo-suffixed subdirs (e.g. projects.topic)
        // are never mistaken for the real org root above them.
        let current = process.cwd();
        const candidates = [];
        while (true) {
            if (this.isOrgRoot(current)) {
                candidates.push(current);
            }
            const parent = dirname(current);
            if (parent === current)
                break; // reached filesystem root
            current = parent;
        }
        if (candidates.length > 0) {
            this.orgPath = candidates[candidates.length - 1];
            return this.orgPath;
        }
        return null;
    }
    /**
     * Get current repository path
     *
     * Finds the git root of the current directory.
     */
    async getRepoPath() {
        try {
            const git = simpleGit(process.cwd());
            const isRepo = await git.checkIsRepo();
            if (!isRepo)
                return null;
            const topLevel = await git.revparse(["--show-toplevel"]);
            return topLevel.trim();
        }
        catch {
            return null;
        }
    }
    /**
     * Get repository suffix from name
     */
    getSuffix(repoName) {
        for (const suffix of KNOWN_SUFFIXES) {
            if (repoName.endsWith(suffix)) {
                return suffix;
            }
        }
        return undefined;
    }
    /**
     * Discover all repositories in an organization
     */
    async getRepos(orgPath) {
        const root = orgPath ?? (await this.getOrgPath());
        if (!root)
            return [];
        const repos = [];
        // Find all directories with known suffixes
        const entries = readdirSync(root, { withFileTypes: true });
        for (const entry of entries) {
            if (!entry.isDirectory())
                continue;
            const name = entry.name;
            const suffix = this.getSuffix(name);
            // Skip non-repo directories
            if (!suffix && !this.isGitRepo(join(root, name)))
                continue;
            const repoPath = join(root, name);
            // Check if it's a template
            const isTemplate = suffix === ".template";
            repos.push({
                name,
                path: repoPath,
                suffix,
                level: 0,
                isPlanned: false,
                isTemplate,
                defaultBranch: "main",
            });
            // Check for nested repos (e.g., topic repos with subfolders)
            if (suffix === ".topic") {
                const nestedRepos = await this.getNestedRepos(repoPath, 1);
                repos.push(...nestedRepos);
            }
        }
        return repos;
    }
    /**
     * Get nested repositories within a parent directory
     */
    async getNestedRepos(parentPath, level) {
        const repos = [];
        try {
            const entries = readdirSync(parentPath, { withFileTypes: true });
            for (const entry of entries) {
                if (!entry.isDirectory())
                    continue;
                if (entry.name.startsWith("."))
                    continue;
                const name = entry.name;
                const repoPath = join(parentPath, name);
                const suffix = this.getSuffix(name);
                if (suffix || this.isGitRepo(repoPath)) {
                    repos.push({
                        name,
                        path: repoPath,
                        suffix,
                        level,
                        isPlanned: false,
                        isTemplate: suffix === ".template",
                        defaultBranch: "main",
                    });
                }
            }
        }
        catch {
            // Ignore read errors
        }
        return repos;
    }
    /**
     * Check if directory is an organization root
     */
    isOrgRoot(path) {
        try {
            const entries = readdirSync(path, { withFileTypes: true });
            let repoCount = 0;
            for (const entry of entries) {
                if (!entry.isDirectory())
                    continue;
                if (this.getSuffix(entry.name)) {
                    repoCount++;
                    if (repoCount >= 2)
                        return true;
                }
            }
        }
        catch {
            return false;
        }
        return false;
    }
    /**
     * Check if directory is a git repository
     */
    isGitRepo(path) {
        return existsSync(join(path, ".git"));
    }
}
/**
 * Singleton instance
 */
let resolverInstance = null;
export function getPathResolver() {
    if (!resolverInstance) {
        resolverInstance = new PathResolver();
    }
    return resolverInstance;
}
//# sourceMappingURL=path-resolver.js.map