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
import { badgeOmittedComment } from "../local-repo-data.js";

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
 * Encode a string for use in a shields.io static badge path segment.
 * Shields.io convention: space → `_`, `-` → `--`, `_` → `__`.
 */
function shieldsBadgeEncode(s: string): string {
  return s.replace(/_/g, "__").replace(/-/g, "--").replace(/ /g, "_");
}

/**
 * Build shields.io badge markdown for a given `owner/repo` slug and a
 * comma-separated list of badge type names (e.g. `"license,last-commit"`).
 *
 * `extras` carries per-item data:
 *   `visibility`        — "public" | "private" (drives badge choice)
 *   `local_license`     — SPDX identifier, e.g. "MIT"
 *   `local_last_commit` — ISO date string, e.g. "2026-04-28"
 *   `local_issues`      — stringified count, e.g. "0"
 *
 * For **private** repos, static badges with local data replace the
 * GitHub API endpoints that cannot access private repos. Badges that cannot be
 * built from local data are replaced by an HTML comment explaining why.
 * Unknown badge types are silently skipped.
 */
function buildGithubBadges(
  slug: string,
  spec: string,
  extras: Record<string, string> = {}
): string {
  const isPrivate = extras["visibility"] === "private";
  return spec
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean)
    .map((t) => {
      // ── visibility badge — always static, local data ────────────────
      if (t === "visibility") {
        const v = extras["visibility"] ?? "private";
        const color = v === "public" ? "brightgreen" : "orange";
        return `![Visibility](https://img.shields.io/badge/visibility-${encodeURIComponent(v)}-${color}?style=flat-square)`;
      }

      // ── for private repos use static badges with local data ──────────
      if (isPrivate) {
        if (t === "license") {
          const lic = extras["local_license"];
          if (!lic) return badgeOmittedComment(t, "no local LICENSE file");
          return `[![License](https://img.shields.io/badge/license-${shieldsBadgeEncode(lic)}-blue?style=flat-square)](https://github.com/${slug}/blob/main/LICENSE)`;
        }
        if (t === "last-commit") {
          const date = extras["local_last_commit"];
          if (!date) return badgeOmittedComment(t, "no local git history");
          return `![Last commit](https://img.shields.io/badge/last_commit-${shieldsBadgeEncode(date)}-blue?style=flat-square)`;
        }
        if (t === "issues") {
          const count = extras["local_issues"];
          if (count === "" || count === undefined)
            return badgeOmittedComment(t, "no GitHub issues known in meta.json");
          const n = parseInt(count, 10);
          const color = isNaN(n)
            ? "lightgrey"
            : n === 0
              ? "brightgreen"
              : n < 5
                ? "yellow"
                : "orange";
          return `[![Issues](https://img.shields.io/badge/issues-${count}-${color}?style=flat-square)](https://github.com/${slug}/issues)`;
        }
        if (t === "stars") {
          return badgeOmittedComment(
            t,
            "GitHub API endpoint is unavailable for private repositories"
          );
        }
        return "";
      }

      // ── for public repos use the GitHub API endpoints ────────────────
      return BADGE_BUILDERS[t]?.(slug) ?? "";
    })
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
    const columns = Object.entries(node.attrs).filter(([k]) => k !== "applied");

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
    const visibilityExpr = node.attrs["visibility"];
    const localLicenseExpr = node.attrs["local_license"];
    const localLastCommitExpr = node.attrs["local_last_commit"];
    const localIssuesExpr = node.attrs["local_issues"];

    if (!headerExpr) {
      return "_[card: missing required `header` attribute]_";
    }

    const headers = evalBindingAsArray(headerExpr, scope);
    const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];
    const contexts = contextExpr ? evalBindingAsArray(contextExpr, scope) : [];
    const repos = repoExpr ? evalBindingAsArray(repoExpr, scope) : [];
    const visibilities = visibilityExpr ? evalBindingAsArray(visibilityExpr, scope) : [];
    const localLicenses = localLicenseExpr ? evalBindingAsArray(localLicenseExpr, scope) : [];
    const localLastCommits = localLastCommitExpr
      ? evalBindingAsArray(localLastCommitExpr, scope)
      : [];
    const localIssuesList = localIssuesExpr ? evalBindingAsArray(localIssuesExpr, scope) : [];

    const itemCount = headers.length;
    if (itemCount === 0) {
      return "_No items._";
    }

    // Parse layout string: rows separated by ",", fields in same row by "|"
    const layoutStr = node.attrs["layout"] ?? "header,context,link";
    const rows = layoutStr.split(",").map((row) =>
      row
        .trim()
        .split("|")
        .map((f) => f.trim())
    );

    const levelNum = parseInt(node.attrs["level"] ?? "3", 10);
    const hashes = "#".repeat(Math.max(1, Math.min(6, levelNum)));

    const itemBlocks: string[] = [];

    for (let idx = 0; idx < itemCount; idx++) {
      const headerVal = headers[idx] ?? "";
      const linkVal = links[idx] ?? "";
      const contextVal = contexts[idx] ?? "";
      const repoSlug = repos[idx] ?? "";
      const visibilityVal = visibilities[idx] ?? "";
      const localLicenseVal = localLicenses[idx] ?? "";
      const localLastCommitVal = localLastCommits[idx] ?? "";
      const localIssuesVal = localIssuesList[idx] ?? "";
      const badgeExtras = {
        visibility: visibilityVal,
        local_license: localLicenseVal,
        local_last_commit: localLastCommitVal,
        local_issues: localIssuesVal,
      };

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
              const badgeMarkdown = buildGithubBadges(repoSlug, badgesSpec, badgeExtras);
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
                const badgeMarkdown = buildGithubBadges(repoSlug, badgesSpec, badgeExtras);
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
