/**
 * Organization Service
 *
 * High-level operations for organization management.
 */

import { resolve } from "node:path";
import type { RepoModel, RepoSuffix, OrgConfig } from "@chimera-lab/core";
import { PathResolver, getPathResolver } from "./path-resolver.js";
import { SettingsService } from "./settings-service.js";

/**
 * Repository filter options
 */
export interface RepoFilter {
  /** Filter by suffix type */
  suffix?: RepoSuffix;
  /** Filter by pattern (glob or regex) */
  pattern?: string;
  /** Include template repos */
  includeTemplates?: boolean;
  /** Include planned/placeholder repos */
  includePlanned?: boolean;
}

/**
 * Organization statistics
 */
export interface OrgStats {
  totalRepos: number;
  bySuffix: Record<string, number>;
  byLevel: Record<number, number>;
  templateCount: number;
}

/**
 * Organization Service
 */
export class OrgService {
  private readonly resolver: PathResolver;
  private cachedRepos: RepoModel[] | null = null;

  constructor(resolver?: PathResolver) {
    this.resolver = resolver ?? getPathResolver();
  }

  /**
   * Get all repositories
   */
  async getAllRepos(): Promise<RepoModel[]> {
    if (this.cachedRepos) return this.cachedRepos;

    this.cachedRepos = await this.resolver.getRepos();
    return this.cachedRepos;
  }

  /**
   * Get repositories matching filter
   */
  async getReposByFilter(filter: RepoFilter): Promise<RepoModel[]> {
    const repos = await this.getAllRepos();

    return repos.filter((repo) => {
      // Filter by suffix
      if (filter.suffix && repo.suffix !== filter.suffix) {
        return false;
      }

      // Filter by pattern
      if (filter.pattern) {
        const regex = new RegExp(filter.pattern);
        if (!regex.test(repo.name)) {
          return false;
        }
      }

      // Filter out templates
      if (!filter.includeTemplates && repo.isTemplate) {
        return false;
      }

      // Filter out planned
      if (!filter.includePlanned && repo.isPlanned) {
        return false;
      }

      return true;
    });
  }

  /**
   * Get topic repositories
   */
  async getTopicRepos(): Promise<RepoModel[]> {
    return this.getReposByFilter({ suffix: ".topic" });
  }

  /**
   * Get repositories by template type
   */
  async getReposByTemplate(templateName: string): Promise<RepoModel[]> {
    const repos = await this.getAllRepos();
    return repos.filter((repo) => repo.template === templateName);
  }

  /**
   * Get organization statistics
   */
  async getStats(): Promise<OrgStats> {
    const repos = await this.getAllRepos();

    const bySuffix: Record<string, number> = {};
    const byLevel: Record<number, number> = {};
    let templateCount = 0;

    for (const repo of repos) {
      // Count by suffix
      const suffix = repo.suffix ?? "unknown";
      bySuffix[suffix] = (bySuffix[suffix] ?? 0) + 1;

      // Count by level
      byLevel[repo.level] = (byLevel[repo.level] ?? 0) + 1;

      // Count templates
      if (repo.isTemplate) templateCount++;
    }

    return {
      totalRepos: repos.length,
      bySuffix,
      byLevel,
      templateCount,
    };
  }

  /**
   * Get repositories discovered from a specific root path (bypasses cache).
   */
  async getReposFromPath(rootPath: string): Promise<RepoModel[]> {
    return this.resolver.getRepos(resolve(rootPath));
  }

  /**
   * Render topic repositories as a hierarchical markdown bullet list.
   *
   * @param options.depth  Maximum nesting depth to render (0 = root topics only).
   * @param options.rootPath  Absolute (or cwd-relative) path to scan instead of the auto-detected org root.
   */
  async getTopicBulletList(options?: { depth?: number; rootPath?: string }): Promise<string> {
    const repos = options?.rootPath
      ? await this.resolver.getRepos(resolve(options.rootPath))
      : await this.getAllRepos();
    const topicRepos = repos.filter((r) => r.suffix === ".topic");

    if (topicRepos.length === 0) return "_No topic repositories found._";

    const maxDepth = options?.depth;
    type Topic = (typeof topicRepos)[number];

    const childrenMap = new Map<string, Topic[]>();
    const ROOT = "__root__";
    for (const t of topicRepos) {
      let parent: Topic | undefined;
      for (const cand of topicRepos) {
        if (cand.path === t.path) continue;
        if (t.path.startsWith(cand.path + "/")) {
          if (!parent || cand.path.length > parent.path.length) parent = cand;
        }
      }
      const key = parent ? parent.path : ROOT;
      if (!childrenMap.has(key)) childrenMap.set(key, []);
      childrenMap.get(key)!.push(t);
    }
    for (const arr of childrenMap.values()) {
      arr.sort((a, b) => a.name.localeCompare(b.name));
    }

    const lines: string[] = [];
    const render = (parentKey: string, currentDepth: number): void => {
      if (maxDepth !== undefined && currentDepth > maxDepth) return;
      const children = childrenMap.get(parentKey) ?? [];
      for (const t of children) {
        const indent = "  ".repeat(currentDepth);
        const name = t.name.replace(/\.topic$/, "");
        const meta = new SettingsService(t.path).loadMetadata();
        const desc = meta?.description?.trim();
        const childCount = (childrenMap.get(t.path) ?? []).length;
        const descPart = desc ? ` — _${desc}_` : "";
        const countPart =
          childCount === 0
            ? ""
            : childCount === 1
              ? " (1 sub-topic)"
              : ` (${childCount} sub-topics)`;
        lines.push(`${indent}- **${name}**${descPart}${countPart}`);
        render(t.path, currentDepth + 1);
      }
    };
    render(ROOT, 0);

    return lines.join("\n");
  }

  /**
   * Get organization configuration
   */
  async getOrgConfig(): Promise<OrgConfig | null> {
    const orgPath = await this.resolver.getOrgPath();
    if (!orgPath) return null;

    const name = orgPath.split("/").pop() ?? "unknown";

    return {
      name,
      rootPath: orgPath,
    };
  }

  /**
   * Clear cached data
   */
  clearCache(): void {
    this.cachedRepos = null;
  }
}

/**
 * Singleton instance
 */
let serviceInstance: OrgService | null = null;

export function getOrgService(): OrgService {
  if (!serviceInstance) {
    serviceInstance = new OrgService();
  }
  return serviceInstance;
}
