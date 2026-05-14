/**
 * GitHub Backend Factory
 *
 * Creates the appropriate GitHub backend based on configuration.
 */

import { execSync } from "node:child_process";
import type { GitHubBackend } from "./backend.js";
import { GitHubCLIBackend } from "./cli-backend.js";
import { GitHubAPIBackend } from "./api-backend.js";

/**
 * Backend type preference
 */
export type BackendType = "cli" | "api" | "auto";

function isBackendType(value: string): value is BackendType {
  return value === "cli" || value === "api" || value === "auto";
}

/**
 * Get GitHub backend for a repository
 *
 * Selection priority:
 * 1. CHIMERA_LAB_CLI_GITHUB_BACKEND env var (cli|api)
 * 2. gh CLI if available and authenticated
 * 3. CHIMERA_LAB_CLI_GITHUB_TOKEN token if set
 * 4. Throws error if neither available
 */
export async function getGitHubBackend(
  repoPath: string,
  owner?: string,
  repo?: string,
  preference?: BackendType
): Promise<GitHubBackend> {
  // Check environment override
  const envValue = process.env["CHIMERA_LAB_CLI_GITHUB_BACKEND"];
  const envBackend = envValue && isBackendType(envValue) ? envValue : undefined;
  const backendType = preference ?? envBackend ?? "auto";

  if (backendType === "cli") {
    const backend = new GitHubCLIBackend(repoPath);
    if (await backend.isAvailable()) {
      return backend;
    }
    throw new Error(
      "GitHub CLI backend requested but gh is not available or not authenticated. Run: gh auth login"
    );
  }

  if (backendType === "api") {
    const backend = createAPIBackend(repoPath, owner, repo);
    if (backend && (await backend.isAvailable())) {
      return backend;
    }
    throw new Error(
      "GitHub API backend requested but CHIMERA_LAB_CLI_GITHUB_TOKEN token not set or invalid"
    );
  }

  // Auto-detect: try CLI first, then API
  const cliBackend = new GitHubCLIBackend(repoPath);
  if (await cliBackend.isAvailable()) {
    return cliBackend;
  }

  const apiBackend = createAPIBackend(repoPath, owner, repo);
  if (apiBackend && (await apiBackend.isAvailable())) {
    return apiBackend;
  }

  throw new Error(
    "No GitHub backend available. Either:\n" +
      "  1. Install and authenticate gh CLI: gh auth login\n" +
      "  2. Set CHIMERA_LAB_CLI_GITHUB_TOKEN environment variable with a GitHub token"
  );
}

/**
 * Create API backend if token and repo info available
 */
function createAPIBackend(
  repoPath: string,
  owner?: string,
  repo?: string
): GitHubAPIBackend | null {
  const token = process.env["CHIMERA_LAB_CLI_GITHUB_TOKEN"];
  if (!token) return null;

  // Get owner/repo from git remote if not provided
  const [resolvedOwner, resolvedRepo] =
    owner && repo ? [owner, repo] : getOwnerRepoFromRemote(repoPath);

  if (!resolvedOwner || !resolvedRepo) return null;

  return new GitHubAPIBackend(token, resolvedOwner, resolvedRepo);
}

/**
 * Extract owner and repo from git remote
 */
function getOwnerRepoFromRemote(repoPath: string): [string | null, string | null] {
  try {
    const remote = execSync("git remote get-url origin", {
      cwd: repoPath,
      encoding: "utf-8",
      stdio: ["pipe", "pipe", "pipe"],
    }).trim();

    // Parse SSH format: git@github.com:owner/repo.git
    // Parse HTTPS format: https://github.com/owner/repo.git
    const match = remote.match(/github\.com[:/]([^/]+)\/([^/]+?)(?:\.git)?$/);
    if (match) {
      return [match[1] ?? null, match[2] ?? null];
    }
  } catch {
    // Ignore errors
  }

  return [null, null];
}

/**
 * Check which backends are available
 */
export async function checkBackendStatus(
  repoPath: string
): Promise<{ cli: boolean; api: boolean; preferred: string }> {
  const cliBackend = new GitHubCLIBackend(repoPath);
  const cliAvailable = await cliBackend.isAvailable();

  const apiAvailable = !!process.env["CHIMERA_LAB_CLI_GITHUB_API"];

  return {
    cli: cliAvailable,
    api: apiAvailable,
    preferred: cliAvailable ? "cli" : apiAvailable ? "api" : "none",
  };
}
