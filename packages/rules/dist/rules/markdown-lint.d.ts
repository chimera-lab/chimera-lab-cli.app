/**
 * Markdown Lint Rule
 *
 * Validates and auto-fixes markdown formatting using markdownlint.
 * Mirrors the PymarkdownLintRule from the Python implementation.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class MarkdownLintRule extends BaseRule {
    readonly name = "lint";
    readonly description = "Validate markdown formatting with markdownlint";
    readonly category: "formatting";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
    /**
     * Apply markdownlint auto-fixes to document content.
     * Fixes rules where markdownlint provides fixInfo, plus MD036 (emphasis → heading).
     */
    fix(context: DocumentContext): string | null;
    private buildConfig;
}
//# sourceMappingURL=markdown-lint.d.ts.map