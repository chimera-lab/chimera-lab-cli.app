/**
 * Document Processor
 *
 * Single-pass document processing through validation rules.
 */

import { readFileSync } from "node:fs";
import {
  getASTParser,
  resolveRepoTypePolicy,
  type ParsedDocument,
  type DocumentValidationResult,
  type BatchValidationResult,
  type RepoTypePolicy,
} from "@chimera-lab/core";
import type { DocumentRule, DocumentContext } from "./base.js";
import { getIgnoreState, isIgnored } from "./directives.js";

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
export class DocumentProcessor {
  private readonly rules: DocumentRule[];
  private readonly options: ProcessorOptions;
  private readonly parser = getASTParser();

  constructor(rules: DocumentRule[], options: ProcessorOptions) {
    this.rules = rules;
    this.options = options;
  }

  /**
   * Process a single file
   */
  processFile(filePath: string): DocumentValidationResult {
    const content = readFileSync(filePath, "utf-8");
    return this.processContent(content, filePath);
  }

  /**
   * Process content directly (without reading file)
   */
  processContent(content: string, filePath: string): DocumentValidationResult {
    const document = this.parser.parseDocument(content, filePath);
    const ignoreState = getIgnoreState(content);
    return this.processDocument(document, filePath, ignoreState);
  }

  /**
   * Process a parsed document
   */
  processDocument(
    document: ParsedDocument,
    filePath: string,
    ignoreState?: ReturnType<typeof getIgnoreState>
  ): DocumentValidationResult {
    const repoTypeSuffix = this.options.repoType
      ? this.options.repoType.startsWith(".")
        ? this.options.repoType
        : `.${this.options.repoType}`
      : undefined;
    const repoTypePolicy = repoTypeSuffix
      ? resolveRepoTypePolicy(repoTypeSuffix, this.options.policyOverride)
      : undefined;

    const context: DocumentContext = {
      document,
      filePath,
      repoRoot: this.options.repoRoot,
      config: this.options.config ?? {},
      repoType: this.options.repoType,
      repoTypePolicy,
    };

    const allIssues = [];

    // Resolve effective rules for this document (filter by policy)
    const effectiveRules = repoTypePolicy?.disabledRules?.length
      ? this.rules.filter((r) => !repoTypePolicy.disabledRules!.includes(r.name))
      : this.rules;

    for (const rule of effectiveRules) {
      const issues = rule.check(context);

      // Filter out ignored issues
      for (const issue of issues) {
        if (
          ignoreState &&
          issue.line !== undefined &&
          isIgnored(ignoreState, rule.name, issue.line)
        ) {
          continue;
        }
        allIssues.push(issue);
      }
    }

    const errorCount = allIssues.filter((i) => i.severity === "error").length;
    const warningCount = allIssues.filter((i) => i.severity === "warning").length;
    const infoCount = allIssues.filter((i) => i.severity === "info").length;

    return {
      filePath,
      valid: errorCount === 0,
      issues: allIssues,
      errorCount,
      warningCount,
      infoCount,
    };
  }

  /**
   * Process multiple files
   */
  processFiles(filePaths: string[]): BatchValidationResult {
    const results: DocumentValidationResult[] = [];

    for (const filePath of filePaths) {
      try {
        results.push(this.processFile(filePath));
      } catch (error) {
        results.push({
          filePath,
          valid: false,
          issues: [
            {
              rule: "processor",
              severity: "error",
              message: `Failed to process file: ${error instanceof Error ? error.message : String(error)}`,
            },
          ],
          errorCount: 1,
          warningCount: 0,
          infoCount: 0,
        });
      }
    }

    const totalErrors = results.reduce((sum, r) => sum + r.errorCount, 0);
    const totalWarnings = results.reduce((sum, r) => sum + r.warningCount, 0);
    const validDocuments = results.filter((r) => r.valid).length;

    return {
      results,
      totalDocuments: results.length,
      validDocuments,
      invalidDocuments: results.length - validDocuments,
      totalErrors,
      totalWarnings,
    };
  }

  /**
   * Apply fixes to a file
   * @returns Fixed content or null if no fixes applied
   */
  fixFile(filePath: string): string | null {
    const content = readFileSync(filePath, "utf-8");
    return this.fixContent(content, filePath);
  }

  /**
   * Apply fixes to content
   * @returns Fixed content or null if no fixes applied
   */
  fixContent(content: string, filePath: string): string | null {
    const document = this.parser.parseDocument(content, filePath);
    const context: DocumentContext = {
      document,
      filePath,
      repoRoot: this.options.repoRoot,
      config: this.options.config ?? {},
    };

    let fixedContent: string | null = content;
    let anyFixes = false;

    for (const rule of this.rules) {
      if (rule.fix) {
        // Re-parse after each fix to get updated AST
        const currentDoc = this.parser.parseDocument(fixedContent, filePath);
        const currentContext = { ...context, document: currentDoc };

        const fixed = rule.fix(currentContext);
        if (fixed !== null) {
          fixedContent = fixed;
          anyFixes = true;
        }
      }
    }

    return anyFixes ? fixedContent : null;
  }
}
