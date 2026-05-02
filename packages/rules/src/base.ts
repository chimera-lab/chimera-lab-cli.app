/**
 * Base types and interfaces for document validation rules
 */

import type { ParsedDocument, Issue, RuleCategory, RepoTypePolicy } from "@chimera-lab/core";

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
  /** Inferred repo type suffix (e.g. ".template", ".app"). Undefined if unknown. */
  repoType?: string;
  /** Resolved effective policy for this repo type. Present when repoType is known. */
  repoTypePolicy?: RepoTypePolicy;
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
 * Constructor type for a document rule.
 * Use this when typing a reference to a rule class (not an instance).
 *
 * @example
 * import type { DocumentRuleClass } from "@chimera-lab/rules";
 * const MyRules: DocumentRuleClass[] = [MyRule, AnotherRule];
 */
export type DocumentRuleClass = new () => DocumentRule;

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
}
