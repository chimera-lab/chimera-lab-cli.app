/**
 * Layout Directives Rule
 *
 * Validates `<list>` and `<table>` layout directives in markdown documents.
 *
 * Checks performed:
 *  1. Pending (unapplied) layout directives → warning (same policy as
 *     `unresolved-template`).
 *  2. `<list>` without a required `text` attribute → error.
 *  3. `<table>` with no column attributes defined → error.
 *  4. Unclosed layout tags (parse errors) → error with position.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class LayoutDirectivesRule extends BaseRule {
    readonly name = "layout-directives";
    readonly description = "Validate <list> and <table> layout directives (required attrs, unclosed tags)";
    readonly category: "template";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=layout-directives.d.ts.map