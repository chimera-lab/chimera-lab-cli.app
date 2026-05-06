/**
 * Repo Type Registry — single source of truth for all repository type definitions.
 *
 * Provides capability manifests, directive requirements, and helpers used by
 * repository.ts (schema derivation) and the CLI meta command (type inference).
 */
// ---------------------------------------------------------------------------
// Registry
// ---------------------------------------------------------------------------
/** Mutable store for user-defined and replaced repo types. Checked before REPO_TYPE_REGISTRY. */
const _customTypes = new Map();
/**
 * Register (or replace) a custom repo type definition.
 * Intended for use by @chimera-lab/registry — prefixed with _ to signal internal API.
 */
export function _registerCustomRepoType(def) {
    _customTypes.set(def.suffix, def);
}
export const REPO_TYPE_REGISTRY = [
    {
        suffix: ".topic",
        description: "Knowledge organization",
        defaultTemplate: "topic.template",
        parentTemplates: ["topic.template", "repository.template"],
        capabilities: ["submodules", "aggregates-children"],
        requiredDirectives: ["org.submodules"],
        recommendedDirectives: ["org.list", "topic.index"],
        headerSections: ["Overview", "Requirements"],
        policy: {},
    },
    {
        suffix: ".project",
        description: "Dedicated projects",
        defaultTemplate: "project.template",
        parentTemplates: ["project.template", "repository.template"],
        capabilities: ["members"],
        requiredDirectives: ["project.tree"],
        recommendedDirectives: ["project.members", "project.status"],
        headerSections: ["Overview", "Structure"],
        policy: {},
    },
    {
        suffix: ".app",
        description: "Applications and tools",
        defaultTemplate: "app.template",
        parentTemplates: ["app.template", "repository.template"],
        capabilities: ["tech-stack"],
        requiredDirectives: [],
        recommendedDirectives: ["app.tech-stack"],
        headerSections: ["Overview", "Installation", "Usage"],
        policy: {},
    },
    {
        suffix: ".package",
        description: "Libraries and packages",
        defaultTemplate: "package.template",
        parentTemplates: ["package.template", "repository.template"],
        capabilities: ["dependencies"],
        requiredDirectives: [],
        recommendedDirectives: ["app.dependencies"],
        headerSections: ["Overview", "Installation", "Usage"],
        policy: {},
    },
    {
        suffix: ".scaffold",
        description: "Boilerplates and generators",
        defaultTemplate: "scaffold.template",
        parentTemplates: ["scaffold.template", "repository.template"],
        capabilities: [],
        requiredDirectives: [],
        recommendedDirectives: [],
        headerSections: ["Overview"],
        policy: {},
    },
    {
        suffix: ".template",
        description: "Repository templates",
        defaultTemplate: "repository.template",
        parentTemplates: ["repository.template"],
        capabilities: [],
        requiredDirectives: [],
        recommendedDirectives: [],
        headerSections: ["Overview"],
        policy: {
            isTemplateSource: true,
            disabledRules: ["unresolved-template", "layout-directives"],
            // Template repos are structural skeletons — all render phases skipped so
            // every directive remains as a visible placeholder, making the template
            // easy to read and understand before instantiation.
            skipRenderPhases: ["layout", "badges", "link", "var", "code", "i18n", "fragment", "cmr", "llm", "toc"],
        },
    },
    {
        suffix: ".overview",
        description: "Learning material and guides",
        defaultTemplate: "overview.template",
        parentTemplates: ["overview.template", "repository.template"],
        capabilities: [],
        requiredDirectives: [],
        recommendedDirectives: [],
        headerSections: ["Overview", "Guides"],
        policy: {},
    },
    {
        suffix: ".diy",
        description: "DIY and hardware projects",
        defaultTemplate: "diy.template",
        parentTemplates: ["diy.template", "repository.template"],
        capabilities: [],
        requiredDirectives: [],
        recommendedDirectives: [],
        headerSections: ["Overview", "Requirements", "Material"],
        policy: {},
    },
    {
        suffix: ".org",
        description: "Organization-level repository",
        defaultTemplate: "org.template",
        parentTemplates: ["org.template", "repository.template"],
        capabilities: ["aggregates-children", "org-level"],
        requiredDirectives: ["org.topic", "project.list", "org.tools", "org.stats", "org.types", "org.inheritance"],
        recommendedDirectives: ["org.list", "org.popular", "org.pinned", "org.recent", "org.contributors"],
        headerSections: ["Overview", "Tools", "Structure"],
        policy: {},
    },
];
// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
/**
 * Look up a type definition by suffix (with or without leading dot).
 * Custom types registered via _registerCustomRepoType() take precedence.
 *
 * @example getTypeDefinition(".topic") // => RepoTypeDefinition
 * @example getTypeDefinition("topic")  // => RepoTypeDefinition
 */
export function getTypeDefinition(suffix) {
    const normalised = suffix.startsWith(".") ? suffix : `.${suffix}`;
    return _customTypes.get(normalised) ?? REPO_TYPE_REGISTRY.find(t => t.suffix === normalised);
}
/**
 * Return all suffix values WITHOUT leading dot (e.g. ["topic", "project", ...]).
 * Includes custom types registered via _registerCustomRepoType().
 * Used by repository.ts to derive the Zod enum dynamically.
 */
export function getAllSuffixes() {
    const builtIn = REPO_TYPE_REGISTRY.map(t => t.suffix.slice(1));
    const custom = Array.from(_customTypes.keys()).map(s => s.slice(1));
    return [...new Set([...builtIn, ...custom])];
}
/**
 * Infer the repo type from a repo name or an explicit meta type string.
 *
 * @param repoName  - Repository name, e.g. "my-repo.topic"
 * @param metaType  - Optional explicit type from meta.json (e.g. "topic" or ".topic")
 * @returns The suffix WITHOUT leading dot (e.g. "topic"), or "" if unknown.
 */
export function inferRepoType(repoName, metaType) {
    const known = new Set(getAllSuffixes());
    if (metaType !== undefined && metaType !== null) {
        const normalised = metaType.startsWith(".") ? metaType.slice(1) : metaType;
        if (known.has(normalised))
            return normalised;
    }
    const parts = repoName.split(".");
    const lastSegment = parts.length > 1 ? parts[parts.length - 1] : undefined;
    return lastSegment && known.has(lastSegment) ? lastSegment : "";
}
//# sourceMappingURL=repo-type-registry.js.map