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
export {};
//# sourceMappingURL=visitor.js.map