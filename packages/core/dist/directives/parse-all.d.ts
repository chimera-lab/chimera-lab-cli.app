/**
 * parseAllDirectives — unified document directive parser
 *
 * Combines the layout recursive-descent parser (`parseLayoutDirectives`)
 * with the legacy flat-directive parser (`parseTemplateDirectives`) to
 * produce a single sorted `DocumentNode[]` covering every directive in
 * the document.
 *
 * This enables a "parse-once" strategy: callers compute the AST once per
 * file and then iterate the typed node list for each processing phase
 * instead of re-scanning the raw string with separate regex passes.
 *
 * Dependency order is preserved: nodes are sorted by their byte offset in
 * the source string.
 */
import type { DocumentNode } from "./ast.js";
/**
 * Parse all directives in a markdown document and return them as a sorted
 * `DocumentNode[]` by ascending byte offset.
 *
 * Layout parse errors are silently swallowed (the layout nodes simply won't
 * appear in the result) to avoid blocking the other directive phases when
 * only layout syntax is malformed.
 *
 * @param src  Raw markdown source string.
 */
export declare function parseAllDirectives(src: string): DocumentNode[];
//# sourceMappingURL=parse-all.d.ts.map