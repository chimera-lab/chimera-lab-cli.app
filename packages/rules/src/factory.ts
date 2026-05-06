/**
 * Rule Factory
 *
 * Creates rule instances by category or name.
 * Built-in rules are seeded into the registry at module load time.
 * Plugins can add custom rules via `register()` from registry.ts.
 */

import type { RuleCategory } from "@chimera-lab/core";
import type { DocumentRule } from "./base.js";
import { register, getRegisteredRuleClasses } from "./registry.js";
import { BrokenLinkRule } from "./rules/broken-link.js";
import { HeaderEmojiRule } from "./rules/header-emoji.js";
import { MarkdownLintRule } from "./rules/markdown-lint.js";
import { HeaderHierarchyRule } from "./rules/header-hierarchy.js";
import { CodeBlockRule } from "./rules/code-block.js";
import { TocRule } from "./rules/toc.js";
import { LinkFormatRule } from "./rules/link-format.js";
import { OrderedListRule } from "./rules/ordered-list.js";
import { TableFormatRule } from "./rules/table-format.js";
import { TypedHeaderContentRule } from "./rules/typed-header-content.js";
import { UnresolvedTemplateRule } from "./rules/unresolved-template.js";
import { MdformatRule } from "./rules/mdformat.js";
import { RepoTypeContractRule } from "./rules/repo-type-contract.js";
import { LayoutDirectivesRule } from "./rules/layout-directives.js";
import { AppliedDirectivesInTemplateRule } from "./rules/applied-directives-in-template.js";

/**
 * Built-in rules — seeded into the registry once at module load
 */
const BUILTIN_RULES: Array<new () => DocumentRule> = [
  BrokenLinkRule,
  HeaderEmojiRule,
  MarkdownLintRule,
  HeaderHierarchyRule,
  TypedHeaderContentRule,
  CodeBlockRule,
  TocRule,
  LinkFormatRule,
  OrderedListRule,
  TableFormatRule,
  UnresolvedTemplateRule,
  MdformatRule,
  RepoTypeContractRule,
  LayoutDirectivesRule,
  AppliedDirectivesInTemplateRule,
];

for (const RuleClass of BUILTIN_RULES) {
  register(RuleClass);
}

/**
 * Create all available rules (built-in + registered plugins)
 */
export function createAllRules(): DocumentRule[] {
  return Array.from(getRegisteredRuleClasses().values()).map(
    (RuleClass) => new RuleClass()
  );
}

/**
 * Create rules by category
 */
export function createRulesByCategory(category: RuleCategory): DocumentRule[] {
  return createAllRules().filter((rule) => rule.category === category);
}

/**
 * Create a specific rule by name
 */
export function createRule(name: string): DocumentRule | undefined {
  const RuleClass = getRegisteredRuleClasses().get(name);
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
  return Array.from(getRegisteredRuleClasses().keys());
}

/**
 * Get rule metadata (name, description, category, severity) for all registered rules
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
