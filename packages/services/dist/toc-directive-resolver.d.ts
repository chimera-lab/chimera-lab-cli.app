/**
 * TOC Directive Resolver
 *
 * Resolves <!-- toc --> directives by generating a Table of Contents
 * from document headers.
 */
import type { TocDirective } from "@chimera-lab/core";
export interface TocResolveResult {
    success: boolean;
    content?: string;
    error?: string;
}
/**
 * TOC Directive Resolver
 */
export declare class TocDirectiveResolver {
    /**
     * Resolve a toc directive — generate TOC from document headers
     */
    resolve(_directive: TocDirective, documentContent: string): TocResolveResult;
    private resolveToc;
    private buildAnchor;
}
//# sourceMappingURL=toc-directive-resolver.d.ts.map