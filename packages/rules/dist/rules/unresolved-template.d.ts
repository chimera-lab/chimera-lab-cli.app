/**
 * Unresolved Template Placeholders Rule
 *
 * Detects pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have
 * not yet been processed.
 *
 * A directive is pending when its opening tag does not contain the `applied`
 * attribute: <!-- <type attr="..."> --> (no `applied`).
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class UnresolvedTemplateRule extends BaseRule {
    readonly name = "unresolved-template";
    readonly description = "Detect pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have not been resolved";
    readonly category: "template";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=unresolved-template.d.ts.map