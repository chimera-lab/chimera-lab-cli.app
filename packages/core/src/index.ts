/**
 * @chimera-lab/core
 *
 * Core types, AST parsing, and utilities for chimera-lab-cli.
 * This package is shared across CLI, web, and VS Code extension.
 */

// Types
export * from "./types/index.js";

// Repo type registry (explicit named exports to avoid wildcard collisions)
export {
  REPO_TYPE_REGISTRY,
  getTypeDefinition,
  getAllSuffixes,
  inferRepoType,
  _registerCustomRepoType,
} from "./types/repo-type-registry.js";
export type {
  RepoTypeDefinition,
  RepoTypeCapability,
  RepoTypePolicy,
  RenderPhase,
} from "./types/repo-type-registry.js";
export { resolveRepoTypePolicy, _registerPolicyOverride } from "./types/policy-resolver.js";

// AST
export * from "./ast/index.js";

// Template directives
export * from "./template-directives.js";

// Layout directive AST, parser, and binding evaluator
export * from "./directives/index.js";

// Utilities
export * from "./utils/index.js";

// Graph generators
export * from "./graph/index.js";

// Classification schemas, built-in schemes, cascade, and pivot resolver
export * from "./classification/index.js";
