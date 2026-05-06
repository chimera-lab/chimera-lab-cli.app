/**
 * References Parser
 *
 * Extracts linked references from the `## References` (or `## Related Topics`)
 * section of a markdown document.
 */
/**
 * Extract markdown link hrefs from the `## References` or
 * `## Related Topics` section of the given markdown content.
 *
 * Parsing rules:
 * - Scans for an H2 header whose normalised text equals "references" or
 *   "related topics" (emoji and extra whitespace are stripped before
 *   comparison).
 * - Collects all `[text](href)` links found before the next H2 header.
 * - Also collects inline-code file references that end in `.md` or contain
 *   the word `knowledge`.
 * - Returns hrefs/paths as-is (no resolution against a base path).
 *
 * @param content - Raw markdown content
 * @returns Array of href strings found in the section
 */
export declare function parseReferences(content: string): string[];
//# sourceMappingURL=references-parser.d.ts.map