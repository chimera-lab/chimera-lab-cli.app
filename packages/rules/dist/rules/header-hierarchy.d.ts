/**
 * Header Hierarchy Rule
 *
 * Validates proper header nesting (H1 -> H2 -> H3, no skipping levels).
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class HeaderHierarchyRule extends BaseRule {
    readonly name = "header-hierarchy";
    readonly description = "Check proper header level nesting (no skipping levels)";
    readonly category: "headers";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=header-hierarchy.d.ts.map