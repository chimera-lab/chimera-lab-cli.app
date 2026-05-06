/**
 * Applied Directives In Template Rule
 *
 * Detects directives that have been rendered/applied in a template source repository.
 * Templates must ship with all directives in their pending (unapplied) state so that
 * consumers can instantiate them cleanly. Use `cmr docs render clear` to reset applied
 * directives back to their pending form.
 *
 * This rule only activates when the repo type policy has `isTemplateSource: true`
 * (i.e., repos with `.template` suffix).
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class AppliedDirectivesInTemplateRule extends BaseRule {
    readonly name = "applied-directives-in-template";
    readonly description = "Detect applied directives in template source repos \u2014 templates must ship with pending directives only; run `cmr docs render clear` to reset";
    readonly category: "template";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=applied-directives-in-template.d.ts.map