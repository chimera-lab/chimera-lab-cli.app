/**
 * Validation types for document and configuration checks
 */
import { z } from "zod";
/**
 * Severity levels for validation messages
 */
export declare const ValidationSeveritySchema: z.ZodEnum<["error", "warning", "info"]>;
export type ValidationSeverity = z.infer<typeof ValidationSeveritySchema>;
/**
 * Single validation issue
 */
export declare const IssueSchema: z.ZodObject<{
    /** Rule that produced this issue */
    rule: z.ZodString;
    /** Severity level */
    severity: z.ZodEnum<["error", "warning", "info"]>;
    /** Human-readable message */
    message: z.ZodString;
    /** Line number (1-indexed) if applicable */
    line: z.ZodOptional<z.ZodNumber>;
    /** Column number (1-indexed) if applicable */
    column: z.ZodOptional<z.ZodNumber>;
    /** Suggested fix if available */
    fix: z.ZodOptional<z.ZodString>;
    /** Additional context data */
    context: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
}, "strip", z.ZodTypeAny, {
    message: string;
    rule: string;
    severity: "error" | "warning" | "info";
    line?: number | undefined;
    column?: number | undefined;
    fix?: string | undefined;
    context?: Record<string, unknown> | undefined;
}, {
    message: string;
    rule: string;
    severity: "error" | "warning" | "info";
    line?: number | undefined;
    column?: number | undefined;
    fix?: string | undefined;
    context?: Record<string, unknown> | undefined;
}>;
export type Issue = z.infer<typeof IssueSchema>;
/**
 * Result of validating a single document
 */
export declare const DocumentValidationResultSchema: z.ZodObject<{
    /** File path that was validated */
    filePath: z.ZodString;
    /** Whether validation passed (no errors) */
    valid: z.ZodBoolean;
    /** All issues found */
    issues: z.ZodArray<z.ZodObject<{
        /** Rule that produced this issue */
        rule: z.ZodString;
        /** Severity level */
        severity: z.ZodEnum<["error", "warning", "info"]>;
        /** Human-readable message */
        message: z.ZodString;
        /** Line number (1-indexed) if applicable */
        line: z.ZodOptional<z.ZodNumber>;
        /** Column number (1-indexed) if applicable */
        column: z.ZodOptional<z.ZodNumber>;
        /** Suggested fix if available */
        fix: z.ZodOptional<z.ZodString>;
        /** Additional context data */
        context: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }, {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }>, "many">;
    /** Error count */
    errorCount: z.ZodNumber;
    /** Warning count */
    warningCount: z.ZodNumber;
    /** Info count */
    infoCount: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    issues: {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }[];
    valid: boolean;
    filePath: string;
    errorCount: number;
    warningCount: number;
    infoCount: number;
}, {
    issues: {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }[];
    valid: boolean;
    filePath: string;
    errorCount: number;
    warningCount: number;
    infoCount: number;
}>;
export type DocumentValidationResult = z.infer<typeof DocumentValidationResultSchema>;
/**
 * Result of validating multiple documents
 */
export declare const BatchValidationResultSchema: z.ZodObject<{
    /** Individual document results */
    results: z.ZodArray<z.ZodObject<{
        /** File path that was validated */
        filePath: z.ZodString;
        /** Whether validation passed (no errors) */
        valid: z.ZodBoolean;
        /** All issues found */
        issues: z.ZodArray<z.ZodObject<{
            /** Rule that produced this issue */
            rule: z.ZodString;
            /** Severity level */
            severity: z.ZodEnum<["error", "warning", "info"]>;
            /** Human-readable message */
            message: z.ZodString;
            /** Line number (1-indexed) if applicable */
            line: z.ZodOptional<z.ZodNumber>;
            /** Column number (1-indexed) if applicable */
            column: z.ZodOptional<z.ZodNumber>;
            /** Suggested fix if available */
            fix: z.ZodOptional<z.ZodString>;
            /** Additional context data */
            context: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
        }, "strip", z.ZodTypeAny, {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }, {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }>, "many">;
        /** Error count */
        errorCount: z.ZodNumber;
        /** Warning count */
        warningCount: z.ZodNumber;
        /** Info count */
        infoCount: z.ZodNumber;
    }, "strip", z.ZodTypeAny, {
        issues: {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }[];
        valid: boolean;
        filePath: string;
        errorCount: number;
        warningCount: number;
        infoCount: number;
    }, {
        issues: {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }[];
        valid: boolean;
        filePath: string;
        errorCount: number;
        warningCount: number;
        infoCount: number;
    }>, "many">;
    /** Total documents validated */
    totalDocuments: z.ZodNumber;
    /** Documents that passed (no errors) */
    validDocuments: z.ZodNumber;
    /** Documents with errors */
    invalidDocuments: z.ZodNumber;
    /** Total error count */
    totalErrors: z.ZodNumber;
    /** Total warning count */
    totalWarnings: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    results: {
        issues: {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }[];
        valid: boolean;
        filePath: string;
        errorCount: number;
        warningCount: number;
        infoCount: number;
    }[];
    totalDocuments: number;
    validDocuments: number;
    invalidDocuments: number;
    totalErrors: number;
    totalWarnings: number;
}, {
    results: {
        issues: {
            message: string;
            rule: string;
            severity: "error" | "warning" | "info";
            line?: number | undefined;
            column?: number | undefined;
            fix?: string | undefined;
            context?: Record<string, unknown> | undefined;
        }[];
        valid: boolean;
        filePath: string;
        errorCount: number;
        warningCount: number;
        infoCount: number;
    }[];
    totalDocuments: number;
    validDocuments: number;
    invalidDocuments: number;
    totalErrors: number;
    totalWarnings: number;
}>;
export type BatchValidationResult = z.infer<typeof BatchValidationResultSchema>;
/**
 * Rule result from a single rule execution
 */
export declare const RuleResultSchema: z.ZodObject<{
    /** Rule identifier */
    rule: z.ZodString;
    /** Issues found by this rule */
    issues: z.ZodArray<z.ZodObject<{
        /** Rule that produced this issue */
        rule: z.ZodString;
        /** Severity level */
        severity: z.ZodEnum<["error", "warning", "info"]>;
        /** Human-readable message */
        message: z.ZodString;
        /** Line number (1-indexed) if applicable */
        line: z.ZodOptional<z.ZodNumber>;
        /** Column number (1-indexed) if applicable */
        column: z.ZodOptional<z.ZodNumber>;
        /** Suggested fix if available */
        fix: z.ZodOptional<z.ZodString>;
        /** Additional context data */
        context: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }, {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }>, "many">;
    /** Execution time in milliseconds */
    executionTimeMs: z.ZodOptional<z.ZodNumber>;
}, "strip", z.ZodTypeAny, {
    issues: {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }[];
    rule: string;
    executionTimeMs?: number | undefined;
}, {
    issues: {
        message: string;
        rule: string;
        severity: "error" | "warning" | "info";
        line?: number | undefined;
        column?: number | undefined;
        fix?: string | undefined;
        context?: Record<string, unknown> | undefined;
    }[];
    rule: string;
    executionTimeMs?: number | undefined;
}>;
export type RuleResult = z.infer<typeof RuleResultSchema>;
/**
 * Rule category for grouping related rules
 */
export declare const RuleCategorySchema: z.ZodEnum<["structure", "formatting", "links", "headers", "content", "metadata", "template"]>;
export type RuleCategory = z.infer<typeof RuleCategorySchema>;
//# sourceMappingURL=validation.d.ts.map