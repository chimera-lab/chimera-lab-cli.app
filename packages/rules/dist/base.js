/**
 * Base types and interfaces for document validation rules
 */
/**
 * Rule implementation helper
 */
export class BaseRule {
    /**
     * Create an issue with this rule's name
     */
    createIssue(message, line, options) {
        return {
            rule: this.name,
            severity: options?.severity ?? this.defaultSeverity,
            message,
            line,
            ...options,
        };
    }
}
//# sourceMappingURL=base.js.map