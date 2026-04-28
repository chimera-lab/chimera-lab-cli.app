/**
 * MarkdownVisitor
 *
 * Renders layout directive nodes into GFM markdown strings suitable for
 * writing back to `.md` files.
 *
 * `<list>` output:
 *   - Unordered:  `- item`  /  `- [item](url)`
 *   - Ordered:    `1. item` /  `1. [item](url)`
 *
 * `<table>` output:
 *   GFM pipe table using `mdTable()` from directives/utils.
 */

import type { ListNode, TableNode } from "@chimera-lab/core";
import { evalBindingAsArray, evalBindingAsString } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";
import { mdTable } from "../directives/utils.js";

export class MarkdownVisitor implements DirectiveVisitor<string> {
  visitList(node: ListNode, scope: BindingScope): string {
    const textExpr = node.attrs["text"];
    const linkExpr = node.attrs["link"];
    const ordered = node.attrs["order"] === "ordered";

    if (!textExpr) {
      return "_[list: missing required `text` attribute]_";
    }

    const texts = evalBindingAsArray(textExpr, scope);
    const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];

    if (texts.length === 0) {
      return "_No items._";
    }

    return texts
      .map((text, idx) => {
        const link = links[idx] ?? "";
        const label = link ? `[${text}](${link})` : text;
        return ordered ? `${idx + 1}. ${label}` : `- ${label}`;
      })
      .join("\n");
  }

  visitTable(node: TableNode, scope: BindingScope): string {
    // Each attribute (except 'applied') defines a column: name → binding expr
    const columns = Object.entries(node.attrs).filter(
      ([k]) => k !== "applied"
    );

    if (columns.length === 0) {
      return "_[table: no column attributes defined]_";
    }

    const headers = columns.map(([key]) => key);
    const colData = columns.map(([, expr]) => evalBindingAsArray(expr, scope));

    // Row count = length of the longest column (pad shorter ones with "")
    const rowCount = Math.max(...colData.map((c) => c.length), 0);

    if (rowCount === 0) {
      return "_No items._";
    }

    const rows: string[][] = [];
    for (let i = 0; i < rowCount; i++) {
      rows.push(colData.map((col) => col[i] ?? ""));
    }

    return mdTable(headers, rows);
  }
}
