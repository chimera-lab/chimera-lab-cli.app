/**
 * GitHub Backend Factory
 *
 * Creates the appropriate GitHub backend based on configuration.
 */
import type { GitHubBackend } from "./backend.js";
/**
 * Backend type preference
 */
export type BackendType = "cli" | "api" | "auto";
/**
 * Get GitHub backend for a repository
 *
 * Selection priority:
 * 1. CHIMERA_LAB_CLI_GITHUB_BACKEND env var (cli|api)
 * 2. gh CLI if available and authenticated
 * 3. CHIMERA_LAB_CLI_GITHUB_TOKEN token if set
 * 4. Throws error if neither available
 */
export declare function getGitHubBackend(repoPath: string, owner?: string, repo?: string, preference?: BackendType): Promise<GitHubBackend>;
/**
 * Check which backends are available
 */
export declare function checkBackendStatus(repoPath: string): Promise<{
    cli: boolean;
    api: boolean;
    preferred: string;
}>;
//# sourceMappingURL=factory.d.ts.map