import { getOrgService } from "../../org-service.js";
import { SettingsService } from "../../settings-service.js";
import { detectLicense, getLastCommitDate, getLocalIssuesCount } from "../../local-repo-data.js";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { extractMarkdownFragment } from "../../fragment-resolver.js";
import { mdTable, mdStats } from "../utils.js";
import { defaultRegistry } from "../registry.js";
import { getOrgOwner } from "../../github/org-github-service.js";

function parseFragmentParam(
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

function readRepoFragment(
  repoPath: string,
  file: string,
  anchor: string
): string | null {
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
  group: "project",
  subcommand: "list",
  allowedTypes: [".org", ".project"],
  description: "List all project repositories in a table",
  handler: async (params) => {
    const service = getOrgService();
    const repos = await service.getReposByFilter({ suffix: ".project" });
    const fragmentOpt = parseFragmentParam(params);

    if (repos.length === 0) {
      if (params.output === "json") return { success: true, content: JSON.stringify({ items: [] }) };
      return { success: true, content: "_No projects found._" };
    }

    const sorted = [...repos].sort((a, b) => a.name.localeCompare(b.name));

    if (params.output === "json") {
      const orgOwner = getOrgOwner();
      const items = sorted.map((repo) => {
        const meta = new SettingsService(repo.path).loadMetadata();
        const isPublic = meta?.repo?.public === true;
        const fragment = fragmentOpt
          ? (readRepoFragment(repo.path, fragmentOpt.file, fragmentOpt.anchor) ?? "")
          : "";
        const description = fragment || (meta?.description?.trim() ?? "");
        return {
          name: repo.name.replace(/\.project$/, ""),
          fullName: repo.name,
          description,
          tags: meta?.tags ?? [],
          path: repo.path.replace(process.cwd() + "/", ""),
          url: `https://github.com/${orgOwner}/${repo.name}`,
          github_slug: `${orgOwner}/${repo.name}`,
          visibility: isPublic ? "public" : "private",
          local_license: detectLicense(repo.path) ?? "",
          local_last_commit: getLastCommitDate(repo.path) ?? "",
          local_issues: getLocalIssuesCount(meta) !== null ? String(getLocalIssuesCount(meta)) : "",
        };
      });
      return { success: true, content: JSON.stringify({ items }) };
    }

    const headers = ["Project", "Description", "Tags"];
    const rows = sorted.map((repo) => {
      const meta = new SettingsService(repo.path).loadMetadata();
      const name = repo.name.replace(/\.project$/, "");
      const description = meta?.description?.trim();
      const descCell = description && description.length > 0
        ? description
        : "_(no description)_";
      const tags = meta?.tags ?? [];
      const tagsCell = tags.length > 0
        ? tags.map((t) => `\`${t}\``).join(" ")
        : "";
      return [`**${name}**`, descCell, tagsCell];
    });

    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "project",
  subcommand: "tree",
  allowedTypes: [".org", ".project"],
  description: "Show project structure as a tree",
  handler: async (_params) => {
    const service = getOrgService();
    const allRepos = await service.getAllRepos();
    const projectRepos = allRepos.filter((r) => r.suffix === ".project");

    if (projectRepos.length === 0) {
      return { success: true, content: "_No projects found._" };
    }

    const lines: string[] = [];
    for (const project of projectRepos) {
      const name = project.name.replace(/\.project$/, "");
      const members = allRepos.filter(
        (r) => r.path !== project.path && r.path.startsWith(project.path + "/")
      );
      lines.push(`- **${name}** (${members.length} repos)`);
      for (const member of members) {
        const suffix = member.suffix ? ` (${member.suffix})` : "";
        lines.push(`  - ${member.name}${suffix}`);
      }
    }

    return { success: true, content: lines.join("\n") };
  },
});

// project.members[group-by=type] — repos in this project grouped by suffix
defaultRegistry.register({
  group: "project",
  subcommand: "members",
  allowedTypes: [".project"],
  description: "Member repositories in this project, optionally grouped by type",
  handler: async (params) => {
    const groupBy = params["group-by"] === "type";
    const service = getOrgService();
    const allRepos = await service.getAllRepos();

    const cwd = process.cwd();
    const projectRepos = allRepos.filter(
      (r) => r.path !== cwd && r.path.startsWith(cwd + "/")
    );

    if (projectRepos.length === 0) {
      if (params["group-by"] === undefined && params.output === "json") return { success: true, content: JSON.stringify({ items: [] }) };
      return { success: true, content: "_No member repositories found._" };
    }

    if (params.output === "json") {
      const items = projectRepos.map((r) => ({
        name: r.name,
        suffix: r.suffix ?? "",
        path: r.path.replace(cwd + "/", ""),
        url: r.remoteUrl ?? "",
      }));
      return { success: true, content: JSON.stringify({ items }) };
    }

    if (groupBy) {
      const grouped = new Map<string, typeof projectRepos>();
      for (const repo of projectRepos) {
        const key = repo.suffix ?? "other";
        if (!grouped.has(key)) grouped.set(key, []);
        grouped.get(key)!.push(repo);
      }
      const lines: string[] = [];
      for (const [suffix, repos] of grouped) {
        lines.push(`\n**${suffix}**\n`);
        for (const r of repos) {
          const meta = new SettingsService(r.path).loadMetadata();
          lines.push(`- ${r.name}${meta?.description ? ` — ${meta.description}` : ""}`);
        }
      }
      return { success: true, content: lines.join("\n") };
    }

    const headers = ["Name", "Type", "Path"];
    const rows = projectRepos.map((r) => [
      r.name,
      r.suffix ?? "-",
      r.path.replace(cwd + "/", ""),
    ]);
    return { success: true, content: mdTable(headers, rows) };
  },
});

// project.status — health summary for the project
defaultRegistry.register({
  group: "project",
  subcommand: "status",
  allowedTypes: [".project"],
  description: "Health summary for this project (member count, types)",
  handler: async (_params) => {
    const service = getOrgService();
    const allRepos = await service.getAllRepos();

    const cwd = process.cwd();
    const members = allRepos.filter(
      (r) => r.path !== cwd && r.path.startsWith(cwd + "/")
    );

    if (members.length === 0) {
      return { success: true, content: "_No member repositories found._" };
    }

    const bySuffix: Record<string, number> = {};
    for (const r of members) {
      const key = r.suffix ?? "unknown";
      bySuffix[key] = (bySuffix[key] ?? 0) + 1;
    }

    const entries: Record<string, string | number> = {
      "Total members": members.length,
    };
    for (const [suffix, count] of Object.entries(bySuffix)) {
      entries[suffix] = count;
    }

    return { success: true, content: mdStats(entries) };
  },
});
