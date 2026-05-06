/**
 * Header Hierarchy Rule
 *
 * Validates proper header nesting (H1 -> H2 -> H3, no skipping levels).
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class HeaderHierarchyRule extends BaseRule {
  readonly name = "header-hierarchy";
  readonly description = "Check proper header level nesting (no skipping levels)";
  readonly category = "headers" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document } = context;
    const headers = document.headers;

    if (headers.length === 0) return issues;

    // Track last seen level
    let lastLevel = 0;

    for (const header of headers) {
      const { level, line, rawText } = header;

      // First header check
      if (lastLevel === 0) {
        // First header should be H1
        if (level !== 1) {
          issues.push(
            this.createIssue(
              `First header should be H1, found H${level}: "${rawText}"`,
              line,
              { severity: "info" }
            )
          );
        }
        lastLevel = level;
        continue;
      }

      // Check for skipped levels (e.g., H1 -> H3)
      if (level > lastLevel + 1) {
        issues.push(
          this.createIssue(
            `Header level skipped: went from H${lastLevel} to H${level}. Header: "${rawText}"`,
            line,
            {
              fix: `Use H${lastLevel + 1} instead of H${level}`,
              context: {
                expected: lastLevel + 1,
                found: level,
              },
            }
          )
        );
      }

      lastLevel = level;
    }

    // Check for multiple H1 headers
    const h1Headers = headers.filter((h) => h.level === 1);
    if (h1Headers.length > 1) {
      for (let i = 1; i < h1Headers.length; i++) {
        const header = h1Headers[i];
        if (header) {
          issues.push(
            this.createIssue(
              `Multiple H1 headers found. Document should have only one H1: "${header.rawText}"`,
              header.line,
              { severity: "warning" }
            )
          );
        }
      }
    }

    return issues;
  }
}
