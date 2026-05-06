/**
 * Repo Type Registry — single source of truth for all repository type definitions.
 *
 * Provides capability manifests, directive requirements, and helpers used by
 * repository.ts (schema derivation) and the CLI meta command (type inference).
 */
export type RepoTypeCapability = "submodules" | "aggregates-children" | "members" | "tech-stack" | "dependencies" | "org-level";
/**
 * Render phases in the `cmr docs render` pipeline (in execution order).
 * Phase labels correspond to the directive/transformer pass each name identifies.
 */
export type RenderPhase = "layout" | "badges" | "link" | "var" | "code" | "i18n" | "fragment" | "cmr" | "llm" | "toc";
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
/**
 * Register (or replace) a custom repo type definition.
 * Intended for use by @chimera-lab/registry — prefixed with _ to signal internal API.
 */
export declare function _registerCustomRepoType(def: RepoTypeDefinition): void;
export declare const REPO_TYPE_REGISTRY: readonly RepoTypeDefinition[];
/**
 * Look up a type definition by suffix (with or without leading dot).
 * Custom types registered via _registerCustomRepoType() take precedence.
 *
 * @example getTypeDefinition(".topic") // => RepoTypeDefinition
 * @example getTypeDefinition("topic")  // => RepoTypeDefinition
 */
export declare function getTypeDefinition(suffix: string): RepoTypeDefinition | undefined;
/**
 * Return all suffix values WITHOUT leading dot (e.g. ["topic", "project", ...]).
 * Includes custom types registered via _registerCustomRepoType().
 * Used by repository.ts to derive the Zod enum dynamically.
 */
export declare function getAllSuffixes(): string[];
/**
 * Infer the repo type from a repo name or an explicit meta type string.
 *
 * @param repoName  - Repository name, e.g. "my-repo.topic"
 * @param metaType  - Optional explicit type from meta.json (e.g. "topic" or ".topic")
 * @returns The suffix WITHOUT leading dot (e.g. "topic"), or "" if unknown.
 */
export declare function inferRepoType(repoName: string, metaType?: string): string;
//# sourceMappingURL=repo-type-registry.d.ts.map