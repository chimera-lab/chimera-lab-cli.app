/**
 * Markdown AST element types
 *
 * These types represent parsed markdown elements extracted from AST.
 */

import { z } from "zod";

/**
 * Header element from markdown AST
 */
export const HeaderSchema = z.object({
  /** Header text content (without emoji) */
  text: z.string(),
  /** Header level (1-6) */
  level: z.number().int().min(1).max(6),
  /** Line number in source (1-indexed) */
  line: z.number().int().min(1),
  /** URL-safe slug */
  slug: z.string(),
  /** Emoji shortcode if present (e.g., ":book:") */
  emoji: z.string().optional(),
  /** Raw header text including emoji */
  rawText: z.string(),
});

export type Header = z.infer<typeof HeaderSchema>;

/**
 * Code block element from markdown AST
 */
export const CodeBlockSchema = z.object({
  /** Programming language identifier */
  language: z.string().optional(),
  /** Code content */
  content: z.string(),
  /** Start line number (1-indexed) */
  startLine: z.number().int().min(1),
  /** End line number (1-indexed) */
  endLine: z.number().int().min(1),
});

export type CodeBlock = z.infer<typeof CodeBlockSchema>;

/**
 * Link element from markdown AST
 */
export const LinkSchema = z.object({
  /** Link target URL or path */
  href: z.string(),
  /** Link display text */
  text: z.string(),
  /** Line number (1-indexed) */
  line: z.number().int().min(1),
  /** Whether link is external (http/https) */
  isExternal: z.boolean(),
  /** Anchor fragment (without #) */
  anchor: z.string().optional(),
});

export type Link = z.infer<typeof LinkSchema>;

/**
 * List item element from markdown AST
 */
export const ListItemSchema = z.object({
  /** Item text content */
  content: z.string(),
  /** Line number (1-indexed) */
  line: z.number().int().min(1),
  /** Nesting level (0 = top level) */
  level: z.number().int().min(0),
  /** Whether part of ordered list */
  ordered: z.boolean(),
  /** List marker (e.g., "-", "*", "1.") */
  marker: z.string().optional(),
});

export type ListItem = z.infer<typeof ListItemSchema>;

/**
 * Table row from markdown AST
 */
export const TableRowSchema = z.object({
  /** Cell contents */
  cells: z.array(z.string()),
  /** Whether this is a header row */
  isHeader: z.boolean(),
  /** Line number (1-indexed) */
  line: z.number().int().min(1),
});

export type TableRow = z.infer<typeof TableRowSchema>;

/**
 * Table element from markdown AST
 */
export const TableSchema = z.object({
  /** Table rows */
  rows: z.array(TableRowSchema),
  /** Start line number (1-indexed) */
  startLine: z.number().int().min(1),
  /** End line number (1-indexed) */
  endLine: z.number().int().min(1),
  /** Column alignments */
  alignments: z.array(z.enum(["left", "center", "right", "none"])).optional(),
});

export type Table = z.infer<typeof TableSchema>;

/**
 * Fully parsed markdown document
 */
export const ParsedDocumentSchema = z.object({
  /** Document headers */
  headers: z.array(HeaderSchema),
  /** Document code blocks */
  codeBlocks: z.array(CodeBlockSchema),
  /** Document links */
  links: z.array(LinkSchema),
  /** Document list items */
  listItems: z.array(ListItemSchema),
  /** Document tables */
  tables: z.array(TableSchema),
  /** Raw markdown content */
  content: z.string(),
  /** File path (if loaded from file) */
  filePath: z.string().optional(),
});

export type ParsedDocument = z.infer<typeof ParsedDocumentSchema>;

/**
 * YAML frontmatter extracted from document
 */
export const FrontmatterSchema = z
  .object({
    /** Document name/identifier */
    name: z.string().optional(),
    /** Human-readable description */
    description: z.string().optional(),
    /** Associated agent name */
    agent: z.string().optional(),
    /** Additional metadata (catch-all) */
  })
  .passthrough();

export type Frontmatter = z.infer<typeof FrontmatterSchema>;
