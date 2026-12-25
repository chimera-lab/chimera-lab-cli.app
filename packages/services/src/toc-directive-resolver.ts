/**
 * TOC Directive Resolver
 *
 * Resolves <!-- toc --> directives by generating a Table of Contents
 * from document headers.
 */

import type { TocDirective, Header } from "@chimera-lab/core";
import { emojiToShortcode, MarkdownASTParser } from "@chimera-lab/core";

export interface TocResolveResult {
  success: boolean;
  content?: string;
  error?: string;
}

/**
 * TOC Directive Resolver
 */
export class TocDirectiveResolver {
  /**
   * Resolve a toc directive — generate TOC from document headers
   */
  resolve(_directive: TocDirective, documentContent: string): TocResolveResult {
    try {
      return this.resolveToc(documentContent);
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  private resolveToc(content: string): TocResolveResult {
    const parser = new MarkdownASTParser();
    const doc = parser.parseDocument(content);
    const headers = doc.headers.filter((h) => !/table of contents?/i.test(h.text));

    if (headers.length === 0) {
      return { success: true, content: "_No headers found._" };
    }

    const firstLevel = headers[0]?.level ?? 1;
    const lines: string[] = [];

    for (const header of headers) {
      const indent = "  ".repeat(Math.max(0, header.level - firstLevel));
      const displayText = header.rawText || header.text;
      const anchor = this.buildAnchor(header);
      lines.push(`${indent}- [${displayText}](${anchor})`);
    }

    return { success: true, content: lines.join("\n") };
  }

  private buildAnchor(header: Header): string {
    // GitHub does not resolve `./#anchor` on the same document; use a bare fragment.
    if (!header.emoji) {
      return `#${header.slug}`;
    }

    const shortcode = header.emoji.startsWith(":") ? header.emoji : emojiToShortcode(header.emoji);
    const emojiSlug = shortcode.replace(/^:/, "").replace(/:$/, "");

    return `#${emojiSlug}-${header.slug}`;
  }
}
