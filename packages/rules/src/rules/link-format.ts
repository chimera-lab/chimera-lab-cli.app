/**
 * Link Format Rule
 *
 * Validates that links use proper markdown format.
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class LinkFormatRule extends BaseRule {
  readonly name = "link-format";
  readonly description = "Check that links use proper markdown format";
  readonly category = "links" as const;
  readonly defaultSeverity = "info" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document } = context;

    // Check for bare URLs in content (not inside code blocks)
    const lines = document.content.split("\n");
    const codeBlockLines = new Set<number>();

    // Mark lines inside code blocks
    for (const block of document.codeBlocks) {
      for (let i = block.startLine; i <= block.endLine; i++) {
        codeBlockLines.add(i);
      }
    }

    // Regex for bare URLs — two separate lookbehinds avoid a character class
    // containing [ which TypeScript rejects as ambiguous
    const bareUrlRegex = /(?<![(])(?<!\[)(https?:\/\/[^\s)>\]]+)(?![)\]])/g;

    for (let i = 0; i < lines.length; i++) {
      const lineNum = i + 1;

      // Skip code block lines
      if (codeBlockLines.has(lineNum)) continue;

      const line = lines[i];
      if (!line) continue;

      let match;
      while ((match = bareUrlRegex.exec(line)) !== null) {
        const url = match[0];

        // Skip if it's part of a markdown link already
        const beforeMatch = line.slice(0, match.index);
        if (beforeMatch.endsWith("](") || beforeMatch.endsWith("]: ")) {
          continue;
        }

        issues.push(
          this.createIssue(
            `Bare URL found: "${url}" - should use markdown link format`,
            lineNum,
            {
              fix: `Convert to: [descriptive text](${url})`,
              context: { url },
            }
          )
        );
      }
    }

    // Check for empty link text
    for (const link of document.links) {
      if (!link.text.trim()) {
        issues.push(
          this.createIssue(
            `Link has empty text: "${link.href}"`,
            link.line,
            {
              severity: "warning",
              fix: "Add descriptive text to link",
              context: { href: link.href },
            }
          )
        );
      }
    }

    return issues;
  }
}
