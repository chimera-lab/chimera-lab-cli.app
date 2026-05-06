/**
 * Markdown renderer
 *
 * Terminal-styled markdown rendering using markdown-it AST and chalk.
 */
export interface RenderOptions {
    /** Terminal width (defaults to process.stdout.columns ?? 80) */
    width?: number;
    /** Whether to highlight chimera-lab directives */
    showDirectives?: boolean;
    /** Color overrides keyed by element name — values are chalk method chains (e.g. "bold.cyan") */
    colors?: Record<string, string>;
}
/** Render markdown content as chalk-styled terminal output. */
export declare function renderMarkdownToTerminal(markdown: string, options?: RenderOptions): string;
//# sourceMappingURL=markdown-renderer.d.ts.map