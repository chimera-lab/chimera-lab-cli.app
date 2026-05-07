/**
 * LayoutDirectiveResolver
 *
 * End-to-end resolver for `<list>`, `<table>`, and `<card>` layout directives.
 *
 * Pipeline (per file):
 *   1. Parse the markdown source with the recursive-descent parser.
 *   2. For each layout directive found (pending or applied when `overwrite`):
 *      a. Resolve each `<data>` child using `DataProviderRegistry`.
 *      b. Merge resolved values into a block-scoped binding scope.
 *      c. Call the target `visitor` to render the node.
 *      d. Replace the directive body in the source string using the same
 *         pattern as `replaceDirectiveContent`.
 *   3. Return the updated content string (or the original if nothing changed).
 *
 * The resolver is pure I/O — it reads and returns strings, never writes to
 * disk.  The `docs.ts` pipeline handles file I/O.
 */

import { parseLayoutDirectives, replaceDirectiveContent } from "@chimera-lab/core";
import type { LayoutDirectiveNode } from "@chimera-lab/core";
import {
  defaultDataProviderRegistry,
  type RenderContext,
} from "./data/provider.js";
import { MarkdownVisitor } from "./render/markdown-visitor.js";
import type { DirectiveVisitor, BindingScope } from "./render/visitor.js";

// ─── Types ────────────────────────────────────────────────────────────────────

export interface LayoutResolveOptions {
  /** Working directory of the current repo (used by DataProviders) */
  cwd: string;
  /**
   * When true, re-render directives that are already marked `applied`.
   * When false (default), only pending directives are rendered.
   */
  overwrite?: boolean;
  /**
   * Override the default `MarkdownVisitor` with a custom visitor.
   * Primarily used in tests or for terminal output.
   */
  visitor?: DirectiveVisitor<string>;
}

export interface LayoutResolveResult {
  /** Updated markdown content (equals `original` when nothing changed) */
  content: string;
  /** Number of layout directives that were rendered */
  rendered: number;
}

// ─── Resolver ─────────────────────────────────────────────────────────────────

/**
 * Infer the heading level for a `<card>` directive based on the last heading
 * found in the source before the directive's start offset.
 *
 * Returns `lastLevel + 1` (capped at 6), or `3` if no prior heading is found.
 */
function inferHeadingLevel(source: string, offset: number): number {
  const before = source.slice(0, offset);
  // Match ATX headings: `# `, `## `, … (not inside HTML comments)
  const headingRe = /^(#{1,6})\s/gm;
  let lastLevel = 0;
  let match: RegExpExecArray | null;
  while ((match = headingRe.exec(before)) !== null) {
    lastLevel = match[1]!.length;
  }
  if (lastLevel === 0) return 3;
  return Math.min(lastLevel + 1, 6);
}

export class LayoutDirectiveResolver {
  private readonly visitor: DirectiveVisitor<string>;

  constructor(visitor?: DirectiveVisitor<string>) {
    this.visitor = visitor ?? new MarkdownVisitor();
  }

  /**
   * Resolve all layout directives in `content`.
   *
   * @param content  Markdown source string.
   * @param options  Resolution options.
   */
  async resolve(
    content: string,
    options: LayoutResolveOptions
  ): Promise<LayoutResolveResult> {
    const ctx: RenderContext = {
      cwd: options.cwd,
      cache: new Map(),
    };

    // Parse layout directive nodes from the source
    let nodes: LayoutDirectiveNode[];
    try {
      nodes = parseLayoutDirectives(content);
    } catch {
      // Parse errors are soft — skip the file rather than aborting the pipeline
      return { content, rendered: 0 };
    }

    if (nodes.length === 0) {
      return { content, rendered: 0 };
    }

    let result = content;
    let rendered = 0;

    for (const node of nodes) {
      // Skip already-applied directives unless overwrite is requested
      if (node.applied && !options.overwrite) continue;

      // Build the block-scoped binding scope by resolving all <data> children
      const scope: BindingScope = {};
      for (const dataNode of node.dataChildren) {
        try {
          const value = await defaultDataProviderRegistry.resolve(dataNode, ctx);
          scope[dataNode.name] = value;
        } catch (error) {
          // Log data resolution error but continue with fallback {}
          const errorMsg = error instanceof Error ? error.message : String(error);
          console.warn(
            `⚠ Failed to resolve <data name="${dataNode.name}"> in ${options.cwd}: ${errorMsg}`
          );
          scope[dataNode.name] = {};
        }
      }

      // Render via the visitor
      let rendered_content: string | undefined;
      if (node.type === "list" && this.visitor.visitList) {
        rendered_content = this.visitor.visitList(node, scope);
      } else if (node.type === "table" && this.visitor.visitTable) {
        rendered_content = this.visitor.visitTable(node, scope);
      } else if (node.type === "card" && this.visitor.visitCard) {
        // Inject inferred heading level only when the user hasn't set it
        if (!node.attrs["level"]) {
          node.attrs["level"] = String(inferHeadingLevel(result, node.range.start));
        }
        rendered_content = this.visitor.visitCard(node, scope);
      }

      if (rendered_content === undefined) continue;

      // Serialize <data> children back so they survive repeated renders.
      // The inner <cmr> is always written as `applied` so the flat CMR pass
      // (Step 4 of the render pipeline) skips it — the layout data provider
      // executes it regardless of the applied flag.
      const childrenBlock = node.dataChildren
        .map((dc) => {
          const cmrApplied = /\bapplied\b/.test(dc.child.rawOpen)
            ? dc.child.rawOpen
            : dc.child.rawOpen.replace(/\s*>\s*-->$/, " applied> -->");
          return `${dc.rawOpen}\n${cmrApplied}${dc.child.rawClose}\n${dc.rawClose}`;
        })
        .join("\n");

      const body = childrenBlock
        ? `\n${childrenBlock}\n\n${rendered_content}\n\n`
        : `\n\n${rendered_content}\n\n`;

      // Replace the directive body in the source (mirrors the legacy pipeline)
      result = replaceDirectiveContent(
        result,
        { rawOpen: node.rawOpen, rawClose: node.rawClose },
        body,
        { markApplied: true }
      );

      rendered++;
    }

    return { content: result, rendered };
  }
}
