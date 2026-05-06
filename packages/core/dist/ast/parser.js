/**
 * Markdown AST Parser
 *
 * Central parser using markdown-it for AST extraction.
 * Replaces regex-based parsing with proper AST traversal.
 */
import MarkdownIt from "markdown-it";
import { slugify } from "../utils/slugify.js";
import { extractEmoji } from "../utils/emoji.js";
import { parseFrontmatter } from "./frontmatter.js";
/**
 * Markdown AST Parser
 *
 * Parses markdown content into a structured AST and extracts
 * specific elements (headers, code blocks, links, etc.).
 */
export class MarkdownASTParser {
    md;
    constructor() {
        this.md = new MarkdownIt({
            html: true,
            linkify: true,
        });
    }
    /**
     * Parse markdown content into tokens
     */
    parse(content) {
        return this.md.parse(content, {});
    }
    /**
     * Parse markdown and extract all elements
     */
    parseDocument(content, filePath) {
        const { content: markdownContent, contentStartLine } = parseFrontmatter(content);
        const lineOffset = Math.max(0, contentStartLine - 1);
        const tokens = this.parse(markdownContent);
        return {
            headers: this.extractHeaders(tokens, lineOffset),
            codeBlocks: this.extractCodeBlocks(tokens, lineOffset),
            links: this.extractLinks(tokens, lineOffset),
            listItems: this.extractListItems(tokens, lineOffset),
            tables: this.extractTables(tokens, lineOffset),
            content,
            filePath,
        };
    }
    /**
     * Extract all headers from tokens
     */
    extractHeaders(tokens, lineOffset = 0) {
        const headers = [];
        for (let i = 0; i < tokens.length; i++) {
            const token = tokens[i];
            if (token?.type === "heading_open") {
                const level = parseInt(token.tag.slice(1), 10);
                const tokenLine = token.map?.[0];
                const line = typeof tokenLine === "number" ? tokenLine + 1 + lineOffset : 1 + lineOffset;
                // Get inline content from next token
                const inlineToken = tokens[i + 1];
                if (inlineToken?.type === "inline" && inlineToken.content) {
                    const rawText = inlineToken.content;
                    const { text, emoji } = extractEmoji(rawText);
                    headers.push({
                        text,
                        level,
                        line,
                        slug: slugify(text),
                        emoji,
                        rawText,
                    });
                }
            }
        }
        return headers;
    }
    /**
     * Extract all code blocks from tokens
     */
    extractCodeBlocks(tokens, lineOffset = 0) {
        const codeBlocks = [];
        for (const token of tokens) {
            if (token.type === "fence" || token.type === "code_block") {
                const tokenStart = token.map?.[0];
                const tokenEnd = token.map?.[1];
                const startLine = typeof tokenStart === "number" ? tokenStart + 1 + lineOffset : 1 + lineOffset;
                const endLine = typeof tokenEnd === "number" ? tokenEnd + lineOffset : startLine;
                codeBlocks.push({
                    language: token.info?.trim() || undefined,
                    content: token.content,
                    startLine,
                    endLine,
                });
            }
        }
        return codeBlocks;
    }
    /**
     * Extract all links from tokens
     */
    extractLinks(tokens, lineOffset = 0) {
        const links = [];
        const processTokens = (tokenList, parentLine) => {
            for (let i = 0; i < tokenList.length; i++) {
                const token = tokenList[i];
                if (!token)
                    continue;
                if (token.type === "link_open") {
                    const href = token.attrGet("href") ?? "";
                    const tokenLine = token.map?.[0];
                    const line = parentLine ??
                        (typeof tokenLine === "number" ? tokenLine + 1 + lineOffset : 1 + lineOffset);
                    // Get link text from next inline token
                    const textToken = tokenList[i + 1];
                    const text = textToken?.content ?? "";
                    const isExternal = href.startsWith("http://") || href.startsWith("https://");
                    const anchorMatch = href.match(/#(.+)$/);
                    links.push({
                        href,
                        text,
                        line,
                        isExternal,
                        anchor: anchorMatch?.[1],
                    });
                }
                // Recurse into children
                if (token.children) {
                    const tokenLine = token.map?.[0];
                    const line = typeof tokenLine === "number" ? tokenLine + 1 + lineOffset : parentLine;
                    processTokens(token.children, line);
                }
            }
        };
        processTokens(tokens);
        return links;
    }
    /**
     * Extract all list items from tokens
     */
    extractListItems(tokens, lineOffset = 0) {
        const listItems = [];
        let currentLevel = 0;
        let orderedStack = [];
        for (let i = 0; i < tokens.length; i++) {
            const token = tokens[i];
            if (!token)
                continue;
            if (token.type === "bullet_list_open") {
                orderedStack.push(false);
                currentLevel++;
            }
            else if (token.type === "ordered_list_open") {
                orderedStack.push(true);
                currentLevel++;
            }
            else if (token.type === "bullet_list_close" || token.type === "ordered_list_close") {
                orderedStack.pop();
                currentLevel = Math.max(0, currentLevel - 1);
            }
            else if (token.type === "list_item_open") {
                const tokenLine = token.map?.[0];
                const line = typeof tokenLine === "number" ? tokenLine + 1 + lineOffset : 1 + lineOffset;
                const ordered = orderedStack[orderedStack.length - 1] ?? false;
                // Find inline content
                for (let j = i + 1; j < tokens.length; j++) {
                    const nextToken = tokens[j];
                    if (nextToken?.type === "inline") {
                        listItems.push({
                            content: nextToken.content,
                            line,
                            level: currentLevel - 1,
                            ordered,
                            marker: ordered ? `${listItems.filter((li) => li.ordered).length + 1}.` : "-",
                        });
                        break;
                    }
                    if (nextToken?.type === "list_item_close")
                        break;
                }
            }
        }
        return listItems;
    }
    /**
     * Extract all tables from tokens
     */
    extractTables(tokens, lineOffset = 0) {
        const tables = [];
        let currentTable = null;
        let inHeader = false;
        for (const token of tokens) {
            if (token.type === "table_open") {
                currentTable = {
                    rows: [],
                    startLine: typeof token.map?.[0] === "number"
                        ? token.map[0] + 1 + lineOffset
                        : 1 + lineOffset,
                };
            }
            else if (token.type === "table_close" && currentTable) {
                tables.push({
                    rows: currentTable.rows,
                    startLine: currentTable.startLine,
                    endLine: typeof token.map?.[1] === "number"
                        ? token.map[1] + lineOffset
                        : currentTable.startLine,
                    alignments: currentTable.alignments,
                });
                currentTable = null;
            }
            else if (token.type === "thead_open") {
                inHeader = true;
            }
            else if (token.type === "thead_close") {
                inHeader = false;
            }
            else if (token.type === "tr_open" && currentTable) {
                const tokenLine = token.map?.[0];
                const line = typeof tokenLine === "number" ? tokenLine + 1 + lineOffset : 1 + lineOffset;
                currentTable.rows.push({
                    cells: [],
                    isHeader: inHeader,
                    line,
                });
            }
            else if (token.type === "inline" && currentTable && currentTable.rows.length > 0) {
                const lastRow = currentTable.rows[currentTable.rows.length - 1];
                if (lastRow) {
                    lastRow.cells.push(token.content);
                }
            }
        }
        return tables;
    }
}
/**
 * Singleton parser instance
 */
let parserInstance = null;
/**
 * Get the singleton parser instance
 */
export function getASTParser() {
    if (!parserInstance) {
        parserInstance = new MarkdownASTParser();
    }
    return parserInstance;
}
//# sourceMappingURL=parser.js.map