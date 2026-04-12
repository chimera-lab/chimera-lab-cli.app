/**
 * Typed Header Content Rule
 *
 * Validates H2 headers against the typed headers registry.
 */

import type { Issue } from "@chimera-lab/core";
import {
  listTypedHeaders,
  listVariableHeaders,
  getTypedHeader,
  matchVariableHeader,
  stripEmoji,
} from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
import { isRecord } from "../type-guards.js";

/**
 * Get suggestions for similar typed headers
 */
function getSuggestions(text: string, maxSuggestions = 3): string[] {
  const textLower = text.toLowerCase();
  const suggestions: string[] = [];

  // Keep suggestions in sync with canonical typed registry
  const knownHeaders = listTypedHeaders();

  for (const name of knownHeaders) {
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
    for (const varHeader of listVariableHeaders()) {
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

      // Check against fixed typed headers
      if (getTypedHeader(cleanText)) {
        continue; // Valid typed header
      }

      // Check for variable headers (e.g., "Step: Configure")
      if (matchVariableHeader(cleanText)) {
        continue; // Valid variable header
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
