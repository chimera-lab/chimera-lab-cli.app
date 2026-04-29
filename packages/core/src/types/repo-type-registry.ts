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
}

// ---------------------------------------------------------------------------
// Registry
// ---------------------------------------------------------------------------

export const REPO_TYPE_REGISTRY: readonly RepoTypeDefinition[] = [
  {
    suffix: ".topic",
    description: "Knowledge organization",
    defaultTemplate: "topic.template",
    parentTemplates: ["topic.template", "repository.template"],
    capabilities: ["submodules", "aggregates-children"],
    requiredDirectives: ["org.submodules"],
    recommendedDirectives: ["org.list", "topic.index"],
    headerSections: ["Overview", "Requirements"],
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
  },
] as const;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/**
 * Look up a type definition by suffix (with or without leading dot).
 *
 * @example getTypeDefinition(".topic") // => RepoTypeDefinition
 * @example getTypeDefinition("topic")  // => RepoTypeDefinition
 */
export function getTypeDefinition(suffix: string): RepoTypeDefinition | undefined {
  const normalised = suffix.startsWith(".") ? suffix : `.${suffix}`;
  return REPO_TYPE_REGISTRY.find(t => t.suffix === normalised);
}

/**
 * Return all suffix values WITHOUT leading dot (e.g. ["topic", "project", ...]).
 * Used by repository.ts to derive the Zod enum dynamically.
 */
export function getAllSuffixes(): string[] {
  return REPO_TYPE_REGISTRY.map(t => t.suffix.slice(1));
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
