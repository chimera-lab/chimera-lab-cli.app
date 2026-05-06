/**
 * Ordered List Rule
 *
 * Validates ordered list numbering is sequential (1, 2, 3...).
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class OrderedListRule extends BaseRule {
    readonly name = "ordered-list-numbering";
    readonly description = "Ensure ordered lists use sequential numbering";
    readonly category: "formatting";
    readonly defaultSeverity: "info";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=ordered-list.d.ts.map