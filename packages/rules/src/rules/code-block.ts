/**
 * Code Block Rule
 *
 * Validates that code blocks have language specification.
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class CodeBlockRule extends BaseRule {
  readonly name = "code-block";
  readonly description = "Check that code blocks have language specification";
  readonly category = "formatting" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document, config } = context;

    const requireLanguage =
      typeof config["requireLanguage"] === "boolean" ? config["requireLanguage"] : true;
    if (!requireLanguage) return issues;

    for (const block of document.codeBlocks) {
      if (!block.language) {
        issues.push(
          this.createIssue(
            `Code block at line ${block.startLine} is missing language specification`,
            block.startLine,
            {
              fix: 'Add language identifier after opening fence (e.g., ```python)',
              context: {
                startLine: block.startLine,
                endLine: block.endLine,
              },
            }
          )
        );
      }
    }

    return issues;
  }

  /**
   * Fix by adding default language to unlabeled code blocks
   */
  fix(context: DocumentContext): string | null {
    const issues = this.check(context);
    if (issues.length === 0) return null;

    const defaultLanguage =
      typeof context.config["defaultLanguage"] === "string"
        ? context.config["defaultLanguage"]
        : "text";
    const lines = context.document.content.split("\n");

    // Sort by line descending
    const sortedIssues = [...issues].sort(
      (a, b) => (b.line ?? 0) - (a.line ?? 0)
    );

    for (const issue of sortedIssues) {
      if (!issue.line) continue;

      const lineIndex = issue.line - 1;
      const line = lines[lineIndex];

      // Check if it's a fence line without language
      if (line && /^```\s*$/.test(line)) {
        lines[lineIndex] = "```" + defaultLanguage;
      }
    }

    return lines.join("\n");
  }
}
