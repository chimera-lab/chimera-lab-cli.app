import type { RepoTypePolicy, RenderPhase, RepoTypeCapability } from "@chimera-lab/core";
export type { RepoTypePolicy, RenderPhase };
/**
 * Partial definition for registering a new repo type.
 * Only `suffix` is required — all other fields have sensible defaults.
 */
export interface PartialRepoTypeDefinition {
    /** Suffix including leading dot, e.g. ".micro-app" — required */
    suffix: string;
    /** Human-readable description. Default: suffix without leading dot */
    description?: string;
    /** Functional capabilities. Default: [] */
    capabilities?: RepoTypeCapability[];
    /** Directives that MUST be present. Default: [] */
    requiredDirectives?: string[];
    /** Directives that are recommended but optional. Default: [] */
    recommendedDirectives?: string[];
    /** Expected typed header names. Default: [] */
    headerSections?: string[];
    /** Template inheritance chain. Default: ["repository.template"] */
    parentTemplates?: string[];
    /** Behavioural policy overrides. Default: {} */
    policy?: Partial<RepoTypePolicy>;
}
/**
 * Override for an existing repo type. All fields are optional except suffix (used as key).
 */
export interface RepoTypeOverride {
    /** The suffix to target — must exist in registry */
    suffix: string;
    description?: string;
    capabilities?: RepoTypeCapability[];
    requiredDirectives?: string[];
    recommendedDirectives?: string[];
    headerSections?: string[];
    parentTemplates?: string[];
    /** Merged (additive for arrays, override-wins for scalars) */
    policy?: Partial<RepoTypePolicy>;
}
/**
 * Opaque alias for a CLI command object (commander `Command` instance).
 * Users should cast to `Command` from `commander` when registering.
 */
export type CliCommand = unknown;
//# sourceMappingURL=types.d.ts.map