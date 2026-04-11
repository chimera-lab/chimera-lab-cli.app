/**
 * Header Inheritance Rule
 *
 * Validates H3+ headers inherit parent H2 emoji.
 * Enforces typed header placement (e.g., Step only under Guides).
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

/**
 * Typed headers that require specific parent sections
 * Maps child header name -> set of allowed parent header names
 */
const PARENT_REQUIREMENTS: Record<string, Set<string>> = {
  Step: new Set(["Guides"]),
};

/**
 * Strip emoji from header text
 */
function stripEmoji(text: string): string {
  // Remove emoji characters and variation selectors
  return text
    .replace(
      /[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}]/gu,
      ""
    )
    .replace(/^:\w+:\s*/, "") // Remove :emoji: shortcodes
    .trim();
}

/**
 * Extract emoji from header text
 */
function extractEmoji(text: string): string | null {
  // Match native emoji
  const emojiMatch = text.match(
    /^([\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}][\u{FE00}-\u{FE0F}]?)/u
  );
  if (emojiMatch) {
    return emojiMatch[1] ?? null;
  }

  // Match :emoji: shortcode
  const shortcodeMatch = text.match(/^(:\w+:)/);
  if (shortcodeMatch) {
    return shortcodeMatch[1] ?? null;
  }

  return null;
}

/**
 * Known typed headers
 */
const TYPED_HEADERS = new Set([
  "Overview",
  "Requirements",
  "Installation",
  "Usage",
  "Configuration",
  "Development",
  "Testing",
  "Deployment",
  "Contributing",
  "License",
  "Guides",
  "References",
  "Troubleshooting",
  "FAQ",
  "Changelog",
  "Roadmap",
  "Architecture",
  "API",
  "Examples",
  "Tools",
  "Resources",
  "Dependencies",
  "Performance",
  "Security",
  "Appendix",
  "Glossary",
  "Index",
  "Step",
  "Chapter",
  "Guide",
]);

export class HeaderInheritanceRule extends BaseRule {
  readonly name = "header-inheritance";
  readonly description =
    "Validate H3+ headers inherit parent emoji and typed header placement";
  readonly category = "headers" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document } = context;
    const headers = document.headers;

    if (headers.length === 0) return issues;

    // Track current parent headers at each level
    const parentAtLevel: Map<number, { emoji: string | null; text: string }> =
      new Map();

    for (const header of headers) {
      const headerEmoji = extractEmoji(header.text);
      const cleanText = stripEmoji(header.text);

      // Update parent tracking
      parentAtLevel.set(header.level, { emoji: headerEmoji, text: cleanText });

      // Clear deeper levels
      for (const level of parentAtLevel.keys()) {
        if (level > header.level) {
          parentAtLevel.delete(level);
        }
      }

      // Skip H1 and H2 (they set context, don't inherit)
      if (header.level <= 2) {
        continue;
      }

      // Get parent H2
      const parentH2 = parentAtLevel.get(2);
      if (!parentH2) {
        continue; // No parent H2 - hierarchy issue (handled by hierarchy rule)
      }

      // Check if this is a typed header (e.g., "Step: Something")
      const typedMatch = cleanText.match(/^(\w+):/);
      const headerName = typedMatch ? typedMatch[1] ?? null : null;

      if (headerName && TYPED_HEADERS.has(headerName)) {
        // Check typed header placement
        const allowedParents = PARENT_REQUIREMENTS[headerName];
        if (allowedParents) {
          const parentName = stripEmoji(parentH2.text);
          if (!allowedParents.has(parentName)) {
            issues.push(
              this.createIssue(
                `'${headerName}' header can only exist under ${[...allowedParents].join(", ")} section, but found under '${parentName}'`,
                header.line,
                {
                  context: {
                    headerName,
                    parentName,
                    allowedParents: [...allowedParents],
                  },
                }
              )
            );
          }
        }
      } else {
        // Not a typed header - must inherit parent emoji
        if (parentH2.emoji && !headerEmoji) {
          issues.push(
            this.createIssue(
              `H${header.level} header missing emoji prefix (should inherit '${parentH2.emoji}' from parent)`,
              header.line,
              {
                fix: `Add '${parentH2.emoji}' prefix to header`,
                context: {
                  expectedEmoji: parentH2.emoji,
                  headerText: header.text,
                  headerLevel: header.level,
                },
              }
            )
          );
        } else if (parentH2.emoji && headerEmoji && headerEmoji !== parentH2.emoji) {
          issues.push(
            this.createIssue(
              `H${header.level} header emoji '${headerEmoji}' doesn't match parent emoji '${parentH2.emoji}'`,
              header.line,
              {
                fix: `Change emoji from '${headerEmoji}' to '${parentH2.emoji}'`,
                context: {
                  expectedEmoji: parentH2.emoji,
                  actualEmoji: headerEmoji,
                  headerText: header.text,
                  headerLevel: header.level,
                },
              }
            )
          );
        }
      }
    }

    return issues;
  }
}
