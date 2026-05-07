import { GitClient } from "../../git-client.js";
import { PathResolver } from "../../path-resolver.js";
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
            return {
                name: displayName,
                fullName: sub.name,
                type: typeName,
                path,
                url: `./${path}`,
            };
        });
        if (params.output === "json") {
            return { success: true, content: JSON.stringify({ items }) };
        }
        const headers = ["Name", "Type", "Path"];
        const rows = items.map((item) => [item.name, item.type || "-", item.path]);
        return { success: true, content: mdTable(headers, rows) };
    },
});
//# sourceMappingURL=submodule.js.map