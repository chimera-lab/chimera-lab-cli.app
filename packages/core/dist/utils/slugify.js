/**
 * URL-safe slug generation
 */
/**
 * Convert text to URL-safe slug
 *
 * Handles:
 * - Lowercase conversion
 * - Space to hyphen
 * - Remove special characters
 * - Remove emoji
 * - Collapse multiple hyphens
 */
export function slugify(text) {
    return (text
        .toLowerCase()
        // Remove emoji (Unicode emoji ranges)
        .replace(/[\u{1F300}-\u{1F9FF}]/gu, "")
        // Remove emoji shortcodes
        .replace(/:[a-z_]+:/g, "")
        // Replace spaces and underscores with hyphens
        .replace(/[\s_]+/g, "-")
        // Remove special characters except hyphens
        .replace(/[^\w-]/g, "")
        // Collapse multiple hyphens
        .replace(/-+/g, "-")
        // Remove leading/trailing hyphens
        .replace(/^-|-$/g, ""));
}
/**
 * Generate anchor link from header text
 */
export function headerToAnchor(headerText) {
    return `#${slugify(headerText)}`;
}
//# sourceMappingURL=slugify.js.map