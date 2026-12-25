/**
 * OrgGitHubService
 *
 * Fetches org-level GitHub repository data with disk cache.
 * Works with or without a token (graceful degradation).
 */

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";
import { execSync } from "node:child_process";

const CACHE_TTL_MS = 60 * 60 * 1000; // 1 hour
const CACHE_DIR = join(homedir(), ".cache", "chimera-lab", "github");

export interface OrgRepoStats {
  name: string;
  fullName: string;
  description: string | null;
  language: string | null;
  stars: number;
  forks: number;
  openIssues: number;
  pushedAt: string | null; // ISO date
  htmlUrl: string;
  topics: string[];
  isArchived: boolean;
  isFork: boolean;
}

export interface PinnedRepo {
  name: string;
  description: string | null;
  stars: number;
  language: string | null;
  htmlUrl: string;
}

export interface ReleaseInfo {
  repo: string;
  tagName: string;
  publishedAt: string | null;
  htmlUrl: string;
}

export interface ContributorInfo {
  login: string;
  contributions: number;
  htmlUrl: string;
}

export interface ActivityEntry {
  repo: string;
  date: string;
  commits: number;
}

export class OrgGitHubService {
  private readonly owner: string;
  private readonly token: string | null;
  private readonly baseUrl = "https://api.github.com";

  constructor(owner: string, token?: string) {
    this.owner = owner;
    this.token = token ?? process.env["GITHUB_TOKEN"] ?? null;
  }

  /** Fetch all public org repos, sorted by stars desc */
  async getOrgRepos(): Promise<OrgRepoStats[]> {
    const cacheKey = `org-repos-${this.owner}`;
    const cached = this.loadCache<OrgRepoStats[]>(cacheKey);
    if (cached) return cached;

    const headers: Record<string, string> = {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    // Paginate through all org repos
    const allRepos: OrgRepoStats[] = [];
    let page = 1;
    for (;;) {
      const url = `${this.baseUrl}/orgs/${this.owner}/repos?per_page=100&type=public&sort=pushed&page=${page}`;
      const res = await fetch(url, { headers });
      if (!res.ok) break;
      const data = (await res.json()) as unknown[];
      if (!Array.isArray(data) || data.length === 0) break;
      for (const r of data) {
        const repo = r as Record<string, unknown>;
        allRepos.push({
          name: String(repo["name"] ?? ""),
          fullName: String(repo["full_name"] ?? ""),
          description: repo["description"] != null ? String(repo["description"]) : null,
          language: repo["language"] != null ? String(repo["language"]) : null,
          stars: Number(repo["stargazers_count"] ?? 0),
          forks: Number(repo["forks_count"] ?? 0),
          openIssues: Number(repo["open_issues_count"] ?? 0),
          pushedAt: repo["pushed_at"] != null ? String(repo["pushed_at"]) : null,
          htmlUrl: String(repo["html_url"] ?? ""),
          topics: Array.isArray(repo["topics"]) ? repo["topics"].map(String) : [],
          isArchived: Boolean(repo["archived"] ?? false),
          isFork: Boolean(repo["fork"] ?? false),
        });
      }
      if (data.length < 100) break;
      page++;
    }

    this.saveCache(cacheKey, allRepos);
    return allRepos;
  }

  /** Fetch pinned repos via GraphQL */
  async getPinnedRepos(): Promise<PinnedRepo[]> {
    if (!this.token) return [];

    const cacheKey = `pinned-${this.owner}`;
    const cached = this.loadCache<PinnedRepo[]>(cacheKey);
    if (cached) return cached;

    const query = `
      query($org: String!) {
        organization(login: $org) {
          pinnedItems(first: 6, types: [REPOSITORY]) {
            nodes {
              ... on Repository {
                name
                description
                stargazerCount
                primaryLanguage { name }
                url
              }
            }
          }
        }
      }
    `;
    const res = await fetch("https://api.github.com/graphql", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${this.token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ query, variables: { org: this.owner } }),
    });
    if (!res.ok) return [];
    const json = (await res.json()) as Record<string, unknown>;
    const orgNode = (json["data"] as Record<string, unknown>)?.["organization"] as
      | Record<string, unknown>
      | undefined;
    const items =
      ((orgNode?.["pinnedItems"] as Record<string, unknown>)?.["nodes"] as unknown[]) ?? [];
    const pinned: PinnedRepo[] = items.map((node) => {
      const n = node as Record<string, unknown>;
      return {
        name: String(n["name"] ?? ""),
        description: n["description"] != null ? String(n["description"]) : null,
        stars: Number(n["stargazerCount"] ?? 0),
        language:
          (n["primaryLanguage"] as Record<string, unknown> | null)?.["name"] != null
            ? String((n["primaryLanguage"] as Record<string, unknown>)["name"])
            : null,
        htmlUrl: String(n["url"] ?? ""),
      };
    });
    this.saveCache(cacheKey, pinned);
    return pinned;
  }

  /** Fetch latest release for each non-archived, non-fork repo; return top `count` by publish date */
  async getRecentReleases(owner: string, count: number): Promise<ReleaseInfo[]> {
    const repos = await this.getOrgRepos();
    // limit to 30 repos to avoid rate limiting
    const candidates = repos.filter((r) => !r.isArchived && !r.isFork).slice(0, 30);

    const results: ReleaseInfo[] = [];
    for (const repo of candidates) {
      const cacheKey = `release-${owner}-${repo.name}`;
      const cached = this.loadCache<ReleaseInfo>(cacheKey);
      if (cached) {
        results.push(cached);
        continue;
      }
      try {
        const headers: Record<string, string> = {
          Accept: "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
        };
        if (this.token) headers["Authorization"] = `Bearer ${this.token}`;
        const res = await fetch(`${this.baseUrl}/repos/${owner}/${repo.name}/releases/latest`, {
          headers,
        });
        if (!res.ok) continue;
        const data = (await res.json()) as Record<string, unknown>;
        const rel: ReleaseInfo = {
          repo: repo.name,
          tagName: String(data["tag_name"] ?? ""),
          publishedAt: data["published_at"] != null ? String(data["published_at"]) : null,
          htmlUrl: String(data["html_url"] ?? ""),
        };
        this.saveCache(cacheKey, rel);
        results.push(rel);
      } catch {
        /* ignore per-repo failures */
      }
    }
    return results
      .sort((a, b) => (b.publishedAt ?? "").localeCompare(a.publishedAt ?? ""))
      .slice(0, count);
  }

  /** Fetch the most recent releases of a single repository, newest first */
  async getRepoReleases(repo: string, count: number): Promise<ReleaseInfo[]> {
    const headers: Record<string, string> = {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    };
    if (this.token) headers["Authorization"] = `Bearer ${this.token}`;
    const res = await fetch(
      `${this.baseUrl}/repos/${this.owner}/${repo}/releases?per_page=${count}`,
      { headers }
    );
    if (!res.ok) throw new Error(`Failed to list releases for ${repo}: ${res.status}`);
    const data = (await res.json()) as Array<Record<string, unknown>>;
    return data.map((r) => ({
      repo,
      tagName: String(r["tag_name"] ?? ""),
      publishedAt: r["published_at"] != null ? String(r["published_at"]) : null,
      htmlUrl: String(r["html_url"] ?? ""),
    }));
  }

  /** Aggregate contributors across all non-archived, non-fork repos; return top `count` by total contributions */
  async getContributors(count: number): Promise<ContributorInfo[]> {
    if (!this.token) return [];

    const cacheKey = `contributors-${this.owner}`;
    const cached = this.loadCache<ContributorInfo[]>(cacheKey);
    if (cached) return cached.slice(0, count);

    const repos = await this.getOrgRepos();
    const candidates = repos.filter((r) => !r.isArchived && !r.isFork).slice(0, 20);

    const map = new Map<string, ContributorInfo>();
    const headers: Record<string, string> = {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      Authorization: `Bearer ${this.token}`,
    };

    for (const repo of candidates) {
      try {
        const res = await fetch(
          `${this.baseUrl}/repos/${this.owner}/${repo.name}/contributors?per_page=100`,
          { headers }
        );
        if (!res.ok) continue;
        const data = (await res.json()) as unknown[];
        if (!Array.isArray(data)) continue;
        for (const c of data) {
          const contributor = c as Record<string, unknown>;
          const login = String(contributor["login"] ?? "");
          if (!login || login === "invalid-email-address") continue;
          const contributions = Number(contributor["contributions"] ?? 0);
          const existing = map.get(login);
          if (existing) {
            existing.contributions += contributions;
          } else {
            map.set(login, {
              login,
              contributions,
              htmlUrl: String(contributor["html_url"] ?? `https://github.com/${login}`),
            });
          }
        }
      } catch {
        /* ignore per-repo failures */
      }
    }

    const all = [...map.values()].sort((a, b) => b.contributions - a.contributions);
    this.saveCache(cacheKey, all);
    return all.slice(0, count);
  }

  /** Aggregate recent commit activity (last 30 days) across repos; return top `count` repo+date entries */
  async getRecentActivity(count: number): Promise<ActivityEntry[]> {
    if (!this.token) return [];

    const cacheKey = `activity-${this.owner}`;
    const cached = this.loadCache<ActivityEntry[]>(cacheKey);
    if (cached) return cached.slice(0, count);

    const since = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString();
    const repos = await this.getOrgRepos();
    const candidates = repos.filter((r) => !r.isArchived && !r.isFork).slice(0, 20);

    const repoDateMap = new Map<string, Map<string, number>>();
    const headers: Record<string, string> = {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      Authorization: `Bearer ${this.token}`,
    };

    for (const repo of candidates) {
      try {
        const res = await fetch(
          `${this.baseUrl}/repos/${this.owner}/${repo.name}/commits?since=${since}&per_page=100`,
          { headers }
        );
        if (!res.ok) continue;
        const data = (await res.json()) as unknown[];
        if (!Array.isArray(data) || data.length === 0) continue;

        for (const c of data) {
          const commit = c as Record<string, unknown>;
          const committer = (commit["commit"] as Record<string, unknown> | undefined)?.[
            "committer"
          ] as Record<string, unknown> | undefined;
          const dateStr =
            committer?.["date"] != null ? String(committer["date"]).substring(0, 10) : null;
          if (!dateStr) continue;

          let dateMap = repoDateMap.get(repo.name);
          if (!dateMap) {
            dateMap = new Map<string, number>();
            repoDateMap.set(repo.name, dateMap);
          }
          dateMap.set(dateStr, (dateMap.get(dateStr) ?? 0) + 1);
        }
      } catch {
        /* ignore per-repo failures */
      }
    }

    const entries: ActivityEntry[] = [];
    for (const [repo, dateMap] of repoDateMap) {
      for (const [date, commits] of dateMap) {
        entries.push({ repo, date, commits });
      }
    }
    entries.sort((a, b) => b.date.localeCompare(a.date) || b.commits - a.commits);

    this.saveCache(cacheKey, entries);
    return entries.slice(0, count);
  }

  private loadCache<T>(key: string): T | null {
    try {
      const file = join(CACHE_DIR, `${key}.json`);
      if (!existsSync(file)) return null;
      const raw = JSON.parse(readFileSync(file, "utf-8")) as { ts: number; data: T };
      if (Date.now() - raw.ts > CACHE_TTL_MS) return null;
      return raw.data;
    } catch {
      return null;
    }
  }

  private saveCache<T>(key: string, data: T): void {
    try {
      mkdirSync(CACHE_DIR, { recursive: true });
      const file = join(CACHE_DIR, `${key}.json`);
      writeFileSync(file, JSON.stringify({ ts: Date.now(), data }), "utf-8");
    } catch {
      /* ignore cache write failures */
    }
  }
}

/**
 * Read org owner from:
 * 1. `.chimera-lab/meta.json` → `org.github_owner` or `org.name`
 * 2. `git remote get-url origin` → parse GitHub owner
 * 3. Fallback: `"chimera-lab"`
 */
export function getOrgOwner(): string {
  // 1. Try .chimera-lab/meta.json
  try {
    const metaPath = join(process.cwd(), ".chimera-lab", "meta.json");
    if (existsSync(metaPath)) {
      const meta = JSON.parse(readFileSync(metaPath, "utf-8")) as Record<string, unknown>;
      const org = meta["org"] as Record<string, unknown> | undefined;
      if (org) {
        const githubOwner = org["github_owner"];
        if (githubOwner && typeof githubOwner === "string") return githubOwner;
        const orgName = org["name"];
        if (orgName && typeof orgName === "string") return orgName;
      }
    }
  } catch {
    /* fall through */
  }

  // 2. Try git remote URL
  try {
    const remote = execSync("git remote get-url origin 2>/dev/null", {
      encoding: "utf-8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    const match = remote.match(/github\.com[:/]([^/]+)\//);
    if (match?.[1]) return match[1];
  } catch {
    /* fall through */
  }

  // 3. Ultimate fallback
  return "chimera-lab";
}
