/**
 * Typed Header Content Rule
 *
 * Validates H2 headers against the typed headers registry.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class TypedHeaderContentRule extends BaseRule {
    readonly name = "typed-header-content";
    readonly description = "Validate headers against typed headers registry (H2 must be typed; typed headers at any level are validated)";
    readonly category: "headers";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
    fix(context: DocumentContext): string | null;
    /**
     * Find an unambiguous typed header match for an invalid header text.
     * Uses precise containment matching (not fuzzy prefix).
     * Returns the typed header name if exactly one match, null otherwise.
     */
    private findUnambiguousFix;
    /**
     * Extract validation config from document frontmatter (if present).
     */
    private getFrontmatterConfig;
}
//# sourceMappingURL=typed-header-content.d.ts.map