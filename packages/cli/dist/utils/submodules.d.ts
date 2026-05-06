/**
 * Submodule utilities
 *
 * Helper functions for excluding submodules from file operations.
 */
/**
 * Default ignore patterns for glob operations
 */
export declare const DEFAULT_IGNORE: string[];
/**
 * Get ignore patterns including submodules for a repository
 *
 * @param repoPath - Repository root path
 * @returns Array of glob ignore patterns
 */
export declare function getIgnorePatterns(repoPath: string): Promise<string[]>;
/**
 * Get submodule paths for a repository
 *
 * @param repoPath - Repository root path
 * @returns Array of submodule relative paths
 */
export declare function getSubmodulePaths(repoPath: string): Promise<string[]>;
//# sourceMappingURL=submodules.d.ts.map