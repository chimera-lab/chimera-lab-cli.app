/**
 * parseAllDirectives — unified document directive parser
 *
 * Combines the layout recursive-descent parser (`parseLayoutDirectives`)
 * with the legacy flat-directive parser (`parseTemplateDirectives`) to
 * produce a single sorted `DocumentNode[]` covering every directive in
 * the document.
 *
 * This enables a "parse-once" strategy: callers compute the AST once per
 * file and then iterate the typed node list for each processing phase
 * instead of re-scanning the raw string with separate regex passes.
 *
 * Dependency order is preserved: nodes are sorted by their byte offset in
 * the source string.
 */
import { parseLayoutDirectives, parseCodeDirectives } from "./parser.js";
import { parseTemplateDirectives } from "../template-directives.js";
// ─── Offset helper ────────────────────────────────────────────────────────────
/**
 * Find the byte offset of `rawOpen` in `src`, guided by the directive's
 * 1-based line number hint for efficiency.
 *
 * Falls back to a full document search when the hint-guided search fails
 * (e.g. due to content that was modified before parsing).
 */
function findRawOpenOffset(src, rawOpen, lineHint) {
    // Walk to the hinted line and start searching from slightly before it
    let line = 1;
    let pos = 0;
    while (pos < src.length && line < lineHint) {
        if (src[pos] === "\n")
            line++;
        pos++;
    }
    // Give a margin in case the hint is off by a few characters
    const searchFrom = Math.max(0, pos - rawOpen.length - 10);
    const idx = src.indexOf(rawOpen, searchFrom);
    if (idx >= 0)
        return idx;
    // Full-document fallback
    return Math.max(0, src.indexOf(rawOpen));
}
function makeRange(src, d) {
    const start = findRawOpenOffset(src, d.rawOpen, d.line);
    const end = start + d.rawOpen.length + d.innerContent.length + d.rawClose.length;
    return { start, end: Math.min(end, src.length) };
}
// ─── Converter ────────────────────────────────────────────────────────────────
/** Convert a `TemplateDirective` (legacy shape) to the new `FlatDirectiveNode` type */
function convertToFlat(d, src) {
    const range = makeRange(src, d);
    const base = {
        attrs: {},
        rawOpen: d.rawOpen,
        rawClose: d.rawClose,
        range,
        applied: d.applied,
        innerContent: d.innerContent,
    };
    switch (d.type) {
        case "var":
            return {
                ...base,
                type: "var",
                key: d.key,
                attrs: { key: d.key },
            };
        case "i18n":
            return {
                ...base,
                type: "i18n",
                reference: d.reference,
                parsed: d.parsed,
                filePath: d.filePath,
                attrs: { ref: d.reference },
            };
        case "fragment":
            return {
                ...base,
                type: "fragment",
                source: d.source,
                parsed: d.parsed,
                attrs: { src: d.source },
            };
        case "llm":
            return {
                ...base,
                type: "llm",
                prompt: d.prompt,
                attrs: { prompt: d.prompt },
            };
        case "toc":
            return {
                ...base,
                type: "toc",
                attrs: {},
            };
        case "cmr": {
            const parsed = {
                group: d.parsed.group,
                subcommand: d.parsed.subcommand,
                params: d.parsed.params,
            };
            return {
                ...base,
                type: "flat-cmr",
                command: d.command,
                parsed,
                attrs: { cmd: d.command },
            };
        }
        case "badges": {
            return {
                ...base,
                type: "badges",
                provider: d.provider,
                name: d.name,
                layout: d.layout,
                overrides: d.overrides,
                attrs: { provider: d.provider, name: d.name, layout: d.layout },
            };
        }
    }
}
// ─── Public API ───────────────────────────────────────────────────────────────
/**
 * Parse all directives in a markdown document and return them as a sorted
 * `DocumentNode[]` by ascending byte offset.
 *
 * Layout parse errors are silently swallowed (the layout nodes simply won't
 * appear in the result) to avoid blocking the other directive phases when
 * only layout syntax is malformed.
 *
 * @param src  Raw markdown source string.
 */
export function parseAllDirectives(src) {
    let layoutNodes;
    try {
        layoutNodes = parseLayoutDirectives(src);
    }
    catch {
        layoutNodes = [];
    }
    let codeNodes;
    try {
        codeNodes = parseCodeDirectives(src);
    }
    catch {
        codeNodes = [];
    }
    const templateNodes = parseTemplateDirectives(src);
    const flatNodes = templateNodes.map((d) => convertToFlat(d, src));
    const all = [...layoutNodes, ...codeNodes, ...flatNodes];
    return all.sort((a, b) => a.range.start - b.range.start);
}
//# sourceMappingURL=parse-all.js.map