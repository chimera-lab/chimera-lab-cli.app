/**
 * Markdown AST Parser
 *
 * Central parser using markdown-it for AST extraction.
 * Replaces regex-based parsing with proper AST traversal.
 */

import MarkdownIt from "markdown-it";
import type Token from "markdown-it/lib/token.mjs";
import type {
  Header,
  CodeBlock,
  Link,
  ListItem,
  Table,
  TableRow,
  ParsedDocument,
} from "../types/markdown.js";
import { slugify } from "../utils/slugify.js";
import { extractEmoji } from "../utils/emoji.js";

/**
 * Markdown AST Parser
 *
 * Parses markdown content into a structured AST and extracts
 * specific elements (headers, code blocks, links, etc.).
 */
export class MarkdownASTParser {
  private readonly md: MarkdownIt;

  constructor() {
    this.md = new MarkdownIt({
      html: true,
      linkify: true,
    });
  }

  /**
   * Parse markdown content into tokens
   */
  parse(content: string): Token[] {
    return this.md.parse(content, {});
  }

  /**
   * Parse markdown and extract all elements
   */
  parseDocument(content: string, filePath?: string): ParsedDocument {
    const tokens = this.parse(content);

    return {
      headers: this.extractHeaders(tokens),
      codeBlocks: this.extractCodeBlocks(tokens),
      links: this.extractLinks(tokens),
      listItems: this.extractListItems(tokens),
      tables: this.extractTables(tokens),
      content,
      filePath,
    };
  }

  /**
   * Extract all headers from tokens
   */
  extractHeaders(tokens: Token[]): Header[] {
    const headers: Header[] = [];

    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i];
      if (token?.type === "heading_open") {
        const level = parseInt(token.tag.slice(1), 10);
        const line = token.map?.[0] ? token.map[0] + 1 : 1;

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
  extractCodeBlocks(tokens: Token[]): CodeBlock[] {
    const codeBlocks: CodeBlock[] = [];

    for (const token of tokens) {
      if (token.type === "fence" || token.type === "code_block") {
        const startLine = token.map?.[0] ? token.map[0] + 1 : 1;
        const endLine = token.map?.[1] ? token.map[1] : startLine;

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
  extractLinks(tokens: Token[]): Link[] {
    const links: Link[] = [];

    const processTokens = (tokenList: Token[], parentLine?: number): void => {
      for (let i = 0; i < tokenList.length; i++) {
        const token = tokenList[i];
        if (!token) continue;

        if (token.type === "link_open") {
          const href = token.attrGet("href") ?? "";
          const line = parentLine ?? (token.map?.[0] ? token.map[0] + 1 : 1);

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
          const line = token.map?.[0] ? token.map[0] + 1 : parentLine;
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
  extractListItems(tokens: Token[]): ListItem[] {
    const listItems: ListItem[] = [];
    let currentLevel = 0;
    let orderedStack: boolean[] = [];

    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i];
      if (!token) continue;

      if (token.type === "bullet_list_open") {
        orderedStack.push(false);
        currentLevel++;
      } else if (token.type === "ordered_list_open") {
        orderedStack.push(true);
        currentLevel++;
      } else if (token.type === "bullet_list_close" || token.type === "ordered_list_close") {
        orderedStack.pop();
        currentLevel = Math.max(0, currentLevel - 1);
      } else if (token.type === "list_item_open") {
        const line = token.map?.[0] ? token.map[0] + 1 : 1;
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
          if (nextToken?.type === "list_item_close") break;
        }
      }
    }

    return listItems;
  }

  /**
   * Extract all tables from tokens
   */
  extractTables(tokens: Token[]): Table[] {
    const tables: Table[] = [];
    let currentTable: { rows: TableRow[]; startLine: number; alignments?: string[] } | null = null;
    let inHeader = false;

    for (const token of tokens) {
      if (token.type === "table_open") {
        currentTable = {
          rows: [],
          startLine: token.map?.[0] ? token.map[0] + 1 : 1,
        };
      } else if (token.type === "table_close" && currentTable) {
        tables.push({
          rows: currentTable.rows,
          startLine: currentTable.startLine,
          endLine: token.map?.[1] ?? currentTable.startLine,
          alignments: currentTable.alignments as Array<"left" | "center" | "right" | "none">,
        });
        currentTable = null;
      } else if (token.type === "thead_open") {
        inHeader = true;
      } else if (token.type === "thead_close") {
        inHeader = false;
      } else if (token.type === "tr_open" && currentTable) {
        const line = token.map?.[0] ? token.map[0] + 1 : 1;
        currentTable.rows.push({
          cells: [],
          isHeader: inHeader,
          line,
        });
      } else if (token.type === "inline" && currentTable && currentTable.rows.length > 0) {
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
let parserInstance: MarkdownASTParser | null = null;

/**
 * Get the singleton parser instance
 */
export function getASTParser(): MarkdownASTParser {
  if (!parserInstance) {
    parserInstance = new MarkdownASTParser();
  }
  return parserInstance;
}
