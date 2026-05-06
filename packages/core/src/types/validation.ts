/**
 * Validation types for document and configuration checks
 */

import { z } from "zod";

/**
 * Severity levels for validation messages
 */
export const ValidationSeveritySchema = z.enum(["error", "warning", "info"]);
export type ValidationSeverity = z.infer<typeof ValidationSeveritySchema>;

/**
 * Single validation issue
 */
export const IssueSchema = z.object({
  /** Rule that produced this issue */
  rule: z.string(),
  /** Severity level */
  severity: ValidationSeveritySchema,
  /** Human-readable message */
  message: z.string(),
  /** Line number (1-indexed) if applicable */
  line: z.number().int().min(1).optional(),
  /** Column number (1-indexed) if applicable */
  column: z.number().int().min(1).optional(),
  /** Suggested fix if available */
  fix: z.string().optional(),
  /** Additional context data */
  context: z.record(z.unknown()).optional(),
});

export type Issue = z.infer<typeof IssueSchema>;

/**
 * Result of validating a single document
 */
export const DocumentValidationResultSchema = z.object({
  /** File path that was validated */
  filePath: z.string(),
  /** Whether validation passed (no errors) */
  valid: z.boolean(),
  /** All issues found */
  issues: z.array(IssueSchema),
  /** Error count */
  errorCount: z.number().int().min(0),
  /** Warning count */
  warningCount: z.number().int().min(0),
  /** Info count */
  infoCount: z.number().int().min(0),
});

export type DocumentValidationResult = z.infer<typeof DocumentValidationResultSchema>;

/**
 * Result of validating multiple documents
 */
export const BatchValidationResultSchema = z.object({
  /** Individual document results */
  results: z.array(DocumentValidationResultSchema),
  /** Total documents validated */
  totalDocuments: z.number().int().min(0),
  /** Documents that passed (no errors) */
  validDocuments: z.number().int().min(0),
  /** Documents with errors */
  invalidDocuments: z.number().int().min(0),
  /** Total error count */
  totalErrors: z.number().int().min(0),
  /** Total warning count */
  totalWarnings: z.number().int().min(0),
});

export type BatchValidationResult = z.infer<typeof BatchValidationResultSchema>;

/**
 * Rule result from a single rule execution
 */
export const RuleResultSchema = z.object({
  /** Rule identifier */
  rule: z.string(),
  /** Issues found by this rule */
  issues: z.array(IssueSchema),
  /** Execution time in milliseconds */
  executionTimeMs: z.number().optional(),
});

export type RuleResult = z.infer<typeof RuleResultSchema>;

/**
 * Rule category for grouping related rules
 */
export const RuleCategorySchema = z.enum([
  "structure",
  "formatting",
  "links",
  "headers",
  "content",
  "metadata",
  "template",
]);

export type RuleCategory = z.infer<typeof RuleCategorySchema>;
