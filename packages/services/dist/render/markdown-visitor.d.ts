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
import type { DirectiveVisitor, BindingScope } from "./visitor.js";
export declare class MarkdownVisitor implements DirectiveVisitor<string> {
    visitList(node: ListNode, scope: BindingScope): string;
    visitTable(node: TableNode, scope: BindingScope): string;
    visitCard(node: CardNode, scope: BindingScope): string;
}
//# sourceMappingURL=markdown-visitor.d.ts.map