/**
 * Markdown AST Parser
 *
 * Central parser using markdown-it for AST extraction.
 * Replaces regex-based parsing with proper AST traversal.
 */
import type Token from "markdown-it/lib/token.mjs";
import type { Header, CodeBlock, Link, ListItem, Table, ParsedDocument } from "../types/markdown.js";
/**
 * Markdown AST Parser
 *
 * Parses markdown content into a structured AST and extracts
 * specific elements (headers, code blocks, links, etc.).
 */
export declare class MarkdownASTParser {
    private readonly md;
    constructor();
    /**
     * Parse markdown content into tokens
     */
    parse(content: string): Token[];
    /**
     * Parse markdown and extract all elements
     */
    parseDocument(content: string, filePath?: string): ParsedDocument;
    /**
     * Extract all headers from tokens
     */
    extractHeaders(tokens: Token[], lineOffset?: number): Header[];
    /**
     * Extract all code blocks from tokens
     */
    extractCodeBlocks(tokens: Token[], lineOffset?: number): CodeBlock[];
    /**
     * Extract all links from tokens
     */
    extractLinks(tokens: Token[], lineOffset?: number): Link[];
    /**
     * Extract all list items from tokens
     */
    extractListItems(tokens: Token[], lineOffset?: number): ListItem[];
    /**
     * Extract all tables from tokens
     */
    extractTables(tokens: Token[], lineOffset?: number): Table[];
}
/**
 * Get the singleton parser instance
 */
export declare function getASTParser(): MarkdownASTParser;
//# sourceMappingURL=parser.d.ts.map