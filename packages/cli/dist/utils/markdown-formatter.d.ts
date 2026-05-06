/**
 * Markdown formatters
 *
 * Clean GFM output for --output md across CLI commands.
 */
/** Produce a GFM pipe table with header separator row. */
export declare function renderMarkdownTable(headers: string[], rows: string[][]): string;
/** Produce an indented tree using markdown-safe characters. */
export declare function renderMarkdownTree(nodes: Array<{
    name: string;
    level: number;
    suffix?: string;
    icon?: string;
}>): string;
/** Produce a bullet or ordered list. */
export declare function renderMarkdownList(items: string[], ordered?: boolean): string;
/** Produce a key-value list. */
export declare function renderMarkdownStats(stats: Record<string, string | number>): string;
/** Produce a detail card as a definition-style block. */
export declare function renderMarkdownCard(fields: Array<{
    label: string;
    value: string;
}>): string;
//# sourceMappingURL=markdown-formatter.d.ts.map