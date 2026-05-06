/**
 * Tag Directive Resolver
 *
 * Resolves <!-- tag<type> --> directives by generating content blocks.
 * Supported types:
 *   - toc: Table of Contents from document headers
 *   - submodules: Submodule listing from git submodules
 */
import type { TagDirective } from "@chimera-lab/core";
export interface TagResolveResult {
    success: boolean;
    content?: string;
    error?: string;
}
/**
 * Tag Directive Resolver
 */
export declare class TagDirectiveResolver {
    private readonly cwd;
    constructor(cwd: string);
    /**
     * Resolve a tag directive to markdown content
     */
    resolve(directive: TagDirective, documentContent?: string): Promise<TagResolveResult>;
    private resolveToc;
    private buildAnchor;
    private resolveSubmodules;
}
//# sourceMappingURL=tag-directive-resolver.d.ts.map