/**
 * JsonVisitor
 *
 * Renders layout directive nodes into plain JavaScript objects — useful for
 * debug output, testing, and future export capabilities.
 */

import type { ListNode, TableNode } from "@chimera-lab/core";
import { evalBindingAsArray } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";

export interface JsonListResult {
  type: "list";
  order: "ordered" | "unordered";
  items: Array<{ text: string; link?: string }>;
}

export interface JsonTableResult {
  type: "table";
  columns: string[];
  rows: string[][];
}

export type JsonVisitorResult = JsonListResult | JsonTableResult;

export class JsonVisitor implements DirectiveVisitor<JsonVisitorResult> {
  visitList(node: ListNode, scope: BindingScope): JsonListResult {
    const textExpr = node.attrs["text"] ?? "";
    const linkExpr = node.attrs["link"];
    const ordered = node.attrs["order"] === "ordered";

    const texts = evalBindingAsArray(textExpr, scope);
    const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];

    return {
      type: "list",
      order: ordered ? "ordered" : "unordered",
      items: texts.map((text, idx) => {
        const link = links[idx];
        return link ? { text, link } : { text };
      }),
    };
  }

  visitTable(node: TableNode, scope: BindingScope): JsonTableResult {
    const columns = Object.entries(node.attrs)
      .filter(([k]) => k !== "applied")
      .map(([key]) => key);

    const colData = Object.entries(node.attrs)
      .filter(([k]) => k !== "applied")
      .map(([, expr]) => evalBindingAsArray(expr, scope));

    const rowCount = Math.max(...colData.map((c) => c.length), 0);
    const rows: string[][] = [];
    for (let i = 0; i < rowCount; i++) {
      rows.push(colData.map((col) => col[i] ?? ""));
    }

    return { type: "table", columns, rows };
  }
}
