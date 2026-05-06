/**
 * Control Directives Parser
 *
 * Parse inline `control<>` directives for controlling validation rules.
 *
 * Supported formats:
 * - `<!-- control<ignoreRule:rule-name> -->` - Ignore rule on next line
 * - `<!-- control<ignoreRuleFile:rule-name> -->` - Ignore rule throughout the entire file
 * - `<!-- control<ignoreRuleStart:rule-name> -->` ... `<!-- control<ignoreRuleEnd:rule-name> -->` - Ignore rule in range
 * - `<!-- control<ignoreRule:*> -->` - Ignore all rules on next line
 */
/**
 * Parsed control directive
 */
export interface IgnoreDirective {
    /** Rule name to ignore (or '*' for all) */
    rule: string;
    /** Type of directive */
    type: "line" | "range-start" | "range-end" | "file";
    /** Line number where directive appears */
    directiveLine: number;
    /** Target line if specified */
    targetLine?: number;
}
/**
 * Active ignore ranges
 */
interface IgnoreRange {
    rule: string;
    startLine: number;
    endLine?: number;
}
/**
 * Ignore state for a document
 */
export interface IgnoreState {
    /** Lines to ignore for specific rules */
    ignoredLines: Map<number, Set<string>>;
    /** Active ranges */
    ranges: IgnoreRange[];
}
/**
 * Check if a rule should be ignored at a specific line
 */
export declare function isIgnored(state: IgnoreState, ruleName: string, lineNumber: number): boolean;
/**
 * Parse content and return ignore state
 */
export declare function getIgnoreState(content: string): IgnoreState;
export {};
//# sourceMappingURL=directives.d.ts.map