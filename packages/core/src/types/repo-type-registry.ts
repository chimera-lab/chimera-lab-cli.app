/**
 * Repo Type Registry — single source of truth for all repository type definitions.
 *
 * Provides capability manifests, directive requirements, and helpers used by
 * repository.ts (schema derivation) and the CLI meta command (type inference).
 */

// ---------------------------------------------------------------------------
// Capability labels
// ---------------------------------------------------------------------------

export type RepoTypeCapability =
  | "submodules"
  | "aggregates-children"
  | "members"
  | "tech-stack"
  | "dependencies"
  | "org-level";

// ---------------------------------------------------------------------------
// Render phases
// ---------------------------------------------------------------------------

/**
 * Render phases in the `cmr docs render` pipeline (in execution order).
 * Phase labels correspond to the directive/transformer pass each name identifies.
 */
export type RenderPhase =
  | "layout" // phase 0:   <list>/<table> expansion
  | "badges" // phase 0b:  badge injection
  | "link" // phase 0.9: <link> directive resolution
  | "var" // phase 1:   variable substitution
  | "code" // phase 1.5: code-block transforms
  | "i18n" // phase 2:   internationalisation
  | "fragment" // phase 3:   fragment inclusion
  | "cmr" // phase 4:   flat <cmr> directives
  | "llm" // phase 5:   LLM content generation
  | "toc"; // phase 6:   table-of-contents injection

// ---------------------------------------------------------------------------
// Policy interface
// ---------------------------------------------------------------------------

export interface RepoTypePolicy {
  /**
   * Rule names to disable for repos of this type.
   * These are merged (additive) on top of any user overrides.
   */
  disabledRules?: string[];
  /**
   * Render phases to skip for repos of this type.
   * Merged (additive, deduped) with user overrides.
   */
  skipRenderPhases?: RenderPhase[];
  /**
   * When true, unresolved template placeholders (var, llm, etc.) are expected
   * and should not be flagged as issues. Automatically disables "unresolved-template" rule.
   */
  isTemplateSource?: boolean;
}

// ---------------------------------------------------------------------------
// Definition interface
// ---------------------------------------------------------------------------

export interface RepoTypeDefinition {
  /** Suffix including leading dot, e.g. ".topic" */
  suffix: string;
  /** Human-readable description */
  description: string;
  /** Default template name used by this type */
  defaultTemplate: string;
  /** Template inheritance chain (nearest first, ends with "repository.template") */
  parentTemplates: string[];
  /** Functional capabilities of repos of this type */
  capabilities: RepoTypeCapability[];
  /** Directives that MUST be present */
  requiredDirectives: string[];
  /** Directives that are recommended but optional */
  recommendedDirectives: string[];
  /** Typed header names expected in documents of this type */
  headerSections: string[];
  /** Policy overrides for this repo type (rules, render phases, template behaviour) */
  policy: RepoTypePolicy;
}

// ---------------------------------------------------------------------------
// Registry
// ---------------------------------------------------------------------------

/** Mutable store for user-defined and replaced repo types. Checked before REPO_TYPE_REGISTRY. */
const _customTypes = new Map<string, RepoTypeDefinition>();

/**
 * Register (or replace) a custom repo type definition.
 * Intended for use by @chimera-lab/registry — prefixed with _ to signal internal API.
 */
export function _registerCustomRepoType(def: RepoTypeDefinition): void {
  _customTypes.set(def.suffix, def);
}

export const REPO_TYPE_REGISTRY: readonly RepoTypeDefinition[] = [
  {
    suffix: ".topic",
    description: "Knowledge organization",
    defaultTemplate: "topic.template",
    parentTemplates: ["topic.template", "repository.template"],
    capabilities: ["submodules", "aggregates-children"],
    requiredDirectives: ["submodule.list"],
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
      skipRenderPhases: [
        "layout",
        "badges",
        "link",
        "var",
        "code",
        "i18n",
        "fragment",
        "cmr",
        "llm",
        "toc",
      ],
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
    requiredDirectives: [
      "org.topic",
      "project.list",
      "org.tools",
      "org.stats",
      "org.types",
      "org.inheritance",
    ],
    recommendedDirectives: [
      "org.list",
      "org.popular",
      "org.pinned",
      "org.recent",
      "org.contributors",
    ],
    headerSections: ["Overview", "Tools", "Structure"],
    policy: {},
  },
] as const;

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
export function getTypeDefinition(suffix: string): RepoTypeDefinition | undefined {
  const normalised = suffix.startsWith(".") ? suffix : `.${suffix}`;
  return _customTypes.get(normalised) ?? REPO_TYPE_REGISTRY.find((t) => t.suffix === normalised);
}

/**
 * Return all suffix values WITHOUT leading dot (e.g. ["topic", "project", ...]).
 * Includes custom types registered via _registerCustomRepoType().
 * Used by repository.ts to derive the Zod enum dynamically.
 */
export function getAllSuffixes(): string[] {
  const builtIn = REPO_TYPE_REGISTRY.map((t) => t.suffix.slice(1));
  const custom = Array.from(_customTypes.keys()).map((s) => s.slice(1));
  return [...new Set([...builtIn, ...custom])];
}

/**
 * Infer the repo type from a repo name or an explicit meta type string.
 *
 * @param repoName  - Repository name, e.g. "my-repo.topic"
 * @param metaType  - Optional explicit type from meta.json (e.g. "topic" or ".topic")
 * @returns The suffix WITHOUT leading dot (e.g. "topic"), or "" if unknown.
 */
export function inferRepoType(repoName: string, metaType?: string): string {
  const known = new Set(getAllSuffixes());

  if (metaType !== undefined && metaType !== null) {
    const normalised = metaType.startsWith(".") ? metaType.slice(1) : metaType;
    if (known.has(normalised)) return normalised;
  }

  const parts = repoName.split(".");
  const lastSegment = parts.length > 1 ? parts[parts.length - 1] : undefined;
  return lastSegment && known.has(lastSegment) ? lastSegment : "";
}
