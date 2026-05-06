import { defaultRegistry } from "../registry.js";
import { getOrgService } from "../../org-service.js";
import { buildTopicTree, renderTopicTree } from "../../inference/topic-tree.js";
import { mdTable } from "../utils.js";
// topic.children[recursive=true] — tree of sub-topics and leaf repos
defaultRegistry.register({
    group: "topic",
    subcommand: "children",
    allowedTypes: [".topic"],
    description: "Tree of child topics and repositories under this topic",
    handler: async (params) => {
        const recursive = params["recursive"] !== "false";
        const service = getOrgService();
        const allRepos = await service.getAllRepos();
        const roots = buildTopicTree(allRepos);
        if (roots.length === 0) {
            if (params.output === "json")
                return { success: true, content: JSON.stringify({ items: [] }) };
            return { success: true, content: "_No sub-topics found._" };
        }
        // JSON output mode — return structured data for layout directives
        if (params.output === "json") {
            const flattenNodes = (nodes, depth) => nodes.flatMap((n) => [
                { name: n.name, path: n.path.replace(process.cwd() + "/", ""), level: depth, url: "" },
                ...(recursive ? flattenNodes(n.children, depth + 1) : []),
            ]);
            const items = flattenNodes(roots, 0);
            return { success: true, content: JSON.stringify({ items }) };
        }
        const lines = [];
        if (recursive) {
            lines.push(...renderTopicTree(roots));
        }
        else {
            for (const root of roots) {
                lines.push(`- **${root.name}**`);
            }
        }
        return { success: true, content: lines.join("\n") };
    },
});
// topic.index — flat navigable TOC of all topics
defaultRegistry.register({
    group: "topic",
    subcommand: "index",
    allowedTypes: [".topic", ".org"],
    description: "Navigable index of all topic repositories",
    handler: async (_params) => {
        const service = getOrgService();
        const allRepos = await service.getAllRepos();
        const topics = allRepos
            .filter((r) => r.suffix === ".topic")
            .sort((a, b) => a.level - b.level || a.name.localeCompare(b.name));
        if (topics.length === 0) {
            if (_params.output === "json")
                return { success: true, content: JSON.stringify({ items: [] }) };
            return { success: true, content: "_No topics found._" };
        }
        // JSON output mode — return structured data for layout directives
        if (_params.output === "json") {
            const items = topics.map((r) => ({
                name: r.name.replace(/\.topic$/, ""),
                fullName: r.name,
                level: r.level,
                path: r.path.replace(process.cwd() + "/", ""),
                url: r.remoteUrl ?? "",
            }));
            return { success: true, content: JSON.stringify({ items }) };
        }
        const headers = ["Topic", "Level", "Path"];
        const rows = topics.map((r) => [
            r.name.replace(/\.topic$/, ""),
            "  ".repeat(r.level) + String(r.level),
            r.path.replace(process.cwd() + "/", ""),
        ]);
        return { success: true, content: mdTable(headers, rows) };
    },
});
//# sourceMappingURL=topic.js.map