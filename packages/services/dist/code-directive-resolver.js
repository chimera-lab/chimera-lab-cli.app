/**
 * Resolves <code> directives by injecting variable declarations
 * at the top of fenced code blocks.
 *
 * For each CodeNode:
 *  1. Resolve each CodeDataNode's <var> child using the vars dict
 *  2. Generate the declaration line for the code block language
 *  3. Skip if MarkupLanguage or if the var is already declared in codeBody
 *  4. Prepend all new declarations to the top of the fenced code block
 *  5. Replace the directive range in the source content
 */
import { getVarDeclaration, hasVarDeclaration, } from "@chimera-lab/core";
// ─── Public API ───────────────────────────────────────────────────────────────
/**
 * Resolve all `<code>` directives in `content` by injecting variable
 * declarations at the top of each fenced code block.
 *
 * Nodes are processed in **reverse source order** so that byte-offset
 * replacements do not invalidate earlier offsets.
 *
 * @param nodes   - Parsed `CodeNode[]` produced by `parseCodeDirectives`
 * @param vars    - Variable lookup map (key → resolved value)
 * @param content - Original markdown source string
 * @returns Updated markdown source string
 */
export function resolveCodeDirectives(nodes, vars, content) {
    // Process in reverse order to preserve byte offsets
    const sorted = [...nodes].sort((a, b) => b.range.start - a.range.start);
    let result = content;
    for (const node of sorted) {
        const declarations = [];
        for (const codeDataNode of node.dataChildren) {
            const varKey = codeDataNode.child.key;
            const value = vars[varKey];
            if (value === undefined) {
                console.warn(`[code-directive-resolver] Variable "${varKey}" not found in vars dict — skipping injection for <data name="${codeDataNode.name}">`);
                continue;
            }
            const declaration = getVarDeclaration(node.lang, codeDataNode.name, value);
            // MarkupLanguage — injection not applicable
            if (declaration === null)
                continue;
            // Already declared in the code block body — skip
            if (hasVarDeclaration(node.codeBody, codeDataNode.name))
                continue;
            declarations.push(declaration);
        }
        // Reconstruct the fenced code block (declarations injected or plain)
        const newCodeBlock = declarations.length === 0
            ? "```" + node.lang + "\n" + node.codeBody + "```"
            : "```" + node.lang + "\n" +
                declarations.join("\n") + "\n\n" +
                node.codeBody +
                "```";
        // Take the exact original text for this node from the current result
        // (safe because nodes are processed in reverse offset order — earlier
        // ranges are untouched at this point).
        // Replace only the fenced code block inside it, keeping the surrounding
        // <!-- <code> --> ... <!-- </code> --> wrapper intact so future renders
        // can re-resolve the directive.
        const originalNodeText = result.slice(node.range.start, node.range.end);
        const fenceRe = /```[\w.-]*\n[\s\S]*?```/;
        const replacement = originalNodeText.replace(fenceRe, newCodeBlock);
        result =
            result.slice(0, node.range.start) +
                replacement +
                result.slice(node.range.end);
    }
    return result;
}
//# sourceMappingURL=code-directive-resolver.js.map