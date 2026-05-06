/**
 * Context Builder Service
 *
 * Builds context for LLM directives by resolving "#" references.
 *
 * Supported references:
 * - #codebase - Project structure and key files
 * - #file.md - Full file content
 * - #file.md#section - Specific section from file
 */
import { type LLMDirective } from "@chimera-lab/core";
/**
 * A reference found in an LLM prompt
 */
export interface PromptReference {
    /** Original reference text (e.g., "#README.md") */
    raw: string;
    /** Type of reference */
    type: "codebase" | "file" | "section";
    /** File path (if applicable) */
    file?: string;
    /** Section anchor (if applicable) */
    section?: string;
}
/**
 * Resolved context item
 */
export interface ContextItem {
    /** Reference that was resolved */
    reference: PromptReference;
    /** Whether resolution was successful */
    success: boolean;
    /** Resolved content */
    content?: string;
    /** Error message (if failed) */
    error?: string;
}
/**
 * Full LLM context
 */
export interface LLMContext {
    /** Original directive */
    directive: LLMDirective;
    /** Original prompt text */
    prompt: string;
    /** Parsed references from prompt */
    references: PromptReference[];
    /** Resolved context items */
    context: ContextItem[];
    /** Combined context as single string */
    combinedContext: string;
}
/**
 * Context Builder
 *
 * Parses LLM prompts for references and resolves them to content.
 */
export declare class ContextBuilder {
    private readonly repoRoot;
    private readonly parser;
    constructor(repoRoot: string);
    /**
     * Build codebase context only (project structure + key files).
     * Returns the combined context string for use in batch prompts.
     */
    buildCodebaseContext(): string;
    /**
     * Build context for an LLM directive
     */
    buildContext(directive: LLMDirective): LLMContext;
    /**
     * Parse references from prompt text
     */
    parseReferences(prompt: string): PromptReference[];
    /**
     * Resolve a single reference
     */
    resolveReference(reference: PromptReference): ContextItem;
    /**
     * Resolve #codebase reference
     */
    private resolveCodebase;
    /**
     * Resolve #file reference
     */
    private resolveFile;
    /**
     * Resolve #file#section reference
     */
    private resolveSection;
    /**
     * Build project structure tree
     */
    private buildProjectStructure;
    /**
     * Walk directory recursively
     */
    private walkDir;
    /**
     * Get key file contents (README, package.json, etc.)
     */
    private getKeyFileContents;
    /**
     * Extract section from markdown
     */
    private extractSection;
    /**
     * Combine all context items into single string
     */
    private combineContext;
}
/**
 * Create Context builder for a repository
 */
export declare function createContextBuilder(repoRoot: string): ContextBuilder;
//# sourceMappingURL=context-builder.d.ts.map