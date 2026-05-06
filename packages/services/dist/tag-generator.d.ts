/**
 * Submodule Tag Generator
 *
 * Generates tag content for submodule tag directives.
 * Tags are derived from the submodule name, type suffix, and `.chimera-lab/meta.json`.
 */
/**
 * Generated tag result for a submodule
 */
export interface SubmoduleTagResult {
    /** Submodule display name */
    submodule: string;
    /** Deduplicated list of generated tags */
    tags: string[];
    /** Formatted Markdown content to insert after the directive */
    content: string;
}
/**
 * Submodule Tag Generator
 *
 * Derives tags from the submodule name structure and local metadata.
 */
export declare class SubmoduleTagGenerator {
    private readonly repoRoot;
    constructor(repoRoot: string);
    /**
     * Generate tags for a submodule.
     *
     * @param submodulePath - Relative path from repo root (e.g., "arts.topic" or "arts.topic/")
     * @param submoduleName - Display name; defaults to the basename of `submodulePath`
     */
    generate(submodulePath: string, submoduleName?: string): SubmoduleTagResult;
}
//# sourceMappingURL=tag-generator.d.ts.map