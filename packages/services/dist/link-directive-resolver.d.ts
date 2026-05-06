/**
 * Resolves <link> directives by expanding a var key into a Markdown link.
 *
 * For each LinkNode (processed in reverse offset order):
 *  1. Resolve URL value: vars[node.linkKey] ?? ""
 *  2. Build full URL: node.linkType ? `${node.linkType}:${value}` : value
 *  3. Resolve display text:
 *     - if node.text is empty → use URL value (not full URL with prefix)
 *     - if node.text contains "." → treat as var key: vars[node.text] ?? node.text
 *     - otherwise → use node.text literally
 *  4. Prefix icon: node.icon ? `${node.icon} ${displayText}` : displayText
 *  5. Build markdown link: `[${finalText}](${fullUrl})`
 *  6. Replace only the innerContent portion inside the original node text
 */
import type { LinkNode } from "@chimera-lab/core";
/**
 * Resolve all `<link>` directives in `content`.
 *
 * Nodes are processed in **reverse source order** so that byte-offset
 * replacements do not invalidate earlier offsets.
 *
 * @param nodes   - Parsed `LinkNode[]` produced by `parseLinkDirectives`
 * @param vars    - Variable lookup map (key → resolved value)
 * @param content - Original markdown source string
 * @returns Updated markdown source string
 */
export declare function resolveLinkDirectives(nodes: LinkNode[], vars: Record<string, string>, content: string): string;
//# sourceMappingURL=link-directive-resolver.d.ts.map