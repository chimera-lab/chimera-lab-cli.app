import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { GitClient } from "../../git-client.js";
import { PathResolver } from "../../path-resolver.js";
import { extractMarkdownFragment } from "../../fragment-resolver.js";
import { mdTable } from "../utils.js";
import { defaultRegistry } from "../registry.js";
const TEMPLATE_SUBMODULE_PATH = ".chimera-lab/.template";
function isTemplateSubmodulePath(submodulePath) {
    return (submodulePath === TEMPLATE_SUBMODULE_PATH ||
        submodulePath.endsWith(`/${TEMPLATE_SUBMODULE_PATH}`));
}
function parseIncludeTemplate(params) {
    const raw = params["include-template"] ??
        params["include-templates"] ??
        params.includeTemplate;
    if (!raw)
        return false;
    const normalized = raw.toLowerCase();
    return normalized === "1" || normalized === "true" || normalized === "yes";
}
/**
 * Parse the --fragment option value.
 * Format: "${file}#${anchor}"  e.g. "README.md#overview"
 * Returns null if not provided or malformed.
 */
function parseFragmentParam(params) {
    const raw = params["fragment"] ?? params.fragment;
    if (!raw)
        return null;
    const hashIdx = raw.indexOf("#");
    if (hashIdx <= 0)
        return null;
    return {
        file: raw.slice(0, hashIdx).trim(),
        anchor: raw.slice(hashIdx + 1).trim(),
    };
}
/**
 * Read and extract a markdown fragment from a submodule's file.
 * Returns the first paragraph of the section content, or null if not found.
 * HTML comments (e.g. directives) are stripped before returning.
 */
function readSubmoduleFragment(cwd, subPath, file, anchor) {
    const absolutePath = resolve(cwd, subPath, file);
    if (!existsSync(absolutePath))
        return null;
    try {
        const content = readFileSync(absolutePath, "utf-8");
        const section = extractMarkdownFragment(content, anchor, "content");
        if (!section)
            return null;
        // Strip HTML comments (e.g. CMR/LLM directives) from extracted content
        const stripped = section
            .replace(/<!--[\s\S]*?-->/g, "")
            // Strip unrendered template placeholders: `directive: <...>`
            .replace(/`directive:[^`]*`/g, "")
            .trim();
        if (!stripped)
            return null;
        // Return only the first paragraph
        const firstParagraph = stripped.split(/\n\n/)[0]?.trim() ?? null;
        return firstParagraph || null;
    }
    catch {
        return null;
    }
}
defaultRegistry.register({
    group: "submodule",
    subcommand: "list",
    allowedTypes: [".org", ".topic", ".project", ".app"],
    description: "List repository submodules",
    handler: async (params) => {
        const cwd = process.cwd();
        const git = new GitClient(cwd);
        const resolver = new PathResolver();
        const includeTemplate = parseIncludeTemplate(params);
        const fragmentOpt = parseFragmentParam(params);
        const allSubmodules = await git.listSubmodules();
        const submodules = includeTemplate
            ? allSubmodules
            : allSubmodules.filter((sub) => !isTemplateSubmodulePath(sub.path));
        if (submodules.length === 0) {
            if (params.output === "json") {
                return { success: true, content: JSON.stringify({ items: [] }) };
            }
            return { success: true, content: "_No submodules found._" };
        }
        const items = submodules.map((sub) => {
            const suffix = resolver.getSuffix(sub.name);
            const strippedName = suffix ? sub.name.replace(suffix, "") : sub.name;
            const displayName = strippedName.length > 0 ? strippedName : sub.name;
            const typeName = suffix ? suffix.replace(".", "") : "";
            const path = `${sub.path}/`;
            const description = fragmentOpt
                ? readSubmoduleFragment(cwd, sub.path, fragmentOpt.file, fragmentOpt.anchor)
                : null;
            return {
                name: displayName,
                fullName: sub.name,
                type: typeName,
                path,
                url: `./${path}`,
                ...(fragmentOpt !== null ? { description } : {}),
            };
        });
        if (params.output === "json") {
            return { success: true, content: JSON.stringify({ items }) };
        }
        const hasDescription = fragmentOpt !== null;
        const headers = hasDescription
            ? ["Name", "Type", "Path", "Description"]
            : ["Name", "Type", "Path"];
        const rows = items.map((item) => {
            const base = [item.name, item.type || "-", item.path];
            return hasDescription ? [...base, item.description ?? "-"] : base;
        });
        return { success: true, content: mdTable(headers, rows) };
    },
});
//# sourceMappingURL=submodule.js.map