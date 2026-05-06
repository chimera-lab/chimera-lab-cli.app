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
import type { CodeNode } from "@chimera-lab/core";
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
export declare function resolveCodeDirectives(nodes: CodeNode[], vars: Record<string, string>, content: string): string;
//# sourceMappingURL=code-directive-resolver.d.ts.map