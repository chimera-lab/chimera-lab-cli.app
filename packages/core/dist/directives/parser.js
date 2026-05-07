/**
 * Layout Directive Parser
 *
 * Recursive-descent parser for the nested layout directive syntax.
 * Produces a typed AST (see `ast.ts`) from raw markdown string content.
 *
 * Only `<list>`, `<table>`, `<data>`, and inner `<cmr>` nodes are parsed
 * recursively.  Legacy flat directives (`<var>`, `<llm>`, …) are left
 * untouched by this parser.
 *
 * Parser is non-destructive: it records `SourceRange` offsets so the
 * resolver can perform precise string replacement without re-scanning.
 */
// ─── Errors ───────────────────────────────────────────────────────────────────
export class DirectiveParseError extends Error {
    line;
    offset;
    constructor(message, 
    /** 1-based line number in the source string where the error occurred */
    line, 
    /** 0-based character offset in the source string */
    offset) {
        super(`[layout-parser] line ${line}: ${message} (offset ${offset})`);
        this.line = line;
        this.offset = offset;
        this.name = "DirectiveParseError";
    }
}
// ─── Regex patterns ──────────────────────────────────────────────────────────
// Open: <!-- <tagName attrs...> -->
// Supports: key="value"  key='value'  barekey (applied)
const LAYOUT_OPEN_RE = /<!--\s*<(list|table|card|data|cmr|code|var|link)\b([^>]*?)>\s*-->/g;
// Close: <!-- </tagName> --> or <!-- </tagName attrs...> -->
// Optional attrs in close tag are allowed (e.g. <!-- </data name="X"> -->) and ignored.
const LAYOUT_CLOSE_RE = /<!--\s*<\/(list|table|card|data|cmr|code|var|link)(?:\s[^>]*)?\s*>\s*-->/g;
// ─── Attribute parser ────────────────────────────────────────────────────────
function parseAttrs(attrStr) {
    const attrs = {};
    const RE = /([\w][\w.-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|(\S+)))?/g;
    let m;
    while ((m = RE.exec(attrStr)) !== null) {
        const [, key, dq, sq, bare] = m;
        if (key && key !== "applied") {
            const val = dq ?? sq ?? bare ?? "";
            attrs[key] = val;
        }
    }
    return attrs;
}
// ─── CMR command parser ───────────────────────────────────────────────────────
function parseCmrCommand(command) {
    const bracketMatch = command.match(/^([^[]+)(?:\[([^\]]*)\])?$/);
    const dotCommand = bracketMatch?.[1] ?? command;
    const paramStr = bracketMatch?.[2];
    const parts = dotCommand.split(".");
    const group = parts[0] ?? "";
    const subcommand = parts.slice(1).join(".") || "";
    const params = {};
    if (paramStr) {
        for (const pair of paramStr.split(",")) {
            const [key, ...valueParts] = pair.split("=");
            if (key?.trim()) {
                params[key.trim()] = valueParts.join("=").trim();
            }
        }
    }
    return { group, subcommand, params };
}
// ─── Line-number helper ───────────────────────────────────────────────────────
function lineAt(src, offset) {
    let line = 1;
    for (let i = 0; i < offset && i < src.length; i++) {
        if (src[i] === "\n")
            line++;
    }
    return line;
}
// ─── Tokenizer ────────────────────────────────────────────────────────────────
/**
 * Scan the source string and return all layout directive tokens in document
 * order (open and close tags interleaved).
 */
function tokenize(src) {
    const tokens = [];
    // Reset lastIndex before use (patterns are module-level with /g flag)
    LAYOUT_OPEN_RE.lastIndex = 0;
    LAYOUT_CLOSE_RE.lastIndex = 0;
    let m;
    while ((m = LAYOUT_OPEN_RE.exec(src)) !== null) {
        const [raw, tag, attrStr] = m;
        const attrs = parseAttrs(attrStr ?? "");
        const applied = /\bapplied\b/.test(attrStr ?? "");
        if (applied)
            attrs["applied"] = "true";
        tokens.push({ kind: "open", tag: tag, attrs, raw: raw, offset: m.index });
    }
    while ((m = LAYOUT_CLOSE_RE.exec(src)) !== null) {
        const [raw, tag] = m;
        tokens.push({ kind: "close", tag: tag, attrs: {}, raw: raw, offset: m.index });
    }
    // Sort by document position
    tokens.sort((a, b) => a.offset - b.offset);
    return tokens;
}
// ─── Recursive parser ─────────────────────────────────────────────────────────
/**
 * Parse all top-level layout directives (`<list>` and `<table>`) in the
 * source string.  Nested `<data>` and `<cmr>` blocks are parsed recursively.
 *
 * @throws {DirectiveParseError} on mismatched or unclosed tags.
 */
export function parseLayoutDirectives(src) {
    const tokens = tokenize(src);
    const stack = [];
    const result = [];
    let i = 0;
    function parseList(openToken) {
        const dataChildren = [];
        let innerContentEnd = null;
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "data") {
                i++;
                dataChildren.push(parseData(tok));
                continue;
            }
            if (tok.kind === "close" && tok.tag === "list") {
                innerContentEnd = tok.offset;
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                const innerContent = extractInnerContent(src, openToken, tok);
                return {
                    type: "list",
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    dataChildren,
                    innerContent,
                };
            }
            // Unexpected token inside <list> — skip (might be other content)
            i++;
        }
        throw new DirectiveParseError(`Unclosed <list> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseTable(openToken) {
        const dataChildren = [];
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "data") {
                i++;
                dataChildren.push(parseData(tok));
                continue;
            }
            if (tok.kind === "close" && tok.tag === "table") {
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                const innerContent = extractInnerContent(src, openToken, tok);
                return {
                    type: "table",
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    dataChildren,
                    innerContent,
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <table> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseCard(openToken) {
        const dataChildren = [];
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "data") {
                i++;
                dataChildren.push(parseData(tok));
                continue;
            }
            if (tok.kind === "close" && tok.tag === "card") {
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                const innerContent = extractInnerContent(src, openToken, tok);
                return {
                    type: "card",
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    dataChildren,
                    innerContent,
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <card> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseData(openToken) {
        const name = openToken.attrs["name"];
        if (!name) {
            throw new DirectiveParseError(`<data> directive missing required attribute "name"`, lineAt(src, openToken.offset), openToken.offset);
        }
        let child = null;
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "cmr") {
                i++;
                child = parseCmr(tok);
                continue;
            }
            if (tok.kind === "close" && tok.tag === "data") {
                i++;
                if (!child) {
                    throw new DirectiveParseError(`<data name="${name}"> has no child directive`, lineAt(src, openToken.offset), openToken.offset);
                }
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                return {
                    type: "data",
                    name,
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    child,
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <data name="${name}"> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseCmr(openToken) {
        const cmd = openToken.attrs["cmd"] ?? "";
        if (!cmd) {
            throw new DirectiveParseError(`<cmr> directive missing required attribute "cmd"`, lineAt(src, openToken.offset), openToken.offset);
        }
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "close" && tok.tag === "cmr") {
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                const innerContent = extractInnerContent(src, openToken, tok);
                return {
                    type: "cmr",
                    command: cmd,
                    parsed: parseCmrCommand(cmd),
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    innerContent,
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <cmr cmd="${cmd}"> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    // ── Top-level loop ────────────────────────────────────────────────────────
    while (i < tokens.length) {
        const tok = tokens[i];
        i++;
        if (tok.kind === "open" && tok.tag === "list") {
            result.push(parseList(tok));
            continue;
        }
        if (tok.kind === "open" && tok.tag === "table") {
            result.push(parseTable(tok));
            continue;
        }
        if (tok.kind === "open" && tok.tag === "card") {
            result.push(parseCard(tok));
            continue;
        }
        // Close tags / nested data|cmr at top level → ignore (malformed, skip)
    }
    return result;
}
// ─── Code directive parser ────────────────────────────────────────────────────
/**
 * Parse all top-level `<code lang="...">` directives in the source string.
 * Nested `<data>` and `<var>` blocks are parsed recursively.
 *
 * @throws {DirectiveParseError} on missing `lang` attribute, missing fenced
 *   code block, or unclosed tags.
 */
export function parseCodeDirectives(src) {
    const tokens = tokenize(src);
    const result = [];
    let i = 0;
    function parseVar(openToken) {
        const key = openToken.attrs["key"];
        if (!key) {
            throw new DirectiveParseError(`<var> directive missing required attribute "key"`, lineAt(src, openToken.offset), openToken.offset);
        }
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "close" && tok.tag === "var") {
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                return {
                    type: "var",
                    key,
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    innerContent: "",
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <var key="${key}"> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseCodeData(openToken) {
        const name = openToken.attrs["name"];
        if (!name) {
            throw new DirectiveParseError(`<data> inside <code> is missing required attribute "name"`, lineAt(src, openToken.offset), openToken.offset);
        }
        let child = null;
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "var") {
                i++;
                child = parseVar(tok);
                continue;
            }
            if (tok.kind === "close" && tok.tag === "data") {
                i++;
                if (!child) {
                    throw new DirectiveParseError(`<data name="${name}"> inside <code> has no <var> child`, lineAt(src, openToken.offset), openToken.offset);
                }
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                return {
                    type: "code-data",
                    name,
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    child,
                };
            }
            i++;
        }
        throw new DirectiveParseError(`Unclosed <data name="${name}"> inside <code>`, lineAt(src, openToken.offset), openToken.offset);
    }
    function parseCode(openToken) {
        const lang = openToken.attrs["lang"];
        if (!lang) {
            throw new DirectiveParseError(`<code> directive missing required attribute "lang"`, lineAt(src, openToken.offset), openToken.offset);
        }
        const dataChildren = [];
        while (i < tokens.length) {
            const tok = tokens[i];
            if (tok.kind === "open" && tok.tag === "data") {
                i++;
                dataChildren.push(parseCodeData(tok));
                continue;
            }
            if (tok.kind === "close" && tok.tag === "code") {
                i++;
                const range = {
                    start: openToken.offset,
                    end: tok.offset + tok.raw.length,
                };
                const innerContent = extractInnerContent(src, openToken, tok);
                const fenceRe = /^```[\w]*\n([\s\S]*?)^```/m;
                const fenceMatch = fenceRe.exec(innerContent);
                if (!fenceMatch) {
                    throw new DirectiveParseError(`<code lang="${lang}"> is missing a fenced code block`, lineAt(src, openToken.offset), openToken.offset);
                }
                const codeBody = fenceMatch[1] ?? "";
                return {
                    type: "code",
                    lang,
                    attrs: openToken.attrs,
                    rawOpen: openToken.raw,
                    rawClose: tok.raw,
                    range,
                    applied: openToken.attrs["applied"] === "true",
                    dataChildren,
                    codeBody,
                    innerContent,
                };
            }
            // Skip unknown tokens inside <code> body
            i++;
        }
        throw new DirectiveParseError(`Unclosed <code lang="${lang}"> tag`, lineAt(src, openToken.offset), openToken.offset);
    }
    // ── Top-level loop ────────────────────────────────────────────────────────
    while (i < tokens.length) {
        const tok = tokens[i];
        i++;
        if (tok.kind === "open" && tok.tag === "code") {
            result.push(parseCode(tok));
            continue;
        }
        // Skip non-code top-level tokens
    }
    return result;
}
// ─── Link directive parser ────────────────────────────────────────────────────
/**
 * Parse all top-level `<link>` directives in the source string.
 * Each `<link>` is a flat (non-nesting) directive with attributes:
 *   link  – var key whose resolved value becomes the URL target (required)
 *   type  – URL scheme prefix, e.g. "mailto", "https", "http", "tel" (optional)
 *   text  – display text or var key (optional)
 *   icon  – emoji/icon prefix for the display text (optional)
 */
export function parseLinkDirectives(src) {
    const tokens = tokenize(src);
    const result = [];
    // Collect open and close tokens for "link" in document order
    const opens = [];
    const closes = [];
    for (const tok of tokens) {
        if (tok.tag === "link") {
            if (tok.kind === "open")
                opens.push(tok);
            else
                closes.push(tok);
        }
    }
    // Pair opens with closes in order
    const count = Math.min(opens.length, closes.length);
    for (let idx = 0; idx < count; idx++) {
        const openToken = opens[idx];
        const closeToken = closes[idx];
        const linkKey = openToken.attrs["link"] ?? "";
        const linkType = openToken.attrs["type"] ?? "";
        const text = openToken.attrs["text"] ?? "";
        const icon = openToken.attrs["icon"] ?? "";
        const innerContent = extractInnerContent(src, openToken, closeToken);
        const range = {
            start: openToken.offset,
            end: closeToken.offset + closeToken.raw.length,
        };
        result.push({
            type: "link",
            linkKey,
            linkType,
            text,
            icon,
            innerContent,
            attrs: openToken.attrs,
            rawOpen: openToken.raw,
            rawClose: closeToken.raw,
            range,
            applied: openToken.attrs["applied"] === "true",
        });
    }
    return result;
}
// ─── Helpers ─────────────────────────────────────────────────────────────────
/**
 * Extract the text between the opening and closing comment tags.
 * Strips exactly one leading and one trailing newline if present (mirrors how
 * the legacy resolver handles `replaceDirectiveContent` with block-level
 * content).
 */
function extractInnerContent(src, openToken, closeToken) {
    const afterOpen = openToken.offset + openToken.raw.length;
    const beforeClose = closeToken.offset;
    if (afterOpen >= beforeClose)
        return "";
    let inner = src.slice(afterOpen, beforeClose);
    // Strip surrounding newlines added by replaceDirectiveContent
    if (inner.startsWith("\n\n"))
        inner = inner.slice(2);
    if (inner.endsWith("\n\n"))
        inner = inner.slice(0, -2);
    return inner.trim();
}
//# sourceMappingURL=parser.js.map