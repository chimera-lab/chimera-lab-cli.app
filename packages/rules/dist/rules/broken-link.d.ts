/**
 * Broken Link Rule
 *
 * Validates that local file links point to existing files.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class BrokenLinkRule extends BaseRule {
    readonly name = "broken-link";
    readonly description = "Check that local file links point to existing files";
    readonly category: "links";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
    fix(context: DocumentContext): string | null;
    /**
     * Try to find the correct relative path for a broken link.
     *
     * Strategy: strip leading ./ and ../ prefixes to get the path suffix
     * (the intended target), then walk upward from the current directory
     * toward repo root checking if the suffix exists at each level.
     */
    private findCorrectPath;
}
//# sourceMappingURL=broken-link.d.ts.map