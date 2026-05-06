/**
 * Link Format Rule
 *
 * Validates that links use proper markdown format.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class LinkFormatRule extends BaseRule {
    readonly name = "link-format";
    readonly description = "Check that links use proper markdown format";
    readonly category: "links";
    readonly defaultSeverity: "info";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=link-format.d.ts.map