/**
 * TerminalVisitor
 *
 * Renders layout directive nodes into human-readable plain-text strings
 * suitable for terminal output (CLI `--stdout` / debug mode).
 *
 * Intentionally ANSI-free so that output can be piped without escaping.
 * Callers that want colour can wrap the result with `chalk`.
 */
import type { ListNode, TableNode } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";
export declare class TerminalVisitor implements DirectiveVisitor<string> {
    visitList(node: ListNode, scope: BindingScope): string;
    visitTable(node: TableNode, scope: BindingScope): string;
}
//# sourceMappingURL=terminal-visitor.d.ts.map