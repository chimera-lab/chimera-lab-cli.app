/**
 * Ignore Directives Parser
 *
 * Parse inline directives for ignoring validation rules.
 *
 * Supported formats:
 * - `<!-- cmr-ignore:rule-name -->` - Ignore rule on next line
 * - `<!-- cmr-ignore:rule-name line=5 -->` - Ignore rule on specific line
 * - `<!-- cmr-ignore-start:rule-name -->` ... `<!-- cmr-ignore-end:rule-name -->` - Ignore in range
 * - `<!-- cmr-ignore:* -->` - Ignore all rules on next line
 */

/**
 * Parsed ignore directive
 */
export interface IgnoreDirective {
  /** Rule name to ignore (or '*' for all) */
  rule: string;
  /** Type of directive */
  type: "line" | "range-start" | "range-end";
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

// Regex patterns for directives
const DIRECTIVE_PATTERN =
  /<!--\s*cmr-ignore(?:-(\w+))?:([*\w-]+)(?:\s+line=(\d+))?\s*-->/g;

/**
 * Parse ignore directives from markdown content
 */
export function parseIgnoreDirectives(content: string): IgnoreDirective[] {
  const directives: IgnoreDirective[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    const lineNumber = i + 1;

    // Reset regex state
    DIRECTIVE_PATTERN.lastIndex = 0;

    let match;
    while ((match = DIRECTIVE_PATTERN.exec(line)) !== null) {
      const [, modifier, ruleName, targetLineStr] = match;

      // Skip if no rule name captured
      if (!ruleName) {
        continue;
      }

      let type: IgnoreDirective["type"] = "line";
      if (modifier === "start") {
        type = "range-start";
      } else if (modifier === "end") {
        type = "range-end";
      }

      const directive: IgnoreDirective = {
        rule: ruleName,
        type,
        directiveLine: lineNumber,
      };

      if (targetLineStr) {
        directive.targetLine = parseInt(targetLineStr, 10);
      }

      directives.push(directive);
    }
  }

  return directives;
}

/**
 * Build ignore state from directives
 */
export function buildIgnoreState(directives: IgnoreDirective[]): IgnoreState {
  const state: IgnoreState = {
    ignoredLines: new Map(),
    ranges: [],
  };

  const openRanges = new Map<string, number>();

  for (const directive of directives) {
    switch (directive.type) {
      case "line": {
        // Ignore next line or specified line
        const targetLine = directive.targetLine ?? directive.directiveLine + 1;
        if (!state.ignoredLines.has(targetLine)) {
          state.ignoredLines.set(targetLine, new Set());
        }
        state.ignoredLines.get(targetLine)!.add(directive.rule);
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
export function isIgnored(
  state: IgnoreState,
  ruleName: string,
  lineNumber: number
): boolean {
  // Check direct line ignores
  const lineIgnores = state.ignoredLines.get(lineNumber);
  if (lineIgnores) {
    if (lineIgnores.has(ruleName) || lineIgnores.has("*")) {
      return true;
    }
  }

  // Check ranges
  for (const range of state.ranges) {
    if (
      (range.rule === ruleName || range.rule === "*") &&
      lineNumber >= range.startLine &&
      (range.endLine === undefined || lineNumber <= range.endLine)
    ) {
      return true;
    }
  }

  return false;
}

/**
 * Parse content and return ignore state
 */
export function getIgnoreState(content: string): IgnoreState {
  const directives = parseIgnoreDirectives(content);
  return buildIgnoreState(directives);
}
