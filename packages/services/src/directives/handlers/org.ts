import { SUFFIX_DESCRIPTIONS } from "@chimera-lab/core";
import { getOrgService } from "../../org-service.js";
import { GitClient } from "../../git-client.js";
import { PathResolver } from "../../path-resolver.js";
import { SettingsService } from "../../settings-service.js";
import { mdTable, mdStats } from "../utils.js";
import { defaultRegistry } from "../registry.js";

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
      return { success: true, content: "_No repositories found._" };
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
  description: "List all topic repositories in a table",
  handler: async (_params) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const topicRepos = repos.filter((r) => r.suffix === ".topic");

    if (topicRepos.length === 0) {
      return { success: true, content: "_No topic repositories found._" };
    }

    const headers = ["Name", "Level", "Path"];
    const rows = topicRepos.map((repo) => [
      repo.name.replace(".topic", ""),
      String(repo.level),
      repo.path.replace(process.cwd() + "/", ""),
    ]);

    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "stats",
  allowedTypes: [".org"],
  description: "Show organization-wide repository statistics",
  handler: async (_params) => {
    const service = getOrgService();
    const stats = await service.getStats();

    const entries: Record<string, string | number> = {
      "Total repositories": stats.totalRepos,
      "Templates": stats.templateCount,
    };
    for (const [suffix, count] of Object.entries(stats.bySuffix)) {
      entries[suffix] = count;
    }
    for (const [level, count] of Object.entries(stats.byLevel)) {
      entries[`Level ${level}`] = count;
    }

    return { success: true, content: mdStats(entries) };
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

    return { success: true, content: mdTable(headers, rows) };
  },
});

defaultRegistry.register({
  group: "org",
  subcommand: "inheritance",
  allowedTypes: [".org"],
  description: "Show template inheritance tree",
  handler: async (_params) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    if (templates.length === 0) {
      return { success: true, content: "_No templates found._" };
    }

    // Build parent→children map from meta.json
    const parentMap = new Map<string, string | null>();
    for (const tmpl of templates) {
      const meta = new SettingsService(tmpl.path).loadMetadata();
      const parent = meta?.repo?.template ?? (meta as Record<string, unknown>)?.template as string | undefined;
      parentMap.set(tmpl.name, parent ?? null);
    }

    // Find root templates (no parent or parent not in list)
    const templateNames = new Set(parentMap.keys());
    const roots = [...templateNames].filter((name) => {
      const parent = parentMap.get(name);
      return !parent || !templateNames.has(parent);
    });

    // Build tree lines
    const lines: string[] = ["```text"];

    const renderChildren = (parentName: string, prefix: string, _isLast: boolean) => {
      const children = [...templateNames]
        .filter((name) => parentMap.get(name) === parentName)
        .sort();

      for (let i = 0; i < children.length; i++) {
        const child = children[i]!;
        const last = i === children.length - 1;
        const connector = last ? "└── " : "├── ";
        const childLabel = child.replace(".template", "");
        lines.push(`${prefix}${connector}${childLabel}.template`);
        const nextPrefix = prefix + (last ? "    " : "│   ");
        renderChildren(child, nextPrefix, last);
      }
    };

    for (const root of roots.sort()) {
      const rootLabel = root.replace(".template", "");
      lines.push(`${rootLabel}.template (base)`);
      renderChildren(root, "", true);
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
      const displayName = suffix
        ? sub.name.replace(suffix, "")
        : sub.name;
      const typeName = suffix ? suffix.replace(".", "") : "-";
      return [displayName, typeName, `${sub.path}/`];
    });

    return { success: true, content: mdTable(headers, rows) };
  },
});

// Phase 2 placeholders
const notImplemented = (cmd: string) => async (_params: Record<string, string>) => ({
  success: true as const,
  content: `<!-- cmr:${cmd} — not yet implemented -->`,
});

defaultRegistry.register({
  group: "org",
  subcommand: "popular",
  description: "Show popular repositories (Phase 2)",
  handler: notImplemented("org.popular"),
});

defaultRegistry.register({
  group: "org",
  subcommand: "pinned",
  description: "Show pinned repositories (Phase 2)",
  handler: notImplemented("org.pinned"),
});

defaultRegistry.register({
  group: "org",
  subcommand: "recent",
  description: "Show recently updated repositories (Phase 2)",
  handler: notImplemented("org.recent"),
});

defaultRegistry.register({
  group: "org",
  subcommand: "contributors",
  description: "Show top contributors (Phase 2)",
  handler: notImplemented("org.contributors"),
});

defaultRegistry.register({
  group: "org",
  subcommand: "releases",
  description: "Show recent releases (Phase 2)",
  handler: notImplemented("org.releases"),
});

defaultRegistry.register({
  group: "org",
  subcommand: "activity",
  description: "Show recent activity (Phase 2)",
  handler: notImplemented("org.activity"),
});
