/**
 * @chimera-lab/rules
 *
 * Validation rules for chimera-lab markdown documents.
 */
// Base types
export * from "./base.js";
// Ignore directives
export * from "./directives.js";
// Individual rules
export * from "./rules/index.js";
// Processor
export * from "./processor.js";
// Factory
export * from "./factory.js";
// Plugin registry — allows external code to register custom rules
export { register } from "./registry.js";
//# sourceMappingURL=index.js.map