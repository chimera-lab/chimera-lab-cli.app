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
  extractEmoji,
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
  readonly description = "Validate headers against typed headers registry (H2 must be typed; typed headers at any level are validated)";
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
      const cleanText = stripEmoji(header.text);

      // Skip Table of Contents (special case)
      if (
        cleanText.toLowerCase() === "table of contents" ||
        cleanText.toLowerCase() === "toc"
      ) {
        continue;
      }

      // Valid if it matches the typed headers registry at any level
      if (getTypedHeader(cleanText)) {
        continue;
      }

      // Valid if it matches a variable header pattern (e.g., "Step: Configure")
      if (matchVariableHeader(cleanText)) {
        continue;
      }

      // H3+ custom headers are allowed — only H2 must be typed
      if (header.level !== 2) {
        continue;
      }

      // Unknown H2 header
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

  fix(context: DocumentContext): string | null {
    // Run check to get issues
    const issues = this.check(context);
    if (issues.length === 0) return null;

    // Split content into lines
    const lines = context.document.content.split('\n');
    let changed = false;

    // Sort issues by line descending (bottom-to-top processing)
    const sortedIssues = [...issues].sort((a, b) => b.line - a.line);

    for (const issue of sortedIssues) {
      // Get suggestions from issue context
      const suggestions = issue.context?.suggestions;
      if (!Array.isArray(suggestions) || suggestions.length !== 1) {
        // Skip if not exactly 1 suggestion (ambiguous)
        continue;
      }

      const suggestion = suggestions[0];
      
      // Skip variable header suggestions (contain ': <description>')
      if (suggestion.includes(': <description>')) {
        continue;
      }

      // Get the line (0-indexed)
      const lineIndex = issue.line - 1;
      if (lineIndex < 0 || lineIndex >= lines.length) continue;

      const currentLine = lines[lineIndex];

      // Extract current emoji prefix (if any)
      const currentEmoji = extractEmoji(currentLine);

      // Look up suggestion's canonical emoji
      const typedHeader = getTypedHeader(suggestion);
      const canonicalEmoji = typedHeader?.emoji;

      // Rebuild the line
      if (canonicalEmoji) {
        lines[lineIndex] = `## ${canonicalEmoji} ${suggestion}`;
      } else {
        lines[lineIndex] = `## ${suggestion}`;
      }

      changed = true;
    }

    return changed ? lines.join('\n') : null;
  }
}
