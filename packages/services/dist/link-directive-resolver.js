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
// ─── Public API ───────────────────────────────────────────────────────────────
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
export function resolveLinkDirectives(nodes, vars, content) {
    // Process in reverse order to preserve byte offsets
    const sorted = [...nodes].sort((a, b) => b.range.start - a.range.start);
    let result = content;
    for (const node of sorted) {
        // 1. Resolve URL value
        const urlValue = vars[node.linkKey] ?? "";
        // 2. Build full URL
        const fullUrl = node.linkType ? `${node.linkType}:${urlValue}` : urlValue;
        // 3. Resolve display text
        let displayText;
        if (!node.text) {
            displayText = urlValue;
        }
        else if (node.text.includes(".")) {
            displayText = vars[node.text] ?? node.text;
        }
        else {
            displayText = node.text;
        }
        // 4. Prefix icon
        const finalText = node.icon ? `${node.icon} ${displayText}` : displayText;
        // 5. Build markdown link
        const markdownLink = `[${finalText}](${fullUrl})`;
        // 6. Replace inside the node wrapper, preserving it
        const originalNodeText = result.slice(node.range.start, node.range.end);
        let replacement;
        if (node.innerContent && originalNodeText.includes(node.innerContent)) {
            // Replace the existing inner content with the new link
            replacement = originalNodeText.replace(node.innerContent, markdownLink);
        }
        else {
            // No inner content yet (first pass) — insert link between open and close tags
            // and mark rawOpen as applied
            const appliedOpen = addAppliedAttr(node.rawOpen);
            replacement = appliedOpen + markdownLink + node.rawClose;
        }
        // Mark as applied in the open tag if not already done
        if (!replacement.includes(" applied")) {
            replacement = replacement.replace(node.rawOpen, addAppliedAttr(node.rawOpen));
        }
        result =
            result.slice(0, node.range.start) +
                replacement +
                result.slice(node.range.end);
    }
    return result;
}
// ─── Helpers ─────────────────────────────────────────────────────────────────
/**
 * Add `applied` attribute to a rawOpen comment tag.
 * e.g. `<!-- <link link="x" type="mailto"> -->` → `<!-- <link link="x" type="mailto" applied> -->`
 */
function addAppliedAttr(rawOpen) {
    // Already applied — no-op
    if (/\bapplied\b/.test(rawOpen))
        return rawOpen;
    // Insert "applied" before the closing "> -->"
    return rawOpen.replace(/>\s*-->$/, " applied> -->");
}
//# sourceMappingURL=link-directive-resolver.js.map