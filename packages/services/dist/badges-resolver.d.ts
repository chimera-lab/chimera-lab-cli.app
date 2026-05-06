/**
 * Badges Resolver
 *
 * Resolves <badges> directives by reading badge definitions from
 * .chimera-lab/config.json and generating shields.io badge markdown.
 *
 * Syntax:
 *   <!-- <badges provider="shields.io" name="my-badge"> --><!-- </badges> -->
 *   <!-- <badges provider="shields.io" name="version,license"> --><!-- </badges> -->
 *   <!-- <badges name="license,stars" style="for-the-badge"> --><!-- </badges> -->
 *
 * Badge definitions are resolved with org → repo precedence: org-level badges
 * provide defaults; repo-level entries with the same `name` override them.
 * Template placeholders ({repo.owner}, {repo.name}, …) in `src` and `href` fields
 * are interpolated using the vars map passed to resolve().
 * Extra directive attributes (e.g. style="for-the-badge") override the config values.
 */
import type { BadgesDirective } from "@chimera-lab/core";
export interface BadgesResolveResult {
    /** Rendered markdown — one badge per entry, joined with a space */
    markdown: string;
    /** Names that had no matching config entry */
    missing: string[];
}
/**
 * Resolves <badges> directives to shields.io badge markdown.
 *
 * Badge definitions are merged from org → repo (repo entries override org entries
 * sharing the same `name`). Directive-level overrides (e.g. style="for-the-badge")
 * are applied last, on top of the merged config definition.
 */
export declare class BadgesResolver {
    private readonly repoPath;
    private readonly settingsService;
    constructor(repoPath: string);
    /**
     * Load merged badge definitions (org defaults + repo overrides).
     */
    private loadBadgeDefs;
    /**
     * Resolve a BadgesDirective to badge markdown.
     * Returns null when no config is available (directive stays pending).
     * @param directive  Parsed badges directive (may carry overrides).
     * @param vars       Render-time variables for template interpolation.
     */
    resolve(directive: BadgesDirective, vars?: Record<string, string>): Promise<BadgesResolveResult | null>;
}
//# sourceMappingURL=badges-resolver.d.ts.map