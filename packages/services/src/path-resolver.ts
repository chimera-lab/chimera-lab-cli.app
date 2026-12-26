/**
 * Path Resolver
 *
 * Centralized path discovery for organizations and repositories.
 */

import { existsSync, readdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { simpleGit } from "simple-git";
import type { RepoModel, RepoSuffix } from "@chimera-lab/core";
import { resolveRepoType } from "@chimera-lab/core";

/**
 * Known repository suffixes
 */
const KNOWN_SUFFIXES: RepoSuffix[] = [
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
 * Check if directory is an organization root.
 * A repo whose type resolves to "org" (meta.json or `.org` suffix) is one;
 * otherwise fall back to counting repo-suffixed children.
 */
function isOrgRootDir(path: string): boolean {
  if (resolveRepoType(path) === "org") return true;
  try {
    const entries = readdirSync(path, { withFileTypes: true });
    let repoCount = 0;

    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      if (KNOWN_SUFFIXES.some((suffix) => entry.name.endsWith(suffix))) {
        repoCount++;
        if (repoCount >= 2) return true;
      }
    }
  } catch {
    return false;
  }

  return false;
}

/**
 * Walk upward from `startPath` to filesystem root, collecting every directory
 * that looks like an organization root. Returns the outermost match, or `null`
 * if no organization root is found.
 */
export function findOrgRoot(startPath: string): string | null {
  let current = startPath;
  const candidates: string[] = [];

  for (;;) {
    if (isOrgRootDir(current)) {
      candidates.push(current);
    }
    const parent = dirname(current);
    if (parent === current) break; // reached filesystem root
    current = parent;
  }

  return candidates.length > 0 ? candidates[candidates.length - 1]! : null;
}

/**
 * Path Resolver
 *
 * Discovers organization structure and repository paths.
 */
export class PathResolver {
  private orgPath: string | null = null;

  /**
   * Get organization root path
   *
   * Priority:
   * 1. Environment variable CHIMERA_LAB_CLI_ORG_PATH
   * 2. Walk up from current directory to find org marker
   */
  async getOrgPath(): Promise<string | null> {
    if (this.orgPath) return this.orgPath;

    // Check environment variable
    const envPath = process.env["CHIMERA_LAB_CLI_ORG_PATH"];
    if (envPath && existsSync(envPath)) {
      this.orgPath = envPath;
      return this.orgPath;
    }

    const found = findOrgRoot(process.cwd());
    if (found) {
      this.orgPath = found;
      return this.orgPath;
    }

    return null;
  }

  /**
   * Get current repository path
   *
   * Finds the git root of the current directory.
   */
  async getRepoPath(): Promise<string | null> {
    try {
      const git = simpleGit(process.cwd());
      const isRepo = await git.checkIsRepo();
      if (!isRepo) return null;

      const topLevel = await git.revparse(["--show-toplevel"]);
      return topLevel.trim();
    } catch {
      return null;
    }
  }

  /**
   * Get repository suffix from name
   */
  getSuffix(repoName: string): RepoSuffix | undefined {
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
  async getRepos(orgPath?: string): Promise<RepoModel[]> {
    const root = orgPath ?? (await this.getOrgPath());
    if (!root) return [];

    const repos: RepoModel[] = [];

    // Find all directories with known suffixes
    const entries = readdirSync(root, { withFileTypes: true });

    for (const entry of entries) {
      if (!entry.isDirectory()) continue;

      const name = entry.name;
      const suffix = this.getSuffix(name);

      // Skip non-repo directories
      if (!suffix && !this.isGitRepo(join(root, name))) continue;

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
  private async getNestedRepos(parentPath: string, level: number): Promise<RepoModel[]> {
    const repos: RepoModel[] = [];

    try {
      const entries = readdirSync(parentPath, { withFileTypes: true });

      for (const entry of entries) {
        if (!entry.isDirectory()) continue;
        if (entry.name.startsWith(".")) continue;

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
    } catch {
      // Ignore read errors
    }

    return repos;
  }

  /**
   * Check if directory is a git repository
   */
  private isGitRepo(path: string): boolean {
    return existsSync(join(path, ".git"));
  }
}

/**
 * Singleton instance
 */
let resolverInstance: PathResolver | null = null;

export function getPathResolver(): PathResolver {
  if (!resolverInstance) {
    resolverInstance = new PathResolver();
  }
  return resolverInstance;
}
