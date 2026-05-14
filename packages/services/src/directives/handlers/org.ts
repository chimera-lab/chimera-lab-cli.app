import { SUFFIX_DESCRIPTIONS } from "@chimera-lab/core";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { getOrgService } from "../../org-service.js";
import { GitClient } from "../../git-client.js";
import { PathResolver } from "../../path-resolver.js";
import { ConfigService } from "../../config-service.js";
import { extractMarkdownFragment } from "../../fragment-resolver.js";
import { detectLicense, getLastCommitDate, getLocalIssuesCount } from "../../local-repo-data.js";
import { mdTable } from "../utils.js";
import { defaultRegistry } from "../registry.js";
import { OrgGitHubService, getOrgOwner } from "../../github/org-github-service.js";

/**
 * Parse the `fragment` param value ("file.md#anchor") into components.
 * Returns null if not provided or malformed.
 */
function parseOrgFragmentParam(
  params: Record<string, string>
): { file: string; anchor: string } | null {
  const raw = params["fragment"] ?? params.fragment;
  if (!raw) return null;
  const hashIdx = raw.indexOf("#");
  if (hashIdx <= 0) return null;
  return {
    file: raw.slice(0, hashIdx).trim(),
    anchor: raw.slice(hashIdx + 1).trim(),
  };
}

/**
 * Read and extract a markdown fragment from a repo's file.
 * Returns the first paragraph of the section content, or null if not found.
 * HTML comments (e.g. CMR/LLM directives) and template placeholders are stripped.
 */
function readRepoFragment(repoPath: string, file: string, anchor: string): string | null {
  const absolutePath = resolve(repoPath, file);
  if (!existsSync(absolutePath)) return null;
  try {
    const content = readFileSync(absolutePath, "utf-8");
    const section = extractMarkdownFragment(content, anchor, "content");
    if (!section) return null;
    const stripped = section
      .replace(/<!--[\s\S]*?-->/g, "")
      .replace(/`directive:[^`]*`/g, "")
      .trim();
    if (!stripped) return null;
    return stripped.split(/\n\n/)[0]?.trim() ?? null;
  } catch {
    return null;
  }
}

defaultRegistry.register({
  group: "org",
  subcommand: "list",
  allowedTypes: [".org"],
  description: "List all repositories in a table",
  handler: async (params) => {
    const service = getOrgService();
    let repos = await service.getAllRepos();

    if (params.suffix) {
      const suffix = params.suffix.startsWith(".") ? params.suffix : `.${params.suffix}`;
      repos = repos.filter((r) => r.suffix === suffix);
    }
    if (params.pattern) {
      const regex = new RegExp(params.pattern);
      repos = repos.filter((r) => regex.test(r.name));
    }

    // Filter out templates by default
    repos = repos.filter((r) => !r.isTemplate);

    if (repos.length === 0) {
      if (params.output === "json")
        return { success: true, content: JSON.stringify({ items: [] }) };
      return { success: true, content: "_No repositories found._" };
    }

    // JSON output mode — return structured data for layout directives
    if (params.output === "json") {
      const items = repos.map((repo) => ({
        name: repo.name,
        suffix: repo.suffix ?? "",
        level: repo.level,
        path: repo.path.replace(process.cwd() + "/", ""),
        url: repo.remoteUrl ?? "",
      }));
      return { success: true, content: JSON.stringify({ items }) };
    }

    const headers = ["Name", "Suffix", "Level", "Path"];
    const rows = repos.map((repo) => [
      repo.name,
      repo.suffix ?? "-",
      String(repo.level),
      repo.path.replace(process.cwd() + "/", ""),
    ]);

    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "topic",
  allowedTypes: [".org"],
  description:
    'List topic repositories as a hierarchical bullet list. Params: depth (max nesting level), path (root dir, default ".").',
  handler: async (params) => {
    const service = getOrgService();
    const depth = params.depth !== undefined ? parseInt(String(params.depth), 10) : undefined;
    const rootPath = params.path ? String(params.path) : undefined;

    // JSON output mode — return structured data for layout directives
    if (params.output === "json") {
      const orgOwner = getOrgOwner();
      const fragmentOpt = parseOrgFragmentParam(params);
      const allRepos = rootPath
        ? await service.getReposFromPath(rootPath)
        : await service.getAllRepos();
      const topicRepos = allRepos.filter((r) => r.suffix === ".topic");
      const items = topicRepos
        .filter((r) => depth === undefined || r.level <= depth)
        .map((r) => {
          const meta = new ConfigService(r.path).loadMetadata();
          const isPublic = meta?.repo?.public === true;
          return {
            name: r.name.replace(/\.topic$/, ""),
            fullName: r.name,
            path: r.path.replace(process.cwd() + "/", ""),
            level: r.level,
            url: `https://github.com/${orgOwner}/${r.name}`,
            github_slug: `${orgOwner}/${r.name}`,
            visibility: isPublic ? "public" : "private",
            local_license: detectLicense(r.path) ?? "",
            local_last_commit: getLastCommitDate(r.path) ?? "",
            local_issues:
              getLocalIssuesCount(meta) !== null ? String(getLocalIssuesCount(meta)) : "",
            description: fragmentOpt
              ? (readRepoFragment(r.path, fragmentOpt.file, fragmentOpt.anchor) ?? "")
              : "",
          };
        });
      return { success: true, content: JSON.stringify({ items }) };
    }

    const content = await service.getTopicBulletList({ depth, rootPath });
    return { success: true, content };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "stats",
  allowedTypes: [".org"],
  description: "Show organization-wide repository statistics by type",
  handler: async (_params) => {
    const service = getOrgService();
    const stats = await service.getStats();

    const totalsTable = mdTable(
      ["Metric", "Count"],
      [
        ["Repositories", String(stats.totalRepos)],
        ["Templates", String(stats.templateCount)],
      ]
    );

    const typeRows = Object.entries(stats.bySuffix)
      .sort(([, ca], [, cb]) => cb - ca)
      .map(([suffix, count]) => [`\`${suffix}\``, String(count)]);
    const typeTable = mdTable(["Type", "Repos"], typeRows);

    const levelRows = Object.entries(stats.byLevel)
      .map(([level, count]) => [Number(level), count] as const)
      .sort(([la], [lb]) => la - lb)
      .map(([level, count]) => [String(level), String(count)]);
    const levelTable = mdTable(["Level", "Count"], levelRows);

    const content = [
      "**Totals**",
      "",
      totalsTable,
      "",
      "**By type**",
      "",
      typeTable,
      "",
      "**By level**",
      "",
      levelTable,
    ].join("\n");

    return { success: true, content };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "summary",
  allowedTypes: [".org"],
  description: "One-line organization statistics summary",
  handler: async (_params) => {
    const service = getOrgService();
    const stats = await service.getStats();
    const typeCount = Object.keys(stats.bySuffix).length;
    const content = `**${stats.totalRepos}** repos · **${stats.templateCount}** templates · **${typeCount}** types`;
    return { success: true, content };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "types",
  allowedTypes: [".org"],
  description: "Show all repo-type suffixes and their purposes",
  handler: async (_params) => {
    const headers = ["Suffix", "Purpose"];
    const rows = Object.entries(SUFFIX_DESCRIPTIONS).map(([suffix, purpose]) => [
      `\`${suffix}\``,
      purpose,
    ]);

    const table = mdTable(headers, rows);
    return { success: true, content: table };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "inheritance",
  allowedTypes: [".org"],
  description: "Show template inheritance tree as a mermaid graph",
  handler: async (_params) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    if (templates.length === 0) {
      return { success: true, content: "_No templates found._" };
    }

    // Build parent map from meta.json
    const parentMap = new Map<string, string | null>();
    for (const tmpl of templates) {
      const meta = new ConfigService(tmpl.path).loadMetadata();
      const parent =
        meta?.repo?.template ?? ((meta as Record<string, unknown>)?.template as string | undefined);
      parentMap.set(tmpl.name, parent ?? null);
    }

    const templateNames = new Set(parentMap.keys());
    const sortedNames = [...templateNames].sort();

    // Mermaid IDs must be alphanumeric/underscore
    const sanitize = (n: string): string => n.replace(/[.-]/g, "_");

    const lines: string[] = ["```mermaid", "graph TD"];

    // Declare nodes (sorted for determinism)
    for (const name of sortedNames) {
      lines.push(`  ${sanitize(name)}[${name}]`);
    }

    // Edges: parent --> child (children sorted alphabetically by iteration order)
    for (const name of sortedNames) {
      const parent = parentMap.get(name);
      if (parent && templateNames.has(parent)) {
        lines.push(`  ${sanitize(parent)} --> ${sanitize(name)}`);
      }
    }

    lines.push("```");

    return { success: true, content: lines.join("\n") };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "submodules",
  allowedTypes: [".org"],
  description: "List all git submodules in a table",
  handler: async (_params) => {
    const cwd = process.cwd();
    const git = new GitClient(cwd);
    const submodules = await git.listSubmodules();

    if (submodules.length === 0) {
      return { success: true, content: "_No submodules found._" };
    }

    const resolver = new PathResolver();
    const headers = ["Name", "Type", "Path"];
    const rows = submodules.map((sub) => {
      const suffix = resolver.getSuffix(sub.name);
      const displayName = suffix ? sub.name.replace(suffix, "") : sub.name;
      const typeName = suffix ? suffix.replace(".", "") : "-";
      return [displayName, typeName, `${sub.path}/`];
    });

    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "map",
  allowedTypes: [".org"],
  description: "Organization structure as a Mermaid graph (org root → topics → child topics)",
  handler: async (_params) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const topicRepos = repos.filter((r) => r.suffix === ".topic");

    if (topicRepos.length === 0) {
      return { success: true, content: "_No topic repositories found._" };
    }

    const sanitize = (n: string): string => n.replace(/[.-]/g, "_");

    // Build parent map: topic.path → nearest parent topic path (or ROOT)
    const ROOT = "__root__";
    const parentMap = new Map<string, string>();
    for (const t of topicRepos) {
      let parent: (typeof topicRepos)[number] | undefined;
      for (const cand of topicRepos) {
        if (cand.path === t.path) continue;
        if (t.path.startsWith(cand.path + "/")) {
          if (!parent || cand.path.length > parent.path.length) parent = cand;
        }
      }
      parentMap.set(t.name, parent ? parent.name : ROOT);
    }

    const sorted = [...topicRepos].sort((a, b) => a.name.localeCompare(b.name));
    const orgName = (await service.getOrgInfo())?.name ?? "chimera-lab.org";
    const orgId = sanitize(orgName);

    const lines: string[] = ["```mermaid", "graph TD"];

    // Org root node
    lines.push(`  ${orgId}["🔬 ${orgName}"]`);

    // Topic nodes
    for (const t of sorted) {
      const label = t.name.replace(/\.topic$/, "");
      lines.push(`  ${sanitize(t.name)}["${label}"]`);
    }

    // Edges
    for (const t of sorted) {
      const parent = parentMap.get(t.name);
      if (parent === ROOT) {
        lines.push(`  ${orgId} --> ${sanitize(t.name)}`);
      } else if (parent) {
        lines.push(`  ${sanitize(parent)} --> ${sanitize(t.name)}`);
      }
    }

    lines.push("```");
    return { success: true, content: lines.join("\n") };
  },
});

// Phase 2 — real implementations

defaultRegistry.register({
  group: "org",
  subcommand: "popular",
  allowedTypes: [".org"],
  description: "Top repositories by star count",
  handler: async (params) => {
    const count = Math.min(Number(params["count"] ?? 10), 50);
    const suffix = params["suffix"] ?? null;
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    let repos = await svc.getOrgRepos();
    repos = repos.filter((r) => !r.isArchived && !r.isFork);
    if (suffix) repos = repos.filter((r) => r.name.endsWith(suffix));
    repos = repos.sort((a, b) => b.stars - a.stars).slice(0, count);
    if (repos.length === 0) return { success: true, content: "", omit: true };
    const headers = ["Repository", "Stars"];
    const rows = repos.map((r) => [`[${r.name}](${r.htmlUrl})`, `⭐ ${r.stars}`]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "pinned",
  allowedTypes: [".org"],
  description: "Pinned repositories in the GitHub organization",
  handler: async (_params) => {
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const pinned = await svc.getPinnedRepos();
    if (pinned.length === 0) {
      return { success: true, content: "", omit: true };
    }
    const headers = ["Repository", "Stars", "Description"];
    const rows = pinned.map((r) => [
      `[${r.name}](${r.htmlUrl})`,
      `⭐ ${r.stars}`,
      r.description ?? "",
    ]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "recent",
  allowedTypes: [".org"],
  description: "Most recently updated repositories",
  handler: async (params) => {
    const count = Math.min(Number(params["count"] ?? 8), 30);
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    let repos = await svc.getOrgRepos();
    repos = repos.filter((r) => !r.isArchived && !r.isFork && r.pushedAt != null);
    repos = repos
      .sort((a, b) => (b.pushedAt ?? "").localeCompare(a.pushedAt ?? ""))
      .slice(0, count);
    if (repos.length === 0) return { success: true, content: "", omit: true };
    const headers = ["Repository", "Last Push"];
    const rows = repos.map((r) => [
      `[${r.name}](${r.htmlUrl})`,
      r.pushedAt ? r.pushedAt.substring(0, 10) : "-",
    ]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "contributors",
  allowedTypes: [".org"],
  description: "Top contributors across all repositories",
  handler: async (params) => {
    const count = Math.min(Number(params["count"] ?? 10), 50);
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const contributors = await svc.getContributors(count);
    if (contributors.length === 0) {
      return {
        success: true,
        content: "_No activity data available. Set GITHUB_TOKEN to enable._",
      };
    }
    const headers = ["Contributor", "Contributions", "Profile"];
    const rows = contributors.map((c) => [
      c.login,
      String(c.contributions),
      `[${c.login}](${c.htmlUrl})`,
    ]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "releases",
  description: "Most recent releases in the organization",
  handler: async (params) => {
    const count = Math.min(Number(params["count"] ?? 5), 20);
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const releases = await svc.getRecentReleases(owner, count);
    if (releases.length === 0) return { success: true, content: "_No recent releases found._" };
    const headers = ["Repository", "Release", "Published"];
    const rows = releases.map((r) => [
      `[${r.repo}](${r.htmlUrl})`,
      r.tagName,
      r.publishedAt ? r.publishedAt.substring(0, 10) : "-",
    ]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "activity",
  allowedTypes: [".org"],
  description: "Recent commit activity across the organization",
  handler: async (params) => {
    const count = Math.min(Number(params["count"] ?? 8), 50);
    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const activity = await svc.getRecentActivity(count);
    if (activity.length === 0) {
      return {
        success: true,
        content: "_No activity data available. Set GITHUB_TOKEN to enable._",
      };
    }
    const headers = ["Date", "Repository", "Commits"];
    const rows = activity.map((a) => [a.date, a.repo, String(a.commits)]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "tools",
  allowedTypes: [".org"],
  description: "List of apps and packages available in the organization",
  handler: async (params) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const orgOwner = getOrgOwner();
    const fragmentOpt = parseOrgFragmentParam(params);

    type Match = {
      name: string;
      type: string;
      description: string;
      tags: string[];
      url: string;
      github_slug: string;
      overview: string;
      repoPath: string;
      visibility: string;
      local_license: string;
      local_last_commit: string;
      local_issues: string;
    };
    const matches: Match[] = [];
    for (const r of repos) {
      if (r.isTemplate) continue;
      if (r.suffix !== ".app" && r.suffix !== ".package") continue;
      const meta = new ConfigService(r.path).loadMetadata();
      const description = meta?.description?.trim();
      if (!description) continue;
      const slug = `${orgOwner}/${r.name}`;
      const isPublic = meta?.repo?.public === true;
      matches.push({
        name: r.name.replace(new RegExp(`\\${r.suffix}$`), ""),
        type: r.suffix.replace(".", ""),
        description,
        tags: meta?.tags ?? [],
        url: `https://github.com/${slug}`,
        github_slug: slug,
        overview: "",
        repoPath: r.path,
        visibility: isPublic ? "public" : "private",
        local_license: detectLicense(r.path) ?? "",
        local_last_commit: getLastCommitDate(r.path) ?? "",
        local_issues: getLocalIssuesCount(meta) !== null ? String(getLocalIssuesCount(meta)) : "",
      });
    }

    if (matches.length === 0) {
      if (params.output === "json")
        return { success: true, content: JSON.stringify({ items: [] }) };
      return { success: true, content: "", omit: true };
    }

    matches.sort((a, b) => a.name.localeCompare(b.name));

    // Resolve fragment overviews when requested
    if (fragmentOpt) {
      for (const m of matches) {
        m.overview = readRepoFragment(m.repoPath, fragmentOpt.file, fragmentOpt.anchor) ?? "";
      }
    }

    if (params.output === "json") {
      const items = matches.map((m) => ({
        name: m.name,
        type: m.type,
        description: fragmentOpt ? m.overview || m.description : m.description,
        tags: m.tags,
        url: m.url,
        github_slug: m.github_slug,
        visibility: m.visibility,
        local_license: m.local_license,
        local_last_commit: m.local_last_commit,
        local_issues: m.local_issues,
      }));
      return { success: true, content: JSON.stringify({ items }) };
    }

    const headers = ["Tool", "Type", "Description", "Tags"];
    const rows = matches.map((m) => [
      `**${m.name}**`,
      m.type,
      m.description,
      m.tags.length > 0 ? m.tags.map((t) => `\`${t}\``).join(" ") : "",
    ]);

    return { success: true, content: mdTable(headers, rows) };
  },
});
