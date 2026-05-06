/**
 * TOC (Table of Contents) Rule
 *
 * Validates and fixes Table of Contents from document headers.
 */
import type { Issue, Header } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class TocRule extends BaseRule {
    readonly name = "toc";
    readonly description = "Generate and validate Table of Contents";
    readonly category: "structure";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
    fix(context: DocumentContext): string | null;
    generateToc(headers: Header[], config: Record<string, unknown>): string[];
    private buildAnchor;
    private findTocRange;
    private updateToc;
    private linesEqual;
}
//# sourceMappingURL=toc.d.ts.map