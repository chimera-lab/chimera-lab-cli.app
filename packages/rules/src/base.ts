/**
 * Base types and interfaces for document validation rules
 */

import type { ParsedDocument, Issue, RuleCategory, IgnoreRange } from "@chimera-lab/core";

/**
 * Context passed to rules during validation
 */
export interface DocumentContext {
  /** Parsed document */
  document: ParsedDocument;
  /** File path being validated */
  filePath: string;
  /** Repository root path */
  repoRoot: string;
  /** Rule configuration */
  config: Record<string, unknown>;
  /** Ignore ranges from directives */
  ignoreRanges?: IgnoreRange[];
}

/**
 * Base interface for document validation rules
 */
export interface DocumentRule {
  /** Rule identifier (unique name) */
  readonly name: string;
  /** Rule description */
  readonly description: string;
  /** Rule category */
  readonly category: RuleCategory;
  /** Default severity */
  readonly defaultSeverity: "error" | "warning" | "info";

  /**
   * Check document for issues
   */
  check(context: DocumentContext): Issue[];

  /**
   * Optional: Fix issues in document
   * @returns Fixed content or null if no fixes applied
   */
  fix?(context: DocumentContext): string | null;
}

/**
 * Rule that operates on multiple documents (batch)
 */
export interface BatchDocumentRule extends DocumentRule {
  /**
   * Check multiple documents together
   */
  checkBatch(contexts: DocumentContext[]): Map<string, Issue[]>;
}

/**
 * Rule implementation helper
 */
export abstract class BaseRule implements DocumentRule {
  abstract readonly name: string;
  abstract readonly description: string;
  abstract readonly category: RuleCategory;
  abstract readonly defaultSeverity: "error" | "warning" | "info";

  abstract check(context: DocumentContext): Issue[];

  /**
   * Create an issue with this rule's name
   */
  protected createIssue(
    message: string,
    line?: number,
    options?: Partial<Issue>
  ): Issue {
    return {
      rule: this.name,
      severity: options?.severity ?? this.defaultSeverity,
      message,
      line,
      ...options,
    };
  }

  /**
   * Check if a line is ignored for this rule
   */
  protected isLineIgnored(line: number, context: DocumentContext): boolean {
    if (!context.ignoreRanges) return false;
    
    for (const range of context.ignoreRanges) {
      const inRange =
        line >= range.startLine &&
        (range.endLine === undefined || line <= range.endLine);
      
      if (inRange) {
        // Empty rules array means ignore all rules
        if (range.rules.length === 0 || range.rules.includes(this.name)) {
          return true;
        }
      }
    }
    
    return false;
  }
}
