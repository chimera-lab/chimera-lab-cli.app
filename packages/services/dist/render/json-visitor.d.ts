/**
 * JsonVisitor
 *
 * Renders layout directive nodes into plain JavaScript objects — useful for
 * debug output, testing, and future export capabilities.
 */
import type { ListNode, TableNode } from "@chimera-lab/core";
import type { DirectiveVisitor, BindingScope } from "./visitor.js";
export interface JsonListResult {
    type: "list";
    order: "ordered" | "unordered";
    items: Array<{
        text: string;
        link?: string;
    }>;
}
export interface JsonTableResult {
    type: "table";
    columns: string[];
    rows: string[][];
}
export type JsonVisitorResult = JsonListResult | JsonTableResult;
export declare class JsonVisitor implements DirectiveVisitor<JsonVisitorResult> {
    visitList(node: ListNode, scope: BindingScope): JsonListResult;
    visitTable(node: TableNode, scope: BindingScope): JsonTableResult;
}
//# sourceMappingURL=json-visitor.d.ts.map