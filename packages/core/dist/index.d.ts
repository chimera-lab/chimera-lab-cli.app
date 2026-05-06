/**
 * @chimera-lab/core
 *
 * Core types, AST parsing, and utilities for chimera-lab-cli.
 * This package is shared across CLI, web, and VS Code extension.
 */
export * from "./types/index.js";
export { REPO_TYPE_REGISTRY, getTypeDefinition, getAllSuffixes, inferRepoType, _registerCustomRepoType, } from "./types/repo-type-registry.js";
export type { RepoTypeDefinition, RepoTypeCapability, RepoTypePolicy, RenderPhase } from "./types/repo-type-registry.js";
export { resolveRepoTypePolicy, _registerPolicyOverride } from "./types/policy-resolver.js";
export * from "./ast/index.js";
export * from "./template-directives.js";
export * from "./directives/index.js";
export * from "./utils/index.js";
export * from "./graph/index.js";
//# sourceMappingURL=index.d.ts.map