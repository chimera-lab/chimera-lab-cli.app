/**
 * Path Resolver
 *
 * Centralized path discovery for organizations and repositories.
 */

import { existsSync, readdirSync, statSync } from "node:fs";
import { isAbsolute, join, dirname, relative, resolve, sep } from "node:path";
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
 * Walk upward from `startPath` and return the nearest directory containing a
 * `.git` entry (directory or gitdir pointer file), or `null` if none exists.
 */
export function findGitRoot(startPath: string): string | null {
  let current = resolve(startPath);
  for (;;) {
    if (existsSync(join(current, ".git"))) return current;
    const parent = dirname(current);
    if (parent === current) return null;
    current = parent;
  }
}

/**
 * True when `targetPath` is `basePath` itself or lies inside it.
 * Only a real `..` path segment counts as escaping; names such as `..foo` are descendants.
 */
export function isSameOrDescendantPath(basePath: string, targetPath: string): boolean {
  const rel = relative(resolve(basePath), resolve(targetPath));
  if (rel === "") return true;
  if (isAbsolute(rel)) return false;
  return rel.split(sep)[0] !== "..";
}

/**
 * Outcome of evaluating the `CHIMERA_LAB_CLI_ORG_PATH` override for a target.
 */
export type OrgOverrideResolution =
  | { kind: "none" }
  | { kind: "valid"; root: string }
  | { kind: "invalid"; path: string; reason: string };

/**
 * Shared override rule used by every ORG lookup (classification and config/pattern).
 * The override is valid only when it is an existing directory that is the target
 * itself or one of its ancestors.
 */
export function resolveOrgOverride(
  targetPath: string,
  envValue: string | undefined = process.env["CHIMERA_LAB_CLI_ORG_PATH"]
): OrgOverrideResolution {
  if (envValue === undefined || envValue.trim() === "") return { kind: "none" };

  const envAbs = resolve(envValue);
  if (!existsSync(envAbs) || !statSync(envAbs).isDirectory()) {
    return { kind: "invalid", path: envValue, reason: "is not an existing directory" };
  }
  if (!isSameOrDescendantPath(envAbs, targetPath)) {
    return { kind: "invalid", path: envValue, reason: "is not an ancestor of the target" };
  }
  return { kind: "valid", root: envAbs };
}

/**
 * Result of resolving the organization root that anchors a classification target.
 */
export interface TargetOrgRootResolution {
  /** Resolved root, or `null` when neither an org root nor a git root exists. */
  root: string | null;
  /** Where the root came from. */
  source: "env" | "detected" | "git" | "none";
  /** Set when `CHIMERA_LAB_CLI_ORG_PATH` was present but unusable. */
  invalidOverride?: { path: string; reason: string };
}

/**
 * Resolve the organization root for a classification target.
 *
 * Rules:
 * 1. `CHIMERA_LAB_CLI_ORG_PATH` is used only if it is an existing directory that
 *    is the target itself or one of its ancestors. Otherwise it is reported via
 *    `invalidOverride` and detection continues.
 * 2. Otherwise the outermost detected org root above (or at) the target is used.
 * 3. Otherwise the target's Git root anchors the cascade.
 * 4. Otherwise there is no anchor (`root: null`).
 */
export function resolveTargetOrgRoot(
  targetPath: string,
  envValue: string | undefined = process.env["CHIMERA_LAB_CLI_ORG_PATH"]
): TargetOrgRootResolution {
  const absTarget = resolve(targetPath);
  const override = resolveOrgOverride(absTarget, envValue);
  if (override.kind === "valid") return { root: override.root, source: "env" };
  const invalidOverride =
    override.kind === "invalid" ? { path: override.path, reason: override.reason } : undefined;

  const detected = findOrgRoot(absTarget);
  if (detected) return { root: detected, source: "detected", invalidOverride };

  const gitRoot = findGitRoot(absTarget);
  if (gitRoot) return { root: gitRoot, source: "git", invalidOverride };

  return { root: null, source: "none", invalidOverride };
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
   * Uses the same rule as classification (`resolveOrgOverride`):
   * 1. `CHIMERA_LAB_CLI_ORG_PATH` when it is an existing directory that is the
   *    target or one of its ancestors. An unusable override is ignored here and
   *    detection continues; classification reports it as an error issue.
   * 2. Otherwise walk up from the target to find the outermost org marker.
   *
   * @param targetPath Directory to anchor the lookup (defaults to the current directory).
   */
  async getOrgPath(targetPath?: string): Promise<string | null> {
    if (targetPath === undefined && this.orgPath) return this.orgPath;

    const target = resolve(targetPath ?? process.cwd());
    const override = resolveOrgOverride(target);
    const found = override.kind === "valid" ? override.root : findOrgRoot(target);

    if (targetPath === undefined && found) this.orgPath = found;
    return found;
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
