/**
 * Header Inheritance Rule
 *
 * Validates H3+ headers inherit parent H2 emoji.
 * Enforces typed header placement (e.g., Step only under Guides).
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class HeaderInheritanceRule extends BaseRule {
    readonly name = "header-inheritance";
    readonly description = "Validate H3+ headers inherit parent emoji and typed header placement";
    readonly category: "headers";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=header-inheritance.d.ts.map