/**
 * Table Format Rule
 *
 * Validates GFM table structure and formatting.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class TableFormatRule extends BaseRule {
    readonly name = "table-format";
    readonly description = "Validate GFM table structure and formatting";
    readonly category: "formatting";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=table-format.d.ts.map