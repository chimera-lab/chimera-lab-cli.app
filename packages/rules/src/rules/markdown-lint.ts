/**
 * Markdown Lint Rule
 *
 * Validates and auto-fixes markdown formatting using markdownlint.
 * Mirrors the PymarkdownLintRule from the Python implementation.
 */

import { lint } from "markdownlint/sync";
import { applyFixes } from "markdownlint";
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

/**
 * Default rules disabled for documentation (too restrictive or handled by other rules).
 * Can be overridden via rule config:
 *   - `disabledRules`: string[] — additional rules to disable on top of defaults
 *   - `enabledRules`:  string[] — rules to re-enable from the default disabled set
 */
const DEFAULT_DISABLED_RULES: ReadonlyArray<string> = [
  "MD013", // Line length — too restrictive for docs
  "MD033", // Inline HTML — needed for badges, formatting
  "MD040", // Fenced code language — handled by code-block rule
  "MD041", // First line H1 — templates may have frontmatter
  "MD043", // Required header structure — template-specific
  "MD044", // Proper names capitalization — too opinionated
  "MD060", // Table column style — not auto-fixable, too opinionated
];

/**
 * Rules with ERROR severity (break functionality).
 * Mirrors CRITICAL_RULES from the Python PymarkdownLintRule.
 */
const CRITICAL_RULES = new Set(["MD051", "MD052"]);

export class MarkdownLintRule extends BaseRule {
  readonly name = "lint";
  readonly description = "Validate markdown formatting with markdownlint";
  readonly category = "formatting" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const content = context.document.content;
    const results = lint({
      strings: { content },
      config: this.buildConfig(context),
    });

    const errors = results["content"] ?? [];
    return errors.map((err) => {
      const ruleId = err.ruleNames[0] ?? "unknown";
      const severity = CRITICAL_RULES.has(ruleId) ? "error" : "warning";
      const detail = err.errorDetail ? `: ${err.errorDetail}` : "";
      return this.createIssue(
        `[${ruleId}] ${err.ruleDescription}${detail}`,
        err.lineNumber,
        {
          severity,
          fix: err.fixInfo != null ? "Auto-fixable by markdownlint" : undefined,
        }
      );
    });
  }

  /**
   * Apply markdownlint auto-fixes to document content.
   * Only fixes issues that markdownlint can correct automatically.
   */
  fix(context: DocumentContext): string | null {
    const content = context.document.content;
    const results = lint({
      strings: { content },
      config: this.buildConfig(context),
    });

    const errors = results["content"] ?? [];
    const fixable = errors.filter((e) => e.fixInfo != null);
    if (fixable.length === 0) return null;

    return applyFixes(content, errors);
  }

  private buildConfig(context: DocumentContext): MarkdownLintConfig {
    const { config } = context;

    const extraDisabled = Array.isArray(config["disabledRules"])
      ? (config["disabledRules"] as string[])
      : [];

    const reEnabled = Array.isArray(config["enabledRules"])
      ? (config["enabledRules"] as string[])
      : [];

    const disabled = [
      ...DEFAULT_DISABLED_RULES.filter((r) => !reEnabled.includes(r)),
      ...extraDisabled,
    ];

    const overrides: Record<string, boolean> = {};
    for (const rule of disabled) {
      overrides[rule] = false;
    }

    return { default: true, ...overrides };
  }
}
