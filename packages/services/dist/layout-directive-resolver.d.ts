/**
 * LayoutDirectiveResolver
 *
 * End-to-end resolver for `<list>`, `<table>`, and `<card>` layout directives.
 *
 * Pipeline (per file):
 *   1. Parse the markdown source with the recursive-descent parser.
 *   2. For each layout directive found (pending or applied when `overwrite`):
 *      a. Resolve each `<data>` child using `DataProviderRegistry`.
 *      b. Merge resolved values into a block-scoped binding scope.
 *      c. Call the target `visitor` to render the node.
 *      d. Replace the directive body in the source string using the same
 *         pattern as `replaceDirectiveContent`.
 *   3. Return the updated content string (or the original if nothing changed).
 *
 * The resolver is pure I/O — it reads and returns strings, never writes to
 * disk.  The `docs.ts` pipeline handles file I/O.
 */
import type { DirectiveVisitor } from "./render/visitor.js";
export interface LayoutResolveOptions {
    /** Working directory of the current repo (used by DataProviders) */
    cwd: string;
    /**
     * When true, re-render directives that are already marked `applied`.
     * When false (default), only pending directives are rendered.
     */
    overwrite?: boolean;
    /**
     * Override the default `MarkdownVisitor` with a custom visitor.
     * Primarily used in tests or for terminal output.
     */
    visitor?: DirectiveVisitor<string>;
}
export interface LayoutResolveResult {
    /** Updated markdown content (equals `original` when nothing changed) */
    content: string;
    /** Number of layout directives that were rendered */
    rendered: number;
}
export declare class LayoutDirectiveResolver {
    private readonly visitor;
    constructor(visitor?: DirectiveVisitor<string>);
    /**
     * Resolve all layout directives in `content`.
     *
     * @param content  Markdown source string.
     * @param options  Resolution options.
     */
    resolve(content: string, options: LayoutResolveOptions): Promise<LayoutResolveResult>;
}
//# sourceMappingURL=layout-directive-resolver.d.ts.map