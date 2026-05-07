/**
 * DirectiveVisitor — shared interface for all render targets.
 *
 * Each visitor implementation produces output for a specific target:
 *   - `MarkdownVisitor`  → GFM markdown string (written back to file)
 *   - `TerminalVisitor`  → ANSI-coloured terminal string (CLI stdout)
 *   - `JsonVisitor`      → Plain JSON object (debug / export)
 *
 * Visitors consume the resolved scope (populated by `DataProvider`) and the
 * directive's attribute map to produce output.  They are pure functions of
 * their inputs — no side-effects, no I/O.
 */

import type { ListNode, TableNode, CardNode } from "@chimera-lab/core";

// ─── Shared context ────────────────────────────────────────────────────────────

/**
 * Block-scoped variable bindings populated by the resolver before calling the
 * visitor.  Keys correspond to `<data name="X">` names.
 */
export type BindingScope = Record<string, unknown>;

// ─── Visitor interface ─────────────────────────────────────────────────────────

/**
 * Visitor interface parameterised over the output type `T`.
 *
 * Phase 1 only requires `visitList`; Phase 2 adds `visitTable`.
 * Both methods are optional so partial implementations are valid.
 */
export interface DirectiveVisitor<T> {
  visitList?(node: ListNode, scope: BindingScope): T;
  visitTable?(node: TableNode, scope: BindingScope): T;
  visitCard?(node: CardNode, scope: BindingScope): T;
}
