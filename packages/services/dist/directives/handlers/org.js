import { SUFFIX_DESCRIPTIONS } from "@chimera-lab/core";
import { getOrgService } from "../../org-service.js";
import { GitClient } from "../../git-client.js";
import { PathResolver } from "../../path-resolver.js";
import { SettingsService } from "../../settings-service.js";
import { mdTable } from "../utils.js";
import { defaultRegistry } from "../registry.js";
import { OrgGitHubService, getOrgOwner } from "../../github/org-github-service.js";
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
    description: "List topic repositories as a hierarchical bullet list. Params: depth (max nesting level), path (root dir, default \".\").",
    handler: async (params) => {
        const service = getOrgService();
        const depth = params.depth !== undefined ? parseInt(String(params.depth), 10) : undefined;
        const rootPath = params.path ? String(params.path) : undefined;
        // JSON output mode — return structured data for layout directives
        if (params.output === "json") {
            const allRepos = rootPath
                ? await service.getReposFromPath(rootPath)
                : await service.getAllRepos();
            const topicRepos = allRepos.filter((r) => r.suffix === ".topic");
            const items = topicRepos
                .filter((r) => depth === undefined || r.level <= depth)
                .map((r) => ({
                name: r.name.replace(/\.topic$/, ""),
                fullName: r.name,
                path: r.path.replace(process.cwd() + "/", ""),
                level: r.level,
                url: r.remoteUrl ?? "",
            }));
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
    description: "Show organization-wide repository statistics",
    handler: async (_params) => {
        const service = getOrgService();
        const stats = await service.getStats();
        const totalsTable = mdTable(["Metric", "Count"], [
            ["Repositories", String(stats.totalRepos)],
            ["Templates", String(stats.templateCount)],
        ]);
        const typeRows = Object.entries(stats.bySuffix)
            .sort(([a, ca], [b, cb]) => cb - ca || a.localeCompare(b))
            .map(([suffix, count]) => [`\`${suffix}\``, String(count)]);
        const typeTable = mdTable(["Suffix", "Count"], typeRows);
        const levelRows = Object.entries(stats.byLevel)
            .sort(([a], [b]) => Number(a) - Number(b))
            .map(([level, count]) => [String(level), String(count)]);
        const levelTable = mdTable(["Level", "Count"], levelRows);
        const content = [
            `**Totals**\n\n${totalsTable}`,
            `**By type**\n\n${typeTable}`,
            `**By level**\n\n${levelTable}`,
        ].join("\n\n");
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
        const content = `<details><summary>Repository type reference</summary>\n\n${table}\n\n</details>`;
        return { success: true, content };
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
        const parentMap = new Map();
        for (const tmpl of templates) {
            const meta = new SettingsService(tmpl.path).loadMetadata();
            const parent = meta?.repo?.template ??
                meta?.template;
            parentMap.set(tmpl.name, parent ?? null);
        }
        const templateNames = new Set(parentMap.keys());
        const sortedNames = [...templateNames].sort();
        // Mermaid IDs must be alphanumeric/underscore
        const sanitize = (n) => n.replace(/[.\-]/g, "_");
        const lines = ["```mermaid", "graph TD"];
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
            const displayName = suffix
                ? sub.name.replace(suffix, "")
                : sub.name;
            const typeName = suffix ? suffix.replace(".", "") : "-";
            return [displayName, typeName, `${sub.path}/`];
        });
        return { success: true, content: mdTable(headers, rows) };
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
        repos = repos.filter(r => !r.isArchived && !r.isFork);
        if (suffix)
            repos = repos.filter(r => r.name.endsWith(suffix));
        repos = repos.sort((a, b) => b.stars - a.stars).slice(0, count);
        if (repos.length === 0)
            return { success: true, content: "", omit: true };
        const headers = ["Repository", "Stars", "Language", "Description"];
        const rows = repos.map(r => [
            `[${r.name}](${r.htmlUrl})`,
            `⭐ ${r.stars}`,
            r.language ?? "-",
            r.description ?? "",
        ]);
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
        const headers = ["Repository", "Stars", "Language", "Description"];
        const rows = pinned.map(r => [
            `[${r.name}](${r.htmlUrl})`,
            `⭐ ${r.stars}`,
            r.language ?? "-",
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
        repos = repos.filter(r => !r.isArchived && !r.isFork && r.pushedAt != null);
        repos = repos.sort((a, b) => (b.pushedAt ?? "").localeCompare(a.pushedAt ?? "")).slice(0, count);
        if (repos.length === 0)
            return { success: true, content: "", omit: true };
        const headers = ["Repository", "Language", "Last Push", "Description"];
        const rows = repos.map(r => [
            `[${r.name}](${r.htmlUrl})`,
            r.language ?? "-",
            r.pushedAt ? r.pushedAt.substring(0, 10) : "-",
            r.description ?? "",
        ]);
        return { success: true, content: mdTable(headers, rows) };
    },
});
defaultRegistry.register({
    group: "org",
    subcommand: "contributors",
    description: "Top contributors across all repositories",
    handler: async (_params) => {
        return { success: true, content: "_Contributors aggregation requires per-repo API calls. Use `org.popular` for now._" };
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
        if (releases.length === 0)
            return { success: true, content: "_No recent releases found._" };
        const headers = ["Repository", "Release", "Published"];
        const rows = releases.map(r => [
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
    description: "Recent commit activity across the organization",
    handler: async (_params) => {
        return { success: true, content: "_Activity heatmap not yet implemented. Use `org.recent` for latest pushes._" };
    },
});
defaultRegistry.register({
    group: "org",
    subcommand: "tools",
    allowedTypes: [".org"],
    description: "List of apps and packages available in the organization",
    handler: async (_params) => {
        const service = getOrgService();
        const repos = await service.getAllRepos();
        const matches = [];
        for (const r of repos) {
            if (r.isTemplate)
                continue;
            if (r.suffix !== ".app" && r.suffix !== ".package")
                continue;
            const meta = new SettingsService(r.path).loadMetadata();
            const description = meta?.description?.trim();
            if (!description)
                continue;
            matches.push({
                name: r.name.replace(new RegExp(`\\${r.suffix}$`), ""),
                type: r.suffix.replace(".", ""),
                description,
                tags: meta?.tags ?? [],
            });
        }
        if (matches.length === 0) {
            return { success: true, content: "", omit: true };
        }
        matches.sort((a, b) => a.name.localeCompare(b.name));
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
//# sourceMappingURL=org.js.map