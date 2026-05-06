/**
 * Rule Factory
 *
 * Creates rule instances by category or name.
 * Built-in rules are seeded into the registry at module load time.
 * Plugins can add custom rules via `register()` from registry.ts.
 */
import type { RuleCategory } from "@chimera-lab/core";
import type { DocumentRule } from "./base.js";
/**
 * Create all available rules (built-in + registered plugins)
 */
export declare function createAllRules(): DocumentRule[];
/**
 * Create rules by category
 */
export declare function createRulesByCategory(category: RuleCategory): DocumentRule[];
/**
 * Create a specific rule by name
 */
export declare function createRule(name: string): DocumentRule | undefined;
/**
 * Create rules excluding specified names
 */
export declare function createRulesExcept(excludeNames: string[]): DocumentRule[];
/**
 * Get all available rule names
 */
export declare function listRuleNames(): string[];
/**
 * Get rule metadata (name, description, category, severity) for all registered rules
 */
export declare function getRuleMetadata(): Array<{
    name: string;
    description: string;
    category: RuleCategory;
    defaultSeverity: string;
}>;
//# sourceMappingURL=factory.d.ts.map