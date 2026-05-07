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
 *
 * `<card>` output:
 *   Structured Markdown blocks per item, controlled by the `layout` attribute
 *   (grid-template-area syntax: `,` = new row, `|` = same row).
 *   Default layout: `"header,context,link"`.
 *   Heading level controlled by the `level` attribute (default: `"3"`).
 */

import type { ListNode, TableNode, CardNode } from "@chimera-lab/core";
import { evalBindingAsArray } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";
import { mdTable } from "../directives/utils.js";

/** Shields.io badge types supported by the `badges` card attribute. */
const BADGE_BUILDERS: Record<string, (slug: string) => string> = {
  license: (s) =>
    `[![License](https://img.shields.io/github/license/${s}?style=flat-square)](https://github.com/${s}/blob/main/LICENSE)`,
  "last-commit": (s) =>
    `[![Last commit](https://img.shields.io/github/last-commit/${s}?style=flat-square)](https://github.com/${s}/commits)`,
  issues: (s) =>
    `[![Issues](https://img.shields.io/github/issues/${s}?style=flat-square)](https://github.com/${s}/issues)`,
  stars: (s) =>
    `[![Stars](https://img.shields.io/github/stars/${s}?style=flat-square)](https://github.com/${s}/stargazers)`,
};

/**
 * Build shields.io badge markdown for a given `owner/repo` slug and a
 * comma-separated list of badge type names (e.g. `"license,last-commit"`).
 * Unknown types are silently skipped.
 */
function buildGithubBadges(slug: string, spec: string): string {
  return spec
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean)
    .map((t) => BADGE_BUILDERS[t]?.(slug) ?? "")
    .filter(Boolean)
    .join(" ");
}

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

  visitCard(node: CardNode, scope: BindingScope): string {
    const headerExpr = node.attrs["header"];
    const linkExpr = node.attrs["link"];
    const contextExpr = node.attrs["context"];
    const repoExpr = node.attrs["repo"];
    const badgesSpec = node.attrs["badges"];

    if (!headerExpr) {
      return "_[card: missing required `header` attribute]_";
    }

    const headers = evalBindingAsArray(headerExpr, scope);
    const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];
    const contexts = contextExpr ? evalBindingAsArray(contextExpr, scope) : [];
    const repos = repoExpr ? evalBindingAsArray(repoExpr, scope) : [];

    const itemCount = headers.length;
    if (itemCount === 0) {
      return "_No items._";
    }

    // Parse layout string: rows separated by ",", fields in same row by "|"
    const layoutStr = node.attrs["layout"] ?? "header,context,link";
    const rows = layoutStr.split(",").map((row) =>
      row.trim().split("|").map((f) => f.trim())
    );

    const levelNum = parseInt(node.attrs["level"] ?? "3", 10);
    const hashes = "#".repeat(Math.max(1, Math.min(6, levelNum)));

    const itemBlocks: string[] = [];

    for (let idx = 0; idx < itemCount; idx++) {
      const headerVal = headers[idx] ?? "";
      const linkVal = links[idx] ?? "";
      const contextVal = contexts[idx] ?? "";
      const repoSlug = repos[idx] ?? "";

      const renderedRows: string[] = [];

      for (const rowFields of rows) {
        if (rowFields.length === 1) {
          const field = rowFields[0]!;
          if (field === "header") {
            renderedRows.push(`${hashes} ${headerVal}`);
          } else if (field === "link") {
            if (linkVal) {
              renderedRows.push(`[${headerVal}](${linkVal})`);
            }
          } else if (field === "context") {
            if (contextVal) {
              renderedRows.push(contextVal);
            }
          } else if (field === "badges") {
            if (badgesSpec && repoSlug) {
              const badgeMarkdown = buildGithubBadges(repoSlug, badgesSpec);
              if (badgeMarkdown) renderedRows.push(badgeMarkdown);
            }
          }
        } else {
          // Multiple fields on same row
          const hasHeader = rowFields.includes("header");
          const hasLink = rowFields.includes("link");
          const hasContext = rowFields.includes("context");
          const hasBadges = rowFields.includes("badges");

          if (hasHeader && hasLink) {
            // Heading with embedded link
            if (linkVal) {
              renderedRows.push(`${hashes} [${headerVal}](${linkVal})`);
            } else {
              renderedRows.push(`${hashes} ${headerVal}`);
            }
          } else if (hasContext && hasLink) {
            const parts: string[] = [];
            if (contextVal) parts.push(contextVal);
            if (linkVal) parts.push(`[${headerVal}](${linkVal})`);
            if (parts.length > 0) renderedRows.push(parts.join(" "));
          } else if (hasBadges) {
            const parts: string[] = [];
            for (const f of rowFields) {
              if (f === "header" && headerVal) parts.push(headerVal);
              else if (f === "link" && linkVal) parts.push(`[${headerVal}](${linkVal})`);
              else if (f === "context" && contextVal) parts.push(contextVal);
              else if (f === "badges" && badgesSpec && repoSlug) {
                const badgeMarkdown = buildGithubBadges(repoSlug, badgesSpec);
                if (badgeMarkdown) parts.push(badgeMarkdown);
              }
            }
            if (parts.length > 0) renderedRows.push(parts.join(" "));
          } else {
            // Generic: render each field value separated by space
            const parts: string[] = [];
            for (const f of rowFields) {
              if (f === "header" && headerVal) parts.push(headerVal);
              else if (f === "link" && linkVal) parts.push(`[${headerVal}](${linkVal})`);
              else if (f === "context" && contextVal) parts.push(contextVal);
            }
            if (parts.length > 0) renderedRows.push(parts.join(" "));
          }
        }
      }

      itemBlocks.push(renderedRows.filter(Boolean).join("\n\n"));
    }

    return itemBlocks.join("\n\n");
  }
}
