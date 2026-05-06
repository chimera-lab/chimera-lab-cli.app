/**
 * Template Directives Parser
 *
 * Parse and handle special comment directives in markdown files:
 * - fragment: Include content from another repository
 * - llm: AI-generated content placeholder
 * - ignore: Disable specific validation rules
 *
 * @example
 * <!-- fragment<github@chimera-lab/repo/blob/main/README.md#section> -->
 * <!-- llm<Generate a simple overview based on #codebase> -->
 * <!-- ignore<header-emoji> -->
 * Section content here
 * <!-- end-ignore -->
 */
import type Token from "markdown-it/lib/token.mjs";
/**
 * Directive types
 */
export type DirectiveType = "fragment" | "llm" | "ignore" | "end-ignore";
/**
 * Base directive interface
 */
export interface BaseDirective {
    /** Directive type */
    type: DirectiveType;
    /** Line number in source file */
    line: number;
    /** Raw directive text */
    raw: string;
}
/**
 * Fragment directive - include content from another source
 *
 * Format: github@owner/repo/blob/branch/path#anchor
 */
export interface FragmentDirective extends BaseDirective {
    type: "fragment";
    /** Source provider (github, local) */
    provider: "github" | "local";
    /** Repository owner (for github) */
    owner?: string;
    /** Repository name (for github) */
    repo?: string;
    /** Branch name */
    branch?: string;
    /** File path */
    path: string;
    /** Section anchor (optional) */
    anchor?: string;
}
/**
 * LLM directive - AI-generated content placeholder
 */
export interface LlmDirective extends BaseDirective {
    type: "llm";
    /** Prompt for AI generation */
    prompt: string;
    /** Optional context references (#codebase, #file:path, etc.) */
    contextRefs: string[];
}
/**
 * Ignore directive - disable specific rules
 */
export interface IgnoreDirective extends BaseDirective {
    type: "ignore";
    /** Rules to ignore (empty = all rules) */
    rules: string[];
}
/**
 * End-ignore directive - end an ignore block
 */
export interface EndIgnoreDirective extends BaseDirective {
    type: "end-ignore";
}
/**
 * Union type for all directives
 */
export type Directive = FragmentDirective | LlmDirective | IgnoreDirective | EndIgnoreDirective;
/**
 * Ignore range in document
 */
export interface IgnoreRange {
    /** Start line (1-indexed) */
    startLine: number;
    /** End line (1-indexed), undefined = to end of file */
    endLine?: number;
    /** Rules to ignore */
    rules: string[];
}
/**
 * Parse a single directive string
 */
export declare function parseDirective(match: RegExpExecArray, line: number): Directive | null;
/**
 * Extract all directives from markdown content
 */
export declare function extractDirectives(content: string): Directive[];
/**
 * Extract directives from markdown-it tokens
 */
export declare function extractDirectivesFromTokens(tokens: Token[]): Directive[];
/**
 * Calculate ignore ranges from directives
 */
export declare function calculateIgnoreRanges(directives: Directive[]): IgnoreRange[];
/**
 * Check if a line should be ignored for a specific rule
 */
export declare function isLineIgnored(line: number, ruleName: string, ranges: IgnoreRange[]): boolean;
/**
 * Get all fragments from content
 */
export declare function getFragments(content: string): FragmentDirective[];
/**
 * Get all LLM directives from content
 */
export declare function getLlmDirectives(content: string): LlmDirective[];
/**
 * Generate GitHub raw URL for fragment
 */
export declare function getFragmentUrl(fragment: FragmentDirective): string | null;
/**
 * Generate fragment placeholder for rendering
 */
export declare function renderFragmentPlaceholder(fragment: FragmentDirective): string;
/**
 * Render LLM placeholder
 */
export declare function renderLlmPlaceholder(llm: LlmDirective): string;
//# sourceMappingURL=directives.d.ts.map