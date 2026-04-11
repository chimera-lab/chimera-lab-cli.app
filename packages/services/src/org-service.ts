/**
 * Organization Service
 *
 * High-level operations for organization management.
 */

import type { RepoModel, RepoSuffix, OrgConfig } from "@chimera-lab/core";
import { PathResolver, getPathResolver } from "./path-resolver.js";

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
