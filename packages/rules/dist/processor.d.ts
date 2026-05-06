/**
 * Document Processor
 *
 * Single-pass document processing through validation rules.
 */
import { type ParsedDocument, type DocumentValidationResult, type BatchValidationResult, type RepoTypePolicy } from "@chimera-lab/core";
import type { DocumentRule } from "./base.js";
import { getIgnoreState } from "./directives.js";
/**
 * Document processor options
 */
export interface ProcessorOptions {
    /** Repository root path */
    repoRoot: string;
    /** Rule configuration */
    config?: Record<string, unknown>;
    /** Whether to apply fixes */
    fix?: boolean;
    /** Repo type suffix for this processing run, e.g. ".template" */
    repoType?: string;
    /** Resolved policy overrides (from AppRegistry, passed by CLI command) */
    policyOverride?: Partial<RepoTypePolicy>;
}
/**
 * Document Processor
 *
 * Orchestrates validation of documents through rules.
 */
export declare class DocumentProcessor {
    private readonly rules;
    private readonly options;
    private readonly parser;
    constructor(rules: DocumentRule[], options: ProcessorOptions);
    /**
     * Process a single file
     */
    processFile(filePath: string): DocumentValidationResult;
    /**
     * Process content directly (without reading file)
     */
    processContent(content: string, filePath: string): DocumentValidationResult;
    /**
     * Process a parsed document
     */
    processDocument(document: ParsedDocument, filePath: string, ignoreState?: ReturnType<typeof getIgnoreState>): DocumentValidationResult;
    /**
     * Process multiple files
     */
    processFiles(filePaths: string[]): BatchValidationResult;
    /**
     * Apply fixes to a file
     * @returns Fixed content or null if no fixes applied
     */
    fixFile(filePath: string): string | null;
    /**
     * Apply fixes to content
     * @returns Fixed content or null if no fixes applied
     */
    fixContent(content: string, filePath: string): string | null;
}
//# sourceMappingURL=processor.d.ts.map