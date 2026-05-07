/**
 * Template Directives Parser
 *
 * Parse and render paired HTML-like directives embedded in markdown comments.
 *
 * Syntax (all directives are paired):
 *   Pending:  <!-- <type attr="value"> --><!-- </type> -->
 *   Applied:  <!-- <type attr="value" applied> -->body<!-- </type> -->
 *
 * Directive types:
 *   var      – inline value substitution:  <!-- <var key="org.name"> --><!-- </var> -->
 *   llm      – AI-generated content:       <!-- <llm prompt="Overview"> --><!-- </llm> -->
 *   fragment – include external content:   <!-- <fragment src="submodule@x/y" mode="content"> --><!-- </fragment> -->
 *   i18n     – localised string:           <!-- <i18n ref="pt.global.intro"> --><!-- </i18n> -->
 *   cmr      – embedded CLI output:        <!-- <cmr cmd="org.stats"> --><!-- </cmr> -->
 *   toc      – auto-generated TOC:         <!-- <toc> --><!-- </toc> -->
 */
const BLOCK_TYPES = new Set(["llm", "fragment", "cmr", "toc", "badges"]);
/** Returns true for block-level directives whose body is wrapped with surrounding newlines */
export function isBlockDirective(type) {
    return BLOCK_TYPES.has(type);
}
// ─── Patterns ─────────────────────────────────────────────────────────────────
// Opening tag: <!-- <type attr="value" ...> -->
const OPEN_TAG_PATTERN = /<!--\s*<(var|llm|fragment|i18n|cmr|toc|badges)\b([^>]*?)>\s*-->/g;
// Closing tag: <!-- </type> -->
const CLOSE_TAG_PATTERN = /<!--\s*<\/(var|llm|fragment|i18n|cmr|toc|badges)>\s*-->/g;
// ─── Attribute parser ─────────────────────────────────────────────────────────
/**
 * Parse an HTML-style attribute string.
 * Supports: key="value"  key='value'  barekey
 */
function parseAttrs(attrStr) {
    const attrs = {};
    const RE = /([\w][\w.-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|(\S+)))?/g;
    let m;
    while ((m = RE.exec(attrStr)) !== null) {
        const [, key, dq, sq, bare] = m;
        if (key) {
            const val = dq ?? sq ?? bare;
            attrs[key] = val !== undefined ? val : true;
        }
    }
    return attrs;
}
/** Escape a string for use in a double-quoted HTML-like attribute value */
function escapeAttrValue(value) {
    return value.replace(/"/g, "&quot;");
}
// ─── Internal helpers ─────────────────────────────────────────────────────────
/** Build a fast line-number mapper for a given content string */
function buildLineMapper(content) {
    const offsets = [0];
    for (let i = 0; i < content.length; i++) {
        if (content[i] === "\n")
            offsets.push(i + 1);
    }
    return (idx) => {
        let lo = 0;
        let hi = offsets.length - 1;
        while (lo < hi) {
            const mid = Math.floor((lo + hi + 1) / 2);
            if ((offsets[mid] ?? Infinity) <= idx)
                lo = mid;
            else
                hi = mid - 1;
        }
        return lo + 1;
    };
}
// ─── URL / reference parsers ──────────────────────────────────────────────────
/**
 * Parse a GitHub-style URL
 * Format: github@owner/repo/blob/branch/path#fragment
 */
function parseGitHubUrl(url) {
    // github@owner/repo/blob/branch/path#fragment
    const ghMatch = url.match(/^github@([^/]+)\/([^/]+)\/blob\/([^/]+)\/(.+?)(?:#(.+))?$/);
    if (ghMatch) {
        const [, owner, repo, ref, path, fragment] = ghMatch;
        return {
            provider: "github",
            owner,
            repo,
            ref,
            path: path,
            fragment,
        };
    }
    // https://github.com/owner/repo/blob/branch/path#fragment
    const httpsMatch = url.match(/^https?:\/\/github\.com\/([^/]+)\/([^/]+)\/blob\/([^/]+)\/(.+?)(?:#(.+))?$/);
    if (httpsMatch) {
        const [, owner, repo, ref, path, fragment] = httpsMatch;
        return {
            provider: "github",
            owner,
            repo,
            ref,
            path: path,
            fragment,
        };
    }
    return null;
}
/**
 * Parse a submodule reference.
 * Format: submodule@name/path/to/file#fragment
 */
function parseSubmodulePath(url) {
    const match = url.match(/^submodule@(.+?)(?:#(.+))?$/);
    if (!match)
        return null;
    const [, path, fragment] = match;
    return {
        provider: "submodule",
        path: path,
        fragment,
        mode: "section",
    };
}
/**
 * Parse a local file path.
 * Legacy: file.content@./path or local.header@./path (mode embedded in source)
 * New: ./path with mode as a separate attribute
 */
function parseLocalPath(url) {
    const typedMatch = url.match(/^(?:file|local)(?:\.(section|content|header))?@(\.?\/[^#]+)(?:#(.+))?$/);
    if (typedMatch) {
        const [, mode, path, fragment] = typedMatch;
        return {
            provider: "local",
            path: path,
            fragment,
            mode: mode ?? "section",
        };
    }
    const match = url.match(/^(\.?\/[^#]+)(?:#(.+))?$/);
    if (match) {
        const [, path, fragment] = match;
        return { provider: "local", path: path, fragment, mode: "section" };
    }
    return null;
}
/**
 * Parse a fragment source URL (handles all providers and legacy mode-embedded formats)
 */
function parseFragmentSource(source) {
    const submoduleParsed = parseSubmodulePath(source);
    if (submoduleParsed)
        return submoduleParsed;
    const ghParsed = parseGitHubUrl(source);
    if (ghParsed)
        return ghParsed;
    if (source.startsWith("github@") ||
        source.startsWith("https://github.com/") ||
        source.startsWith("http://github.com/")) {
        return {
            provider: "invalid",
            path: source,
            parseError: "Invalid GitHub fragment format. Use github@owner/repo/blob/branch/path#anchor or https://github.com/owner/repo/blob/branch/path#anchor",
        };
    }
    const localParsed = parseLocalPath(source);
    if (localParsed)
        return localParsed;
    return { provider: "local", path: source };
}
/**
 * Parse a CMR command string.
 * Format: group.subcommand  or  group.subcommand[key=value,key2=value2]
 * Validates that group and subcommand are non-empty.
 * Throws if cmd is malformed.
 */
function parseCmrCommand(command) {
    if (!command || typeof command !== "string" || command.trim().length === 0) {
        throw new Error(`Invalid CMR command: empty or malformed cmd attribute`);
    }
    const bracketMatch = command.match(/^([^[]+)(?:\[([^\]]*)\])?$/);
    const dotCommand = bracketMatch?.[1] ?? command;
    const paramStr = bracketMatch?.[2];
    const parts = dotCommand.split(".");
    const group = parts[0]?.trim() ?? "";
    const subcommand = parts.slice(1).join(".").trim() || "";
    // Validate that both group and subcommand are present and non-empty
    if (!group || !subcommand) {
        throw new Error(`Invalid CMR command "${command}": expected format "group.subcommand[params]", ` +
            `got group="${group}", subcommand="${subcommand}"`);
    }
    const params = {};
    if (paramStr) {
        for (const pair of paramStr.split(",")) {
            const [key, ...valueParts] = pair.split("=");
            if (!key)
                continue;
            const normalizedKey = key.trim();
            const normalizedValue = valueParts.join("=").trim();
            if (valueParts.length === 0) {
                // Support flag-style params such as [json] as shorthand for output=json.
                if (normalizedKey === "json") {
                    params.output = "json";
                }
                else {
                    params[normalizedKey] = "true";
                }
            }
            else {
                params[normalizedKey] = normalizedValue;
            }
        }
    }
    return { group, subcommand, params };
}
/**
 * Parse an i18n reference string.
 * Format: locale.file.key or locale.file.key.subkey.etc
 */
function parseI18nReference(reference) {
    const parts = reference.split(".");
    if (parts.length < 3)
        return null;
    const locale = parts[0];
    const file = parts[1];
    const key = parts.slice(2).join(".");
    return {
        parsed: { locale, file, key },
        filePath: `docs/lang/${locale}/${file}.json`,
    };
}
/** Build a TemplateDirective node from parsed tag components */
function buildDirective(type, attrs, applied, line, rawOpen, rawClose, innerContent) {
    switch (type) {
        case "llm": {
            const prompt = typeof attrs["prompt"] === "string" ? attrs["prompt"] : "";
            return { type, prompt, applied, line, rawOpen, rawClose, innerContent };
        }
        case "var": {
            const key = typeof attrs["key"] === "string" ? attrs["key"] : "";
            if (!key)
                return null;
            return { type, key, applied, line, rawOpen, rawClose, innerContent };
        }
        case "cmr": {
            const cmd = typeof attrs["cmd"] === "string" ? attrs["cmd"] : "";
            if (!cmd)
                return null;
            let parsed;
            try {
                parsed = parseCmrCommand(cmd);
            }
            catch (error) {
                // Invalid cmd format: skip this directive
                return null;
            }
            return { type, command: cmd, parsed, applied, line, rawOpen, rawClose, innerContent };
        }
        case "toc": {
            return { type, applied, line, rawOpen, rawClose, innerContent };
        }
        case "i18n": {
            const ref = typeof attrs["ref"] === "string" ? attrs["ref"] : "";
            if (!ref)
                return null;
            const i18nParsed = parseI18nReference(ref);
            if (!i18nParsed)
                return null;
            return {
                type,
                reference: ref,
                parsed: i18nParsed.parsed,
                filePath: i18nParsed.filePath,
                applied,
                line,
                rawOpen,
                rawClose,
                innerContent,
            };
        }
        case "fragment": {
            const src = typeof attrs["src"] === "string" ? attrs["src"] : "";
            if (!src)
                return null;
            const parsed = parseFragmentSource(src) ?? { provider: "invalid", path: src };
            // Mode attribute overrides any mode embedded in the source string
            const modeAttr = typeof attrs["mode"] === "string" ? attrs["mode"] : undefined;
            if (modeAttr)
                parsed.mode = modeAttr;
            return { type, source: src, parsed, applied, line, rawOpen, rawClose, innerContent };
        }
        case "badges": {
            const provider = typeof attrs["provider"] === "string" ? attrs["provider"] : "shields.io";
            const name = typeof attrs["name"] === "string" ? attrs["name"] : "";
            if (!name)
                return null;
            const layoutAttr = attrs["layout"];
            const layout = layoutAttr === "inline" ? "inline" : "block";
            const RESERVED_ATTRS = new Set(["provider", "name", "applied", "layout"]);
            const overrides = {};
            for (const [k, v] of Object.entries(attrs)) {
                if (!RESERVED_ATTRS.has(k) && typeof v === "string") {
                    overrides[k] = v;
                }
            }
            return { type, provider, name, overrides, layout, applied, line, rawOpen, rawClose, innerContent };
        }
    }
}
// ─── Public parser ────────────────────────────────────────────────────────────
/**
 * Parse all template directives from markdown content.
 * Returns directives in document order.
 */
export function parseTemplateDirectives(content) {
    const getLine = buildLineMapper(content);
    const opens = [];
    const closes = [];
    OPEN_TAG_PATTERN.lastIndex = 0;
    let m;
    while ((m = OPEN_TAG_PATTERN.exec(content)) !== null) {
        opens.push({
            type: m[1],
            attrsStr: (m[2] ?? "").trim(),
            raw: m[0],
            index: m.index,
            line: getLine(m.index),
        });
    }
    CLOSE_TAG_PATTERN.lastIndex = 0;
    while ((m = CLOSE_TAG_PATTERN.exec(content)) !== null) {
        closes.push({
            type: m[1],
            raw: m[0],
            index: m.index,
        });
    }
    const directives = [];
    const usedCloseIndices = new Set();
    for (const open of opens) {
        // Find the nearest unused close tag of the same type after this open tag
        const close = closes.find((c) => c.type === open.type &&
            c.index > open.index &&
            !usedCloseIndices.has(c.index));
        if (!close)
            continue; // malformed — no matching close tag
        usedCloseIndices.add(close.index);
        const innerContent = content.slice(open.index + open.raw.length, close.index);
        const attrs = parseAttrs(open.attrsStr);
        const applied = "applied" in attrs;
        const directive = buildDirective(open.type, attrs, applied, open.line, open.raw, close.raw, innerContent);
        if (directive)
            directives.push(directive);
    }
    return directives;
}
// ─── Find helpers ─────────────────────────────────────────────────────────────
/** Find all fragment directives in content */
export function findFragments(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "fragment");
}
/** Find all LLM directives in content */
export function findLLMDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "llm");
}
/** Find only pending (not yet applied) LLM directives */
export function findPendingLLMDirectives(content) {
    return findLLMDirectives(content).filter((d) => !d.applied);
}
/** Find all i18n directives in content */
export function findI18nDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "i18n");
}
/** Find all CMR directives in content */
export function findCmrDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "cmr");
}
/** Find only pending (not yet applied) CMR directives */
export function findPendingCmrDirectives(content) {
    return findCmrDirectives(content).filter((d) => !d.applied);
}
/** Find all TOC directives in content */
export function findTocDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "toc");
}
/** Find only pending (not yet applied) TOC directives */
export function findPendingTocDirectives(content) {
    return findTocDirectives(content).filter((d) => !d.applied);
}
/** Find all badges directives in content */
export function findBadgesDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "badges");
}
/** Find all pending (unapplied) badges directives in content */
export function findPendingBadgesDirectives(content) {
    return findBadgesDirectives(content).filter((d) => !d.applied);
}
/** Find all var directives in content */
export function findVarDirectives(content) {
    return parseTemplateDirectives(content).filter((d) => d.type === "var");
}
/** Find only pending (not yet applied) var directives */
export function findPendingVarDirectives(content) {
    return findVarDirectives(content).filter((d) => !d.applied);
}
/**
 * Returns true when a var directive's open tag sits inside a Markdown URL.
 *
 * A Markdown URL is the content between `(` and `)` in `[text](url)` or
 * `[![alt](img-url)](link-url)`.  HTML comment tags inside a URL break
 * most Markdown renderers, so var directives in that position should have
 * their wrapper stripped (see `replaceDirectiveContent` with `stripWrapper`).
 */
export function isVarDirectiveInUrl(content, directive) {
    const openIdx = content.indexOf(directive.rawOpen);
    if (openIdx < 0)
        return false;
    // Find the start of the line containing openIdx
    const lineStart = content.lastIndexOf("\n", openIdx - 1) + 1;
    const lineEnd = content.indexOf("\n", openIdx);
    const line = content.slice(lineStart, lineEnd < 0 ? content.length : lineEnd);
    const posInLine = openIdx - lineStart;
    // Look backwards from the directive position on this line for an open paren
    // that is not yet closed — that means we are inside a URL argument.
    const before = line.slice(0, posInLine);
    const lastOpen = before.lastIndexOf("(");
    return lastOpen >= 0 && !before.slice(lastOpen + 1).includes(")");
}
// ─── Replacement helper ───────────────────────────────────────────────────────
/**
 * Replace the inner content of a paired directive in the document.
 *
 * Locates rawOpen and rawClose in content and replaces everything between
 * them with newBody. When markApplied is true, adds the `applied` attribute
 * to the open tag if not already present.
 */
export function replaceDirectiveContent(content, directive, newBody, opts) {
    const { rawOpen, rawClose } = directive;
    const openIdx = content.indexOf(rawOpen);
    if (openIdx < 0)
        return content;
    const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
    if (closeIdx < 0)
        return content;
    if (opts?.stripWrapper) {
        // Remove the HTML comment wrapper entirely — only the value remains.
        // Used when the directive is inside a Markdown URL where comment tags
        // break the URL parser.
        return (content.slice(0, openIdx) +
            newBody +
            content.slice(closeIdx + rawClose.length));
    }
    let open = rawOpen;
    if (opts?.markApplied && !/\bapplied\b/.test(rawOpen)) {
        // Insert `applied` before the closing `> -->` of the open tag
        open = rawOpen.replace(/\s*>\s*-->\s*$/, " applied> -->");
    }
    return (content.slice(0, openIdx) +
        open +
        newBody +
        rawClose +
        content.slice(closeIdx + rawClose.length));
}
// ─── Directive builders ───────────────────────────────────────────────────────
/** Build an opening tag string */
function buildOpenTag(type, attrs) {
    const parts = Object.entries(attrs).map(([k, v]) => `${k}="${escapeAttrValue(v)}"`);
    return parts.length > 0
        ? `<!-- <${type} ${parts.join(" ")}> -->`
        : `<!-- <${type}> -->`;
}
/** Build a closing tag string */
function buildCloseTag(type) {
    return `<!-- </${type}> -->`;
}
/** Build a pending (unapplied) directive block: open immediately followed by close */
function buildPendingBlock(type, attrs) {
    return `${buildOpenTag(type, attrs)}${buildCloseTag(type)}`;
}
/** Build a pending var directive */
export function buildPendingVarDirective(key) {
    return buildPendingBlock("var", { key });
}
/** Build a pending LLM directive */
export function buildPendingLLMDirective(prompt) {
    return buildPendingBlock("llm", { prompt });
}
/** Build a pending fragment directive */
export function buildPendingFragmentDirective(src, mode) {
    const attrs = { src };
    if (mode && mode !== "section")
        attrs["mode"] = mode;
    return buildPendingBlock("fragment", attrs);
}
/** Build a pending i18n directive */
export function buildPendingI18nDirective(ref) {
    return buildPendingBlock("i18n", { ref });
}
/** Build a pending CMR directive */
export function buildPendingCmrDirective(cmd) {
    return buildPendingBlock("cmr", { cmd });
}
/** Build a pending TOC directive */
export function buildPendingTocDirective() {
    return buildPendingBlock("toc", {});
}
/**
 * Build a complete applied LLM directive block (for tag generation / direct insertion).
 * Wraps body with the applied open tag and close tag.
 */
export function buildAppliedLLMBlock(prompt, body) {
    const open = `<!-- <llm prompt="${escapeAttrValue(prompt)}" applied> -->`;
    const close = `<!-- </llm> -->`;
    return `${open}\n\n${body}\n\n${close}`;
}
/**
 * Build a complete applied CMR directive block.
 * Wraps body with the applied open tag and close tag.
 */
export function buildAppliedCmrBlock(cmd, body) {
    const open = `<!-- <cmr cmd="${escapeAttrValue(cmd)}" applied> -->`;
    const close = `<!-- </cmr> -->`;
    return `${open}\n\n${body}\n\n${close}`;
}
// ─── GitHub raw URL builder ───────────────────────────────────────────────────
/**
 * Build a GitHub raw content URL from a parsed fragment directive.
 */
export function buildGitHubRawUrl(parsed) {
    if (parsed.provider !== "github" || !parsed.owner || !parsed.repo) {
        return null;
    }
    const ref = parsed.ref ?? "main";
    return `https://raw.githubusercontent.com/${parsed.owner}/${parsed.repo}/${ref}/${parsed.path}`;
}
//# sourceMappingURL=template-directives.js.map