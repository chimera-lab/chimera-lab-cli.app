/**
 * References Parser
 *
 * Extracts linked references from the `## References` (or `## Related Topics`)
 * section of a markdown document.
 */
// Matches shortcode tokens like :emoji_name:
const SHORTCODE_REGEX = /:[a-z0-9_+\-]+:/gi;
// Matches Unicode emoji characters (broad range)
const UNICODE_EMOJI_REGEX = /[\u{1F000}-\u{1FFFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE00}-\u{FEFF}\u{1F300}-\u{1F9FF}]+/gu;
// Matches markdown links: [text](href)
const MD_LINK_REGEX = /\[(?:[^\]]*)\]\(([^)]+)\)/g;
// Matches inline code that looks like a file path or knowledge reference
const CODE_PATH_REGEX = /`([^`]+(?:\.md|knowledge)[^`]*)`/g;
/**
 * Strip leading emoji (shortcodes and Unicode glyphs) and whitespace from a
 * header text so that "## :book: References" normalises to "references".
 */
function normalizeHeader(raw) {
    return raw
        .replace(SHORTCODE_REGEX, "")
        .replace(UNICODE_EMOJI_REGEX, "")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();
}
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
export function parseReferences(content) {
    const TARGET_HEADERS = new Set(["references", "related topics"]);
    const results = [];
    const lines = content.split("\n");
    let inSection = false;
    for (const line of lines) {
        // Check for any H2 header
        const h2Match = /^##\s+(.+)$/.exec(line);
        if (h2Match?.[1] !== undefined) {
            const headerText = normalizeHeader(h2Match[1]);
            if (TARGET_HEADERS.has(headerText)) {
                inSection = true;
                continue;
            }
            // Any other H2 ends the section
            if (inSection) {
                break;
            }
            continue;
        }
        if (!inSection)
            continue;
        // Extract markdown links
        let linkMatch;
        MD_LINK_REGEX.lastIndex = 0;
        while ((linkMatch = MD_LINK_REGEX.exec(line)) !== null) {
            const href = linkMatch[1];
            if (href !== undefined && href.trim().length > 0) {
                results.push(href.trim());
            }
        }
        // Extract inline-code file references
        let codeMatch;
        CODE_PATH_REGEX.lastIndex = 0;
        while ((codeMatch = CODE_PATH_REGEX.exec(line)) !== null) {
            const path = codeMatch[1];
            if (path !== undefined && path.trim().length > 0) {
                results.push(path.trim());
            }
        }
    }
    return results;
}
//# sourceMappingURL=references-parser.js.map