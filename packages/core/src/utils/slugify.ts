/**
 * URL-safe slug generation
 */

/**
 * Convert heading text to the anchor slug GitHub generates for it
 *
 * Mirrors GitHub's heading-id rules (the same algorithm markdownlint MD051 uses):
 * - HTML comments and tags are not part of the anchor
 * - Lowercase conversion
 * - Letters, marks, numbers, underscores and hyphens are kept; everything else
 *   (punctuation, emoji, shortcode colons) is removed
 * - Each space becomes a hyphen; nothing is collapsed or trimmed
 *   (`A & B` → `a--b`, `:tag: Name` → `tag-name`)
 */
export function slugify(text: string): string {
  return text
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<[^>]+>/g, "")
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}\p{Pc}\- ]/gu, "")
    .replace(/ /g, "-");
}

/**
 * Generate anchor link from header text
 */
export function headerToAnchor(headerText: string): string {
  return `#${slugify(headerText)}`;
}
