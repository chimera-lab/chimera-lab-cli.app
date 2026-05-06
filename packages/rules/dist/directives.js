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
const CONTROL_DIRECTIVE_PATTERN = /<!--\s*control<([\w-]+):([*\w-]+)>\s*-->/g;
/**
 * Parse control directives from markdown content.
 *
 * Supports the `<!-- control<action:rule-name> -->` namespace:
 * - `ignoreRule`      — ignore rule on next line
 * - `ignoreRuleFile`  — ignore rule throughout the entire file
 * - `ignoreRuleStart` — start of an ignore range
 * - `ignoreRuleEnd`   — end of an ignore range
 */
function parseControlDirectives(content) {
    const directives = [];
    const lines = content.split("\n");
    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const lineNumber = i + 1;
        CONTROL_DIRECTIVE_PATTERN.lastIndex = 0;
        let match;
        while ((match = CONTROL_DIRECTIVE_PATTERN.exec(line)) !== null) {
            const [, action, ruleName] = match;
            if (!action || !ruleName) {
                continue;
            }
            let type;
            switch (action) {
                case "ignoreRule":
                    type = "line";
                    break;
                case "ignoreRuleFile":
                    type = "file";
                    break;
                case "ignoreRuleStart":
                    type = "range-start";
                    break;
                case "ignoreRuleEnd":
                    type = "range-end";
                    break;
                default:
                    continue; // Unknown action — silently skip
            }
            directives.push({ rule: ruleName, type, directiveLine: lineNumber });
        }
    }
    return directives;
}
/**
 * Build ignore state from directives
 */
function buildIgnoreState(directives) {
    const state = {
        ignoredLines: new Map(),
        ranges: [],
    };
    const openRanges = new Map();
    for (const directive of directives) {
        switch (directive.type) {
            case "line": {
                const targetLine = directive.targetLine ?? directive.directiveLine + 1;
                if (!state.ignoredLines.has(targetLine)) {
                    state.ignoredLines.set(targetLine, new Set());
                }
                state.ignoredLines.get(targetLine).add(directive.rule);
                break;
            }
            case "range-start": {
                openRanges.set(directive.rule, directive.directiveLine);
                break;
            }
            case "range-end": {
                const startLine = openRanges.get(directive.rule);
                if (startLine !== undefined) {
                    state.ranges.push({
                        rule: directive.rule,
                        startLine,
                        endLine: directive.directiveLine,
                    });
                    openRanges.delete(directive.rule);
                }
                break;
            }
            case "file": {
                state.ranges.push({
                    rule: directive.rule,
                    startLine: 1,
                    endLine: Infinity,
                });
                break;
            }
        }
    }
    // Close any unclosed ranges at end of file
    for (const [rule, startLine] of openRanges) {
        state.ranges.push({
            rule,
            startLine,
            endLine: Infinity,
        });
    }
    return state;
}
/**
 * Check if a rule should be ignored at a specific line
 */
export function isIgnored(state, ruleName, lineNumber) {
    const lineIgnores = state.ignoredLines.get(lineNumber);
    if (lineIgnores) {
        if (lineIgnores.has(ruleName) || lineIgnores.has("*")) {
            return true;
        }
    }
    for (const range of state.ranges) {
        if ((range.rule === ruleName || range.rule === "*") &&
            lineNumber >= range.startLine &&
            (range.endLine === undefined || lineNumber <= range.endLine)) {
            return true;
        }
    }
    return false;
}
/**
 * Parse content and return ignore state
 */
export function getIgnoreState(content) {
    return buildIgnoreState(parseControlDirectives(content));
}
//# sourceMappingURL=directives.js.map