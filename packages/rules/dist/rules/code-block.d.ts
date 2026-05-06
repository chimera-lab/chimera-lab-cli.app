/**
 * Code Block Rule
 *
 * Validates that code blocks have language specification.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class CodeBlockRule extends BaseRule {
    readonly name = "code-block";
    readonly description = "Check that code blocks have language specification";
    readonly category: "formatting";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
    /**
     * Fix by adding default language to unlabeled code blocks
     */
    fix(context: DocumentContext): string | null;
}
//# sourceMappingURL=code-block.d.ts.map