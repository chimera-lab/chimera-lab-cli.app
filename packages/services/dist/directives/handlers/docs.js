import { ALL_TYPED_HEADERS } from "@chimera-lab/core";
import { defaultRegistry } from "../registry.js";
import { mdTable } from "../utils.js";
import { getPathResolver } from "../../path-resolver.js";
import { SettingsService } from "../../settings-service.js";
// docs.headers.list-typed — expose typed-header registry as a CMR data source
defaultRegistry.register({
    group: "docs",
    subcommand: "headers.list-typed",
    description: "List typed (canonical) markdown headers with emoji, category, description and examples",
    handler: async (params) => {
        const headers = Object.values(ALL_TYPED_HEADERS).sort((a, b) => a.name.localeCompare(b.name));
        if (params.output === "json") {
            const items = headers.map((h) => ({
                name: h.name,
                emoji: `\`${h.emoji}\``,
                category: h.category ?? "",
                description: h.description ?? "",
                examples: (h.examples ?? []).join(", "),
                variable: h.variable ? "yes" : "",
            }));
            return { success: true, content: JSON.stringify({ items }) };
        }
        const rows = headers.map((h) => [
            `\`${h.emoji}\``,
            h.name + (h.variable ? " (variable)" : ""),
            h.category ?? "",
            h.description ?? "",
            (h.examples ?? []).join(", "),
        ]);
        return {
            success: true,
            content: mdTable(["Emoji", "Name", "Category", "Description", "Examples"], rows),
        };
    },
});
// docs.directives.list — expose all registered CMR handlers as a markdown table
defaultRegistry.register({
    group: "docs",
    subcommand: "directives.list",
    description: "List all registered CMR directive handlers with group, command, description, and allowed types",
    handler: async (params) => {
        const handlers = defaultRegistry.list().sort((a, b) => {
            const ka = `${a.group}.${a.subcommand}`;
            const kb = `${b.group}.${b.subcommand}`;
            return ka.localeCompare(kb);
        });
        if (handlers.length === 0) {
            if (params.output === "json")
                return { success: true, content: JSON.stringify({ items: [] }) };
            return { success: true, content: "_No handlers registered._" };
        }
        if (params.output === "json") {
            const items = handlers.map((h) => ({
                cmd: `${h.group}.${h.subcommand}`,
                description: h.description ?? "",
                allowedTypes: (h.allowedTypes ?? []).join(", "),
            }));
            return { success: true, content: JSON.stringify({ items }) };
        }
        const rows = handlers.map((h) => [
            `\`${h.group}.${h.subcommand}\``,
            h.description ?? "",
            (h.allowedTypes ?? []).map((t) => `\`${t}\``).join(", ") || "_any_",
        ]);
        return {
            success: true,
            content: mdTable(["Command", "Description", "Allowed Types"], rows),
        };
    },
});
// docs.mappings.list — expose LLM headerPrompts from .chimera-lab/config.json
defaultRegistry.register({
    group: "docs",
    subcommand: "mappings.list",
    description: "List all LLM header prompt mappings from .chimera-lab/config.json",
    handler: async (params) => {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath)
            return { success: false, error: "Not in a git repository" };
        const settings = new SettingsService(repoPath).loadSettings();
        const prompts = settings?.llm?.headerPrompts ?? {};
        const entries = Object.entries(prompts).sort(([a], [b]) => a.localeCompare(b));
        if (entries.length === 0) {
            if (params.output === "json")
                return { success: true, content: JSON.stringify({ items: [] }) };
            return { success: true, content: "_No LLM header prompts configured._" };
        }
        if (params.output === "json") {
            const items = entries.map(([key, prompt]) => ({ key, prompt }));
            return { success: true, content: JSON.stringify({ items }) };
        }
        const rows = entries.map(([key, prompt]) => [`\`${key}\``, String(prompt)]);
        return {
            success: true,
            content: mdTable(["Key", "Prompt"], rows),
        };
    },
});
//# sourceMappingURL=docs.js.map