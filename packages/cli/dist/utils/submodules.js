/**
 * Submodule utilities
 *
 * Helper functions for excluding submodules from file operations.
 */
import { GitClient } from "@chimera-lab/services";
/**
 * Default ignore patterns for glob operations
 */
export const DEFAULT_IGNORE = [
    "node_modules/**",
    "dist/**",
    ".git/**",
    "vendor/**",
    "__pycache__/**",
];
/**
 * Get ignore patterns including submodules for a repository
 *
 * @param repoPath - Repository root path
 * @returns Array of glob ignore patterns
 */
export async function getIgnorePatterns(repoPath) {
    const gitClient = new GitClient(repoPath);
    const submodulePatterns = await gitClient.getSubmoduleIgnorePatterns();
    return [...DEFAULT_IGNORE, ...submodulePatterns];
}
/**
 * Get submodule paths for a repository
 *
 * @param repoPath - Repository root path
 * @returns Array of submodule relative paths
 */
export async function getSubmodulePaths(repoPath) {
    const gitClient = new GitClient(repoPath);
    const submodules = await gitClient.listSubmodules();
    return submodules.map((s) => s.path);
}
//# sourceMappingURL=submodules.js.map