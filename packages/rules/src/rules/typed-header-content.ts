/**
 * Typed Header Content Rule
 *
 * Validates H2 headers against the typed headers registry.
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
import { isRecord } from "../type-guards.js";

/**
 * Known typed headers with their emojis
 */
const TYPED_HEADERS: Record<string, string> = {
  Overview: "🔭",
  Requirements: "📋",
  Installation: "📦",
  Usage: "🚀",
  Configuration: "⚙️",
  Development: "🛠️",
  Testing: "🧪",
  Deployment: "🌐",
  Contributing: "🤝",
  License: "📄",
  Guides: "🗺️",
  References: "📚",
  Troubleshooting: "🔧",
  FAQ: "❓",
  Changelog: "📝",
  Roadmap: "🛣️",
  Architecture: "🏗️",
  API: "🔌",
  Examples: "💡",
  Tools: "🧰",
  Resources: "🔗",
  Dependencies: "📦",
  Performance: "⚡",
  Security: "🔒",
  Appendix: "📎",
  Glossary: "📖",
  Index: "🔍",
};

/**
 * Variable header patterns (prefix: content)
 */
const VARIABLE_HEADERS = new Set(["Step", "Chapter", "Guide"]);

/**
 * Strip emoji from header text
 */
function stripEmoji(text: string): string {
  return text
    .replace(
      /[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE00}-\u{FE0F}]/gu,
      ""
    )
    .replace(/^:\w+:\s*/, "")
    .trim();
}

/**
 * Get suggestions for similar typed headers
 */
function getSuggestions(text: string, maxSuggestions = 3): string[] {
  const textLower = text.toLowerCase();
  const suggestions: string[] = [];

  for (const name of Object.keys(TYPED_HEADERS)) {
    // Check prefix match
    if (
      textLower.length >= 3 &&
      name.toLowerCase().startsWith(textLower.slice(0, 3))
    ) {
      suggestions.push(name);
      if (suggestions.length >= maxSuggestions) break;
      continue;
    }

    // Check if text contains header name or vice versa
    if (textLower.includes(name.toLowerCase()) || name.toLowerCase().includes(textLower)) {
      suggestions.push(name);
      if (suggestions.length >= maxSuggestions) break;
    }
  }

  // Check for variable headers
  if (text.includes(":")) {
    const prefix = text.split(":")[0]?.trim().toLowerCase();
    for (const varHeader of VARIABLE_HEADERS) {
      if (varHeader.toLowerCase() === prefix) {
        suggestions.push(`${varHeader}: <description>`);
        break;
      }
    }
  }

  return suggestions.slice(0, maxSuggestions);
}

export class TypedHeaderContentRule extends BaseRule {
  readonly name = "typed-header-content";
  readonly description = "Validate H2 headers against typed headers registry";
  readonly category = "headers" as const;
  readonly defaultSeverity = "error" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document, config } = context;
    const documentHeaders = document.headers;

    // Check if enforcement is enabled
    const validation = isRecord(config["validation"]) ? config["validation"] : undefined;
    const headerSettings = validation && isRecord(validation["headers"]) ? validation["headers"] : undefined;

    const enforceTypedHeaders =
      typeof headerSettings?.["enforceTypedHeaders"] === "boolean"
        ? headerSettings["enforceTypedHeaders"]
        : true;
    const allowCustomHeaders =
      typeof headerSettings?.["allowCustomHeaders"] === "boolean"
        ? headerSettings["allowCustomHeaders"]
        : false;

    if (!enforceTypedHeaders || allowCustomHeaders) {
      return issues;
    }

    for (const header of documentHeaders) {
      // Only validate H2 headers
      if (header.level !== 2) {
        continue;
      }

      const cleanText = stripEmoji(header.text);

      // Skip Table of Contents (special case)
      if (
        cleanText.toLowerCase() === "table of contents" ||
        cleanText.toLowerCase() === "toc"
      ) {
        continue;
      }

      // Check against typed headers
      if (TYPED_HEADERS[cleanText]) {
        continue; // Valid typed header
      }

      // Check for variable headers (e.g., "Step: Configure")
      if (cleanText.includes(":")) {
        const prefix = cleanText.split(":")[0]?.trim();
        if (prefix && VARIABLE_HEADERS.has(prefix)) {
          continue; // Valid variable header
        }
      }

      // Unknown header
      const suggestions = getSuggestions(cleanText);
      let message = `H2 header '${cleanText}' is not a recognized typed header`;
      if (suggestions.length > 0) {
        message += `. Did you mean: ${suggestions.join(", ")}?`;
      }

      issues.push(
        this.createIssue(message, header.line, {
          context: {
            headerText: cleanText,
            rawText: header.rawText,
            suggestions,
          },
        })
      );
    }

    return issues;
  }
}
