/**
 * Markdown AST element types
 *
 * These types represent parsed markdown elements extracted from AST.
 */
import { z } from "zod";
/**
 * Header element from markdown AST
 */
export declare const HeaderSchema: z.ZodObject<{
    /** Header text content (without emoji) */
    text: z.ZodString;
    /** Header level (1-6) */
    level: z.ZodNumber;
    /** Line number in source (1-indexed) */
    line: z.ZodNumber;
    /** URL-safe slug */
    slug: z.ZodString;
    /** Emoji shortcode if present (e.g., ":book:") */
    emoji: z.ZodOptional<z.ZodString>;
    /** Raw header text including emoji */
    rawText: z.ZodString;
}, "strip", z.ZodTypeAny, {
    text: string;
    level: number;
    line: number;
    slug: string;
    rawText: string;
    emoji?: string | undefined;
}, {
    text: string;
    level: number;
    line: number;
    slug: string;
    rawText: string;
    emoji?: string | undefined;
}>;
export type Header = z.infer<typeof HeaderSchema>;
/**
 * Code block element from markdown AST
 */
export declare const CodeBlockSchema: z.ZodObject<{
    /** Programming language identifier */
    language: z.ZodOptional<z.ZodString>;
    /** Code content */
    content: z.ZodString;
    /** Start line number (1-indexed) */
    startLine: z.ZodNumber;
    /** End line number (1-indexed) */
    endLine: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    content: string;
    startLine: number;
    endLine: number;
    language?: string | undefined;
}, {
    content: string;
    startLine: number;
    endLine: number;
    language?: string | undefined;
}>;
export type CodeBlock = z.infer<typeof CodeBlockSchema>;
/**
 * Link element from markdown AST
 */
export declare const LinkSchema: z.ZodObject<{
    /** Link target URL or path */
    href: z.ZodString;
    /** Link display text */
    text: z.ZodString;
    /** Line number (1-indexed) */
    line: z.ZodNumber;
    /** Whether link is external (http/https) */
    isExternal: z.ZodBoolean;
    /** Anchor fragment (without #) */
    anchor: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    text: string;
    line: number;
    href: string;
    isExternal: boolean;
    anchor?: string | undefined;
}, {
    text: string;
    line: number;
    href: string;
    isExternal: boolean;
    anchor?: string | undefined;
}>;
export type Link = z.infer<typeof LinkSchema>;
/**
 * List item element from markdown AST
 */
export declare const ListItemSchema: z.ZodObject<{
    /** Item text content */
    content: z.ZodString;
    /** Line number (1-indexed) */
    line: z.ZodNumber;
    /** Nesting level (0 = top level) */
    level: z.ZodNumber;
    /** Whether part of ordered list */
    ordered: z.ZodBoolean;
    /** List marker (e.g., "-", "*", "1.") */
    marker: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    level: number;
    line: number;
    content: string;
    ordered: boolean;
    marker?: string | undefined;
}, {
    level: number;
    line: number;
    content: string;
    ordered: boolean;
    marker?: string | undefined;
}>;
export type ListItem = z.infer<typeof ListItemSchema>;
/**
 * Table row from markdown AST
 */
export declare const TableRowSchema: z.ZodObject<{
    /** Cell contents */
    cells: z.ZodArray<z.ZodString, "many">;
    /** Whether this is a header row */
    isHeader: z.ZodBoolean;
    /** Line number (1-indexed) */
    line: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    line: number;
    cells: string[];
    isHeader: boolean;
}, {
    line: number;
    cells: string[];
    isHeader: boolean;
}>;
export type TableRow = z.infer<typeof TableRowSchema>;
/**
 * Table element from markdown AST
 */
export declare const TableSchema: z.ZodObject<{
    /** Table rows */
    rows: z.ZodArray<z.ZodObject<{
        /** Cell contents */
        cells: z.ZodArray<z.ZodString, "many">;
        /** Whether this is a header row */
        isHeader: z.ZodBoolean;
        /** Line number (1-indexed) */
        line: z.ZodNumber;
    }, "strip", z.ZodTypeAny, {
        line: number;
        cells: string[];
        isHeader: boolean;
    }, {
        line: number;
        cells: string[];
        isHeader: boolean;
    }>, "many">;
    /** Start line number (1-indexed) */
    startLine: z.ZodNumber;
    /** End line number (1-indexed) */
    endLine: z.ZodNumber;
    /** Column alignments */
    alignments: z.ZodOptional<z.ZodArray<z.ZodEnum<["left", "center", "right", "none"]>, "many">>;
}, "strip", z.ZodTypeAny, {
    startLine: number;
    endLine: number;
    rows: {
        line: number;
        cells: string[];
        isHeader: boolean;
    }[];
    alignments?: ("left" | "center" | "right" | "none")[] | undefined;
}, {
    startLine: number;
    endLine: number;
    rows: {
        line: number;
        cells: string[];
        isHeader: boolean;
    }[];
    alignments?: ("left" | "center" | "right" | "none")[] | undefined;
}>;
export type Table = z.infer<typeof TableSchema>;
/**
 * Fully parsed markdown document
 */
export declare const ParsedDocumentSchema: z.ZodObject<{
    /** Document headers */
    headers: z.ZodArray<z.ZodObject<{
        /** Header text content (without emoji) */
        text: z.ZodString;
        /** Header level (1-6) */
        level: z.ZodNumber;
        /** Line number in source (1-indexed) */
        line: z.ZodNumber;
        /** URL-safe slug */
        slug: z.ZodString;
        /** Emoji shortcode if present (e.g., ":book:") */
        emoji: z.ZodOptional<z.ZodString>;
        /** Raw header text including emoji */
        rawText: z.ZodString;
    }, "strip", z.ZodTypeAny, {
        text: string;
        level: number;
        line: number;
        slug: string;
        rawText: string;
        emoji?: string | undefined;
    }, {
        text: string;
        level: number;
        line: number;
        slug: string;
        rawText: string;
        emoji?: string | undefined;
    }>, "many">;
    /** Document code blocks */
    codeBlocks: z.ZodArray<z.ZodObject<{
        /** Programming language identifier */
        language: z.ZodOptional<z.ZodString>;
        /** Code content */
        content: z.ZodString;
        /** Start line number (1-indexed) */
        startLine: z.ZodNumber;
        /** End line number (1-indexed) */
        endLine: z.ZodNumber;
    }, "strip", z.ZodTypeAny, {
        content: string;
        startLine: number;
        endLine: number;
        language?: string | undefined;
    }, {
        content: string;
        startLine: number;
        endLine: number;
        language?: string | undefined;
    }>, "many">;
    /** Document links */
    links: z.ZodArray<z.ZodObject<{
        /** Link target URL or path */
        href: z.ZodString;
        /** Link display text */
        text: z.ZodString;
        /** Line number (1-indexed) */
        line: z.ZodNumber;
        /** Whether link is external (http/https) */
        isExternal: z.ZodBoolean;
        /** Anchor fragment (without #) */
        anchor: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        text: string;
        line: number;
        href: string;
        isExternal: boolean;
        anchor?: string | undefined;
    }, {
        text: string;
        line: number;
        href: string;
        isExternal: boolean;
        anchor?: string | undefined;
    }>, "many">;
    /** Document list items */
    listItems: z.ZodArray<z.ZodObject<{
        /** Item text content */
        content: z.ZodString;
        /** Line number (1-indexed) */
        line: z.ZodNumber;
        /** Nesting level (0 = top level) */
        level: z.ZodNumber;
        /** Whether part of ordered list */
        ordered: z.ZodBoolean;
        /** List marker (e.g., "-", "*", "1.") */
        marker: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        level: number;
        line: number;
        content: string;
        ordered: boolean;
        marker?: string | undefined;
    }, {
        level: number;
        line: number;
        content: string;
        ordered: boolean;
        marker?: string | undefined;
    }>, "many">;
    /** Document tables */
    tables: z.ZodArray<z.ZodObject<{
        /** Table rows */
        rows: z.ZodArray<z.ZodObject<{
            /** Cell contents */
            cells: z.ZodArray<z.ZodString, "many">;
            /** Whether this is a header row */
            isHeader: z.ZodBoolean;
            /** Line number (1-indexed) */
            line: z.ZodNumber;
        }, "strip", z.ZodTypeAny, {
            line: number;
            cells: string[];
            isHeader: boolean;
        }, {
            line: number;
            cells: string[];
            isHeader: boolean;
        }>, "many">;
        /** Start line number (1-indexed) */
        startLine: z.ZodNumber;
        /** End line number (1-indexed) */
        endLine: z.ZodNumber;
        /** Column alignments */
        alignments: z.ZodOptional<z.ZodArray<z.ZodEnum<["left", "center", "right", "none"]>, "many">>;
    }, "strip", z.ZodTypeAny, {
        startLine: number;
        endLine: number;
        rows: {
            line: number;
            cells: string[];
            isHeader: boolean;
        }[];
        alignments?: ("left" | "center" | "right" | "none")[] | undefined;
    }, {
        startLine: number;
        endLine: number;
        rows: {
            line: number;
            cells: string[];
            isHeader: boolean;
        }[];
        alignments?: ("left" | "center" | "right" | "none")[] | undefined;
    }>, "many">;
    /** Raw markdown content */
    content: z.ZodString;
    /** File path (if loaded from file) */
    filePath: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    content: string;
    headers: {
        text: string;
        level: number;
        line: number;
        slug: string;
        rawText: string;
        emoji?: string | undefined;
    }[];
    codeBlocks: {
        content: string;
        startLine: number;
        endLine: number;
        language?: string | undefined;
    }[];
    links: {
        text: string;
        line: number;
        href: string;
        isExternal: boolean;
        anchor?: string | undefined;
    }[];
    listItems: {
        level: number;
        line: number;
        content: string;
        ordered: boolean;
        marker?: string | undefined;
    }[];
    tables: {
        startLine: number;
        endLine: number;
        rows: {
            line: number;
            cells: string[];
            isHeader: boolean;
        }[];
        alignments?: ("left" | "center" | "right" | "none")[] | undefined;
    }[];
    filePath?: string | undefined;
}, {
    content: string;
    headers: {
        text: string;
        level: number;
        line: number;
        slug: string;
        rawText: string;
        emoji?: string | undefined;
    }[];
    codeBlocks: {
        content: string;
        startLine: number;
        endLine: number;
        language?: string | undefined;
    }[];
    links: {
        text: string;
        line: number;
        href: string;
        isExternal: boolean;
        anchor?: string | undefined;
    }[];
    listItems: {
        level: number;
        line: number;
        content: string;
        ordered: boolean;
        marker?: string | undefined;
    }[];
    tables: {
        startLine: number;
        endLine: number;
        rows: {
            line: number;
            cells: string[];
            isHeader: boolean;
        }[];
        alignments?: ("left" | "center" | "right" | "none")[] | undefined;
    }[];
    filePath?: string | undefined;
}>;
export type ParsedDocument = z.infer<typeof ParsedDocumentSchema>;
/**
 * YAML frontmatter extracted from document
 */
export declare const FrontmatterSchema: z.ZodObject<{
    /** Document name/identifier */
    name: z.ZodOptional<z.ZodString>;
    /** Human-readable description */
    description: z.ZodOptional<z.ZodString>;
    /** Associated agent name */
    agent: z.ZodOptional<z.ZodString>;
}, "passthrough", z.ZodTypeAny, z.objectOutputType<{
    /** Document name/identifier */
    name: z.ZodOptional<z.ZodString>;
    /** Human-readable description */
    description: z.ZodOptional<z.ZodString>;
    /** Associated agent name */
    agent: z.ZodOptional<z.ZodString>;
}, z.ZodTypeAny, "passthrough">, z.objectInputType<{
    /** Document name/identifier */
    name: z.ZodOptional<z.ZodString>;
    /** Human-readable description */
    description: z.ZodOptional<z.ZodString>;
    /** Associated agent name */
    agent: z.ZodOptional<z.ZodString>;
}, z.ZodTypeAny, "passthrough">>;
export type Frontmatter = z.infer<typeof FrontmatterSchema>;
//# sourceMappingURL=markdown.d.ts.map