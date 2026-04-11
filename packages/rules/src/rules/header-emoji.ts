/**
 * Header Emoji Rule
 *
 * Validates that H2 headers have the correct emoji prefix.
 */

import type { Issue } from "@chimera-lab/core";
import {
  isTypedHeader,
  getExpectedEmoji,
  matchVariableHeader,
} from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class HeaderEmojiRule extends BaseRule {
  readonly name = "header-emoji";
  readonly description = "Check that H2 headers have the correct emoji prefix";
  readonly category = "headers" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document } = context;

    // Only check H2 headers
    const h2Headers = document.headers.filter((h) => h.level === 2);

    for (const header of h2Headers) {
      const headerName = header.text;

      // Check if it's a typed header
      const isTyped = isTypedHeader(headerName);
      const isVariable = matchVariableHeader(headerName) !== undefined;

      if (!isTyped && !isVariable) {
        // Not a typed header, skip (handled by typed-header rule if needed)
        continue;
      }

      // Get expected emoji
      const expectedEmoji = getExpectedEmoji(headerName);
      if (!expectedEmoji) continue;

      // Check if emoji is present and correct
      if (!header.emoji) {
        issues.push(
          this.createIssue(
            `Header "${headerName}" is missing emoji prefix. Expected: ${expectedEmoji}`,
            header.line,
            {
              fix: `Add ${expectedEmoji} prefix: "${expectedEmoji} ${headerName}"`,
              context: {
                header: headerName,
                expected: expectedEmoji,
              },
            }
          )
        );
      } else if (header.emoji !== expectedEmoji) {
        issues.push(
          this.createIssue(
            `Header "${headerName}" has wrong emoji. Found: ${header.emoji}, expected: ${expectedEmoji}`,
            header.line,
            {
              fix: `Change emoji to ${expectedEmoji}`,
              context: {
                header: headerName,
                found: header.emoji,
                expected: expectedEmoji,
              },
            }
          )
        );
      }
    }

    return issues;
  }

  /**
   * Fix emoji issues by adding/correcting prefixes
   */
  fix(context: DocumentContext): string | null {
    const issues = this.check(context);
    if (issues.length === 0) return null;

    let content = context.document.content;
    const lines = content.split("\n");

    // Sort by line number descending to avoid offset issues
    const sortedIssues = [...issues].sort(
      (a, b) => (b.line ?? 0) - (a.line ?? 0)
    );

    for (const issue of sortedIssues) {
      if (!issue.line || !issue.context) continue;

      const lineIndex = issue.line - 1;
      const line = lines[lineIndex];
      if (!line) continue;

      const expected = issue.context["expected"];
      const headerName = issue.context["header"];
      const found = issue.context["found"];
      if (typeof expected !== "string" || typeof headerName !== "string") {
        continue;
      }
      const foundEmoji = typeof found === "string" ? found : undefined;

      // Build fixed line
      const prefix = "## ";
      let fixedContent: string;

      if (!foundEmoji) {
        // Add missing emoji
        fixedContent = `${prefix}${expected} ${headerName}`;
      } else {
        // Replace wrong emoji
        const currentRaw = line.slice(prefix.length);
        fixedContent = `${prefix}${currentRaw.replace(foundEmoji, expected)}`;
      }

      lines[lineIndex] = fixedContent;
    }

    return lines.join("\n");
  }
}
