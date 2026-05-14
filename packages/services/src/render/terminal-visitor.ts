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
import { evalBindingAsArray } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";

export class TerminalVisitor implements DirectiveVisitor<string> {
  visitList(node: ListNode, scope: BindingScope): string {
    const textExpr = node.attrs["text"];
    const linkExpr = node.attrs["link"];
    const ordered = node.attrs["order"] === "ordered";

    if (!textExpr) {
      return "[list: missing required `text` attribute]";
    }

    const texts = evalBindingAsArray(textExpr, scope);
    const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];

    if (texts.length === 0) {
      return "(no items)";
    }

    return texts
      .map((text, idx) => {
        const link = links[idx];
        const suffix = link ? ` <${link}>` : "";
        return ordered ? `${idx + 1}. ${text}${suffix}` : `  • ${text}${suffix}`;
      })
      .join("\n");
  }

  visitTable(node: TableNode, scope: BindingScope): string {
    const columns = Object.entries(node.attrs).filter(
      ([k]) => k !== "applied"
    );

    if (columns.length === 0) {
      return "[table: no column attributes defined]";
    }

    const headers = columns.map(([key]) => key);
    const colData = columns.map(([, expr]) => evalBindingAsArray(expr, scope));
    const rowCount = Math.max(...colData.map((c) => c.length), 0);

    if (rowCount === 0) {
      return "(no items)";
    }

    // Compute column widths
    const widths = headers.map((h, i) => {
      const maxVal = Math.max(...(colData[i] ?? []).map((v) => (v ?? "").length));
      return Math.max(h.length, maxVal);
    });

    const pad = (s: string, w: number): string => s.padEnd(w, " ");
    const sep = widths.map((w) => "-".repeat(w));

    const lines: string[] = [
      headers.map((h, i) => pad(h, widths[i]!)).join("  "),
      sep.join("  "),
    ];

    for (let r = 0; r < rowCount; r++) {
      lines.push(
        colData.map((col, i) => pad(col[r] ?? "", widths[i]!)).join("  ")
      );
    }

    return lines.join("\n");
  }
}
