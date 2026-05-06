/**
 * Layout Directive Parser
 *
 * Recursive-descent parser for the nested layout directive syntax.
 * Produces a typed AST (see `ast.ts`) from raw markdown string content.
 *
 * Only `<list>`, `<table>`, `<data>`, and inner `<cmr>` nodes are parsed
 * recursively.  Legacy flat directives (`<var>`, `<llm>`, …) are left
 * untouched by this parser.
 *
 * Parser is non-destructive: it records `SourceRange` offsets so the
 * resolver can perform precise string replacement without re-scanning.
 */
import type { LayoutDirectiveNode, CodeNode, LinkNode } from "./ast.js";
export declare class DirectiveParseError extends Error {
    /** 1-based line number in the source string where the error occurred */
    readonly line: number;
    /** 0-based character offset in the source string */
    readonly offset: number;
    constructor(message: string, 
    /** 1-based line number in the source string where the error occurred */
    line: number, 
    /** 0-based character offset in the source string */
    offset: number);
}
/**
 * Parse all top-level layout directives (`<list>` and `<table>`) in the
 * source string.  Nested `<data>` and `<cmr>` blocks are parsed recursively.
 *
 * @throws {DirectiveParseError} on mismatched or unclosed tags.
 */
export declare function parseLayoutDirectives(src: string): LayoutDirectiveNode[];
/**
 * Parse all top-level `<code lang="...">` directives in the source string.
 * Nested `<data>` and `<var>` blocks are parsed recursively.
 *
 * @throws {DirectiveParseError} on missing `lang` attribute, missing fenced
 *   code block, or unclosed tags.
 */
export declare function parseCodeDirectives(src: string): CodeNode[];
/**
 * Parse all top-level `<link>` directives in the source string.
 * Each `<link>` is a flat (non-nesting) directive with attributes:
 *   link  – var key whose resolved value becomes the URL target (required)
 *   type  – URL scheme prefix, e.g. "mailto", "https", "http", "tel" (optional)
 *   text  – display text or var key (optional)
 *   icon  – emoji/icon prefix for the display text (optional)
 */
export declare function parseLinkDirectives(src: string): LinkNode[];
//# sourceMappingURL=parser.d.ts.map