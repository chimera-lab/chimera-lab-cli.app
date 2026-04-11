/**
 * TOC (Table of Contents) Rule
 *
 * Validates that TOC matches document headers.
 */

import type { Issue, Header } from "@chimera-lab/core";
import { slugify } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class TocRule extends BaseRule {
  readonly name = "toc";
  readonly description = "Check that Table of Contents matches document headers";
  readonly category = "structure" as const;
  readonly defaultSeverity = "error" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document } = context;

    // Find TOC section (H2 header named "Table of Contents")
    const tocHeader = document.headers.find(
      (h) => h.level === 2 && /table of contents/i.test(h.text)
    );

    if (!tocHeader) {
      // No TOC, check if one is required
      const requireToc =
        typeof context.config["required"] === "boolean" ? context.config["required"] : false;
      if (requireToc) {
        issues.push(
          this.createIssue("Document is missing Table of Contents section", 1)
        );
      }
      return issues;
    }

    // Find TOC content (list items after TOC header, before next H2)
    const tocStartLine = tocHeader.line;
    const nextH2 = document.headers.find(
      (h) => h.level === 2 && h.line > tocStartLine
    );
    const tocEndLine = nextH2?.line ?? Infinity;

    const tocLinks = document.links.filter(
      (link) =>
        link.line > tocStartLine &&
        link.line < tocEndLine &&
        link.href.startsWith("#")
    );

    // Get headers that should be in TOC
    const maxDepth = typeof context.config["maxDepth"] === "number" ? context.config["maxDepth"] : 3;
    const headersForToc = document.headers.filter(
      (h) =>
        h.level >= 2 &&
        h.level <= maxDepth &&
        h.line > tocStartLine &&
        !/table of contents/i.test(h.text)
    );

    // Check each header has a TOC entry
    for (const header of headersForToc) {
      const expectedSlug = `#${slugify(header.text)}`;
      const hasTocEntry = tocLinks.some(
        (link) =>
          link.href === expectedSlug ||
          link.href === `#${header.slug}` ||
          this.normalizeAnchor(link.href) === this.normalizeAnchor(expectedSlug)
      );

      if (!hasTocEntry) {
        issues.push(
          this.createIssue(
            `Header "${header.text}" is missing from Table of Contents`,
            header.line,
            {
              fix: `Add TOC entry: - [${header.text}](${expectedSlug})`,
              context: {
                header: header.text,
                expectedSlug,
              },
            }
          )
        );
      }
    }

    // Check for stale TOC entries (links to non-existent headers)
    for (const link of tocLinks) {
      const anchor = link.href.slice(1); // Remove #
      const headerExists = document.headers.some(
        (h) =>
          h.slug === anchor ||
          slugify(h.text) === anchor ||
          this.normalizeAnchor(`#${h.slug}`) === this.normalizeAnchor(link.href)
      );

      if (!headerExists) {
        issues.push(
          this.createIssue(
            `Stale TOC entry: "${link.text}" links to non-existent header "${link.href}"`,
            link.line,
            {
              fix: `Remove or update TOC entry for "${link.text}"`,
              context: {
                href: link.href,
                text: link.text,
              },
            }
          )
        );
      }
    }

    return issues;
  }

  /**
   * Normalize anchor for comparison
   */
  private normalizeAnchor(anchor: string): string {
    return anchor.toLowerCase().replace(/[^a-z0-9-]/g, "");
  }

  /**
   * Generate TOC content for headers
   */
  generateToc(headers: Header[], maxDepth = 3): string {
    const tocHeaders = headers.filter(
      (h) => h.level >= 2 && h.level <= maxDepth && !/table of contents/i.test(h.text)
    );

    const lines: string[] = [];
    for (const header of tocHeaders) {
      const indent = "  ".repeat(header.level - 2);
      const slug = slugify(header.text);
      lines.push(`${indent}- [${header.rawText}](#${slug})`);
    }

    return lines.join("\n");
  }
}
