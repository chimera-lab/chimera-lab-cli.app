import { getTypeDefinition } from "./repo-type-registry.js";
// ---------------------------------------------------------------------------
// Internal merge helper
// ---------------------------------------------------------------------------
function mergePolicies(base, override) {
    const disabledRules = [
        ...(base.disabledRules ?? []),
        ...(override.disabledRules ?? []),
    ];
    const skipRenderPhases = [
        ...(base.skipRenderPhases ?? []),
        ...(override.skipRenderPhases ?? []),
    ];
    const result = {};
    if (disabledRules.length > 0) {
        result.disabledRules = [...new Set(disabledRules)];
    }
    if (skipRenderPhases.length > 0) {
        result.skipRenderPhases = [...new Set(skipRenderPhases)];
    }
    const isTemplateSource = override.isTemplateSource ?? base.isTemplateSource;
    if (isTemplateSource !== undefined) {
        result.isTemplateSource = isTemplateSource;
    }
    return result;
}
// ---------------------------------------------------------------------------
// User override store — populated by AppRegistry via _registerPolicyOverride
// ---------------------------------------------------------------------------
const _userPolicyOverrides = new Map();
/**
 * Register (or merge) a policy override for an existing repo type.
 * Intended for use by @chimera-lab/registry — prefixed with _ to signal internal API.
 *
 * Merge rules: disabledRules and skipRenderPhases are additive (union, deduped).
 * isTemplateSource: last write wins.
 */
export function _registerPolicyOverride(suffix, override) {
    const existing = _userPolicyOverrides.get(suffix) ?? {};
    _userPolicyOverrides.set(suffix, mergePolicies(existing, override));
}
// ---------------------------------------------------------------------------
// Resolver
// ---------------------------------------------------------------------------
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
export function resolveRepoTypePolicy(suffix, callerOverride) {
    const entry = getTypeDefinition(suffix);
    const base = entry?.policy ?? {};
    const userOverride = _userPolicyOverrides.get(suffix) ?? {};
    return mergePolicies(mergePolicies(base, userOverride), callerOverride ?? {});
}
//# sourceMappingURL=policy-resolver.js.map