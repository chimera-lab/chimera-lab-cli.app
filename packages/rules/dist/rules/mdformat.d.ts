/**
 * Mdformat Rule
 *
 * Normalises markdown formatting using remark — equivalent to Python's
 * `mdformat --wrap=no --number --extension=gfm`.
 *
 * What it normalises:
 *  - Ordered-list sequential numbering (1, 2, 3…)
 *  - GFM table cell padding / separator alignment
 *  - Emphasis/strong markers (`_` → `*`)
 *  - Unordered-list bullet style (consistent `-`)
 *  - Trailing whitespace and blank-line normalisation via remark
 *
 * Skips files that begin with YAML frontmatter (`---`), matching the
 * Python mdformat behaviour.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class MdformatRule extends BaseRule {
    readonly name = "mdformat";
    readonly description = "Normalise markdown formatting (list numbering, table alignment, emphasis markers)";
    readonly category: "formatting";
    readonly defaultSeverity: "info";
    check(context: DocumentContext): Issue[];
    fix(context: DocumentContext): string | null;
}
//# sourceMappingURL=mdformat.d.ts.map