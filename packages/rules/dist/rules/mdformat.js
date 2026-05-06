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
import { remark } from "remark";
import remarkGfm from "remark-gfm";
import remarkStringify from "remark-stringify";
import { BaseRule } from "../base.js";
/** Shared processor instance — built once, reused for all files */
const processor = remark()
    .use(remarkGfm)
    .use(remarkStringify, {
    bullet: "-",
    listItemIndent: "one",
    incrementListMarker: true,
});
/** True if content begins with a YAML frontmatter block */
function hasFrontmatter(content) {
    return content.trimStart().startsWith("---");
}
/**
 * remark-stringify escapes `_` in text to prevent misinterpretation as emphasis.
 * Emoji shortcodes like `:building_construction:` must not have escaped underscores.
 * This restores `\_` → `_` inside `:...:` patterns.
 */
function restoreEmojiShortcodes(text) {
    return text.replace(/:[\\_\w-]+:/g, (m) => m.replace(/\\_/g, "_"));
}
/** Apply remark formatting; returns null if output is identical to input */
function format(content) {
    const raw = String(processor.processSync(content));
    const output = restoreEmojiShortcodes(raw);
    return output === content ? null : output;
}
export class MdformatRule extends BaseRule {
    name = "mdformat";
    description = "Normalise markdown formatting (list numbering, table alignment, emphasis markers)";
    category = "formatting";
    defaultSeverity = "info";
    check(context) {
        const { document } = context;
        const content = document.content;
        if (hasFrontmatter(content))
            return [];
        const fixed = format(content);
        if (fixed === null)
            return [];
        const changedLines = countChangedLines(content, fixed);
        return [
            this.createIssue(`Markdown formatting issues detected (${changedLines} line${changedLines === 1 ? "" : "s"} affected)`, undefined, { fix: "Auto-fixable by remark" }),
        ];
    }
    fix(context) {
        const { document } = context;
        const content = document.content;
        if (hasFrontmatter(content))
            return null;
        return format(content);
    }
}
/** Count lines that differ between original and formatted content */
function countChangedLines(original, formatted) {
    const origLines = original.split("\n");
    const fmtLines = formatted.split("\n");
    const maxLen = Math.max(origLines.length, fmtLines.length);
    let count = 0;
    for (let i = 0; i < maxLen; i++) {
        if (origLines[i] !== fmtLines[i])
            count++;
    }
    return count;
}
//# sourceMappingURL=mdformat.js.map