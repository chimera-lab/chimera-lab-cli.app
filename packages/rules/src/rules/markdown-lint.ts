/**
 * Markdown Lint Rule
 *
 * Validates and auto-fixes markdown formatting using markdownlint.
 * Mirrors the PymarkdownLintRule from the Python implementation.
 */

import { lint } from "markdownlint/sync";
import { applyFixes } from "markdownlint";
import type { Issue } from "@chimera-lab/core";
import { getExpectedEmoji } from "@chimera-lab/core";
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
      const isFixable =
        err.fixInfo != null ||
        ruleId === "MD036"; // handled by applyMd036Fix in fix()
      return this.createIssue(
        `[${ruleId}] ${err.ruleDescription}${detail}`,
        err.lineNumber,
        {
          severity,
          fix: isFixable ? "Auto-fixable by markdownlint" : undefined,
        }
      );
    });
  }

  /**
   * Apply markdownlint auto-fixes to document content.
   * Fixes rules where markdownlint provides fixInfo, plus MD036 (emphasis → heading).
   */
  fix(context: DocumentContext): string | null {
    const content = context.document.content;
    const results = lint({
      strings: { content },
      config: this.buildConfig(context),
    });

    const errors = results["content"] ?? [];

    // Phase 1: markdownlint-native fixes (rules with fixInfo)
    const afterMarkdownlint = errors.some((e) => e.fixInfo != null)
      ? applyFixes(content, errors)
      : content;

    // Phase 2: Re-lint the fixed content so MD036 line numbers are accurate
    // (applyFixes may have added/removed blank lines, shifting line positions)
    const updatedResults = lint({
      strings: { content: afterMarkdownlint },
      config: this.buildConfig(context),
    });
    const updatedErrors = updatedResults["content"] ?? [];

    // Phase 3: MD036 fix — convert emphasis-as-heading to a real heading
    const afterMd036 = applyMd036Fix(afterMarkdownlint, updatedErrors);

    return afterMd036 !== content ? afterMd036 : null;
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

// ---------------------------------------------------------------------------
// MD036 fix helpers
// ---------------------------------------------------------------------------

/** Lint error shape (subset we use) */
interface LintError {
  ruleNames: string[];
  lineNumber: number;
  fixInfo?: unknown;
}

/** Matches **text** or _text_ occupying the whole line (with optional trailing punctuation) */
const EMPHASIS_LINE_RE = /^\*\*(.*?)\*\*[.,;:!?%]?\s*$|^_(.*?)_[.,;:!?%]?\s*$/;

/** Strip bold/italic markers and return plain text, or null if line isn't MD036-style */
function extractEmphasisText(line: string): string | null {
  const m = EMPHASIS_LINE_RE.exec(line.trim());
  if (!m) return null;
  return ((m[1] ?? m[2]) as string).trim();
}

/** Walk backwards and return the emoji from the nearest heading line */
function nearestHeadingEmoji(lines: string[], fromIdx: number): string {
  for (let i = fromIdx - 1; i >= 0; i--) {
    const m = /^#{1,6}\s+(:[\w_-]+:)/.exec(lines[i] ?? "");
    if (m) return m[1]!;
  }
  return ":page_facing_up:";
}

/**
 * Return the heading level of the nearest heading above the given line (0-indexed).
 * Skips lines that are inside fenced code blocks (``` or ~~~) so that
 * comment lines like `# date, author` inside YAML fences are not mistaken
 * for Markdown headings.
 */
function parentHeadingLevel(lines: string[], fromIdx: number): number {
  let inCodeBlock = false;
  for (let i = fromIdx - 1; i >= 0; i--) {
    const line = lines[i] ?? "";
    // Scanning backwards: the closing fence appears before the opening fence.
    // Toggling the flag correctly tracks whether we're inside a block.
    if (/^(`{3,}|~{3,})/.test(line)) {
      inCodeBlock = !inCodeBlock;
      continue;
    }
    if (inCodeBlock) continue;
    const m = /^(#{1,6})\s/.exec(line);
    if (m) return m[1]!.length;
  }
  return 2; // no parent found → treat as if under H2, so new heading is H3
}

/**
 * Convert MD036 violations (emphasis-as-heading) to real headings.
 *
 * Algorithm:
 *  1. Strip **…** / _…_ markers (and trailing punctuation) to get the text.
 *  2. Look up the text in the typed-header registry → use its canonical emoji.
 *  3. If not typed, inherit the emoji from the nearest parent heading.
 *  4. Set heading level = parent level + 1 (capped at H4).
 */
function applyMd036Fix(content: string, errors: LintError[]): string {
  const md036LineIdxs = new Set(
    errors
      .filter(
        (e) =>
          e.ruleNames[0] === "MD036" || e.ruleNames.includes("MD036")
      )
      .map((e) => e.lineNumber - 1) // convert to 0-indexed
  );
  if (md036LineIdxs.size === 0) return content;

  const lines = content.split("\n");

  for (const lineIdx of md036LineIdxs) {
    const line = lines[lineIdx];
    if (!line) continue;

    const text = extractEmphasisText(line);
    if (!text) continue;

    // Typed header takes priority; otherwise inherit parent emoji
    const emoji = getExpectedEmoji(text) ?? nearestHeadingEmoji(lines, lineIdx);

    // One level deeper than parent, never deeper than H4
    const level = Math.min(parentHeadingLevel(lines, lineIdx) + 1, 4);

    lines[lineIdx] = `${"#".repeat(level)} ${emoji} ${text}`;
  }

  return lines.join("\n");
}

// Internal type alias for markdownlint config
type MarkdownLintConfig = Record<string, boolean | Record<string, unknown>>;
