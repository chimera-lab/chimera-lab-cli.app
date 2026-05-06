import type { RepoTypePolicy } from "./repo-type-registry.js";
/**
 * Register (or merge) a policy override for an existing repo type.
 * Intended for use by @chimera-lab/registry — prefixed with _ to signal internal API.
 *
 * Merge rules: disabledRules and skipRenderPhases are additive (union, deduped).
 * isTemplateSource: last write wins.
 */
export declare function _registerPolicyOverride(suffix: string, override: Partial<RepoTypePolicy>): void;
/**
 * Resolves the effective RepoTypePolicy for a repo type suffix.
 *
 * Merge order (each layer is additive on top of the previous):
 *   1. Built-in registry policy (from REPO_TYPE_REGISTRY or custom types)
 *   2. User-registered overrides (from _registerPolicyOverride)
 *   3. Optional caller-supplied override (for one-off call-site overrides)
 *
 * Returns an empty policy if the suffix is unknown.
 */
export declare function resolveRepoTypePolicy(suffix: string, callerOverride?: Partial<RepoTypePolicy>): RepoTypePolicy;
//# sourceMappingURL=policy-resolver.d.ts.map