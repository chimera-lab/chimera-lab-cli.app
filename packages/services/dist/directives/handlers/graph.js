import { existsSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { defaultRegistry } from "../registry.js";
import { getPathResolver } from "../../path-resolver.js";
// graph.agents-relation — return diagram path info or markdown embed
defaultRegistry.register({
    group: "graph",
    subcommand: "agents-relation",
    allowedTypes: [".org", ".app", ".package", ".scaffold", ".project", ".topic"],
    description: "Agents relation diagram from docs/diagrams/",
    handler: async (params) => {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath)
            return { success: false, error: "Not in a git repository" };
        const diagramsDir = join(repoPath, "docs", "diagrams");
        const agentParam = params.agent ?? "";
        const basename = agentParam
            ? `agents-relation-${agentParam.toLowerCase().replace(/\s+/g, "-")}`
            : "agents-relation";
        const candidates = [
            { ext: "png", path: join(diagramsDir, `${basename}.png`) },
            { ext: "svg", path: join(diagramsDir, `${basename}.svg`) },
            { ext: "puml", path: join(diagramsDir, `${basename}.puml`) },
        ];
        let found;
        if (params.format && params.format !== "auto") {
            const target = candidates.find((c) => c.ext === params.format);
            if (target && existsSync(target.path)) {
                found = target;
            }
        }
        else {
            // Auto: prefer png → svg → puml
            for (const candidate of candidates) {
                if (existsSync(candidate.path)) {
                    found = candidate;
                    break;
                }
            }
        }
        if (!found) {
            return {
                success: false,
                error: "No diagram found. Run: cmr graph agents relation",
            };
        }
        const relativePath = relative(repoPath, found.path);
        const alt = params.alt ?? "Agents Relation";
        if (params.output === "json") {
            const items = [
                {
                    name: basename,
                    path: relativePath,
                    format: found.ext,
                    agent: agentParam,
                },
            ];
            return { success: true, content: JSON.stringify({ items }) };
        }
        if (found.ext === "png" || found.ext === "svg") {
            return { success: true, content: `![${alt}](${relativePath})` };
        }
        // puml: embed as fenced block
        const contents = readFileSync(found.path, "utf-8");
        return { success: true, content: "```plantuml\n" + contents + "\n```" };
    },
});
//# sourceMappingURL=graph.js.map