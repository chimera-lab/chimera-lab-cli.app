/**
 * Rule Factory
 *
 * Creates rule instances by category or name.
 */

import type { RuleCategory } from "@chimera-lab/core";
import type { DocumentRule } from "./base.js";
import { BrokenLinkRule } from "./rules/broken-link.js";
import { HeaderEmojiRule } from "./rules/header-emoji.js";
import { HeaderHierarchyRule } from "./rules/header-hierarchy.js";
import { HeaderInheritanceRule } from "./rules/header-inheritance.js";
import { CodeBlockRule } from "./rules/code-block.js";
import { TocRule } from "./rules/toc.js";
import { LinkFormatRule } from "./rules/link-format.js";
import { OrderedListRule } from "./rules/ordered-list.js";
import { TableFormatRule } from "./rules/table-format.js";
import { TypedHeaderContentRule } from "./rules/typed-header-content.js";

/**
 * All available rules
 */
const ALL_RULES: Array<new () => DocumentRule> = [
  BrokenLinkRule,
  HeaderEmojiRule,
  HeaderHierarchyRule,
  HeaderInheritanceRule,
  TypedHeaderContentRule,
  CodeBlockRule,
  TocRule,
  LinkFormatRule,
  OrderedListRule,
  TableFormatRule,
];

/**
 * Rule name to class mapping
 */
const RULE_MAP = new Map<string, new () => DocumentRule>();

// Populate rule map
for (const RuleClass of ALL_RULES) {
  const instance = new RuleClass();
  RULE_MAP.set(instance.name, RuleClass);
}

/**
 * Create all available rules
 */
export function createAllRules(): DocumentRule[] {
  return ALL_RULES.map((RuleClass) => new RuleClass());
}

/**
 * Create rules by category
 */
export function createRulesByCategory(category: RuleCategory): DocumentRule[] {
  return ALL_RULES.map((RuleClass) => new RuleClass()).filter(
    (rule) => rule.category === category
  );
}

/**
 * Create a specific rule by name
 */
export function createRule(name: string): DocumentRule | undefined {
  const RuleClass = RULE_MAP.get(name);
  return RuleClass ? new RuleClass() : undefined;
}

/**
 * Create rules excluding specified names
 */
export function createRulesExcept(excludeNames: string[]): DocumentRule[] {
  const excludeSet = new Set(excludeNames);
  return createAllRules().filter((rule) => !excludeSet.has(rule.name));
}

/**
 * Get all available rule names
 */
export function listRuleNames(): string[] {
  return Array.from(RULE_MAP.keys());
}

/**
 * Get rule metadata
 */
export function getRuleMetadata(): Array<{
  name: string;
  description: string;
  category: RuleCategory;
  defaultSeverity: string;
}> {
  return createAllRules().map((rule) => ({
    name: rule.name,
    description: rule.description,
    category: rule.category,
    defaultSeverity: rule.defaultSeverity,
  }));
}
