/**
 * Markdown renderer
 *
 * Terminal-styled markdown rendering using markdown-it AST and chalk.
 */
import chalk from "chalk";
import { getASTParser, renderEmojiText } from "@chimera-lab/core";
/** Render markdown content as chalk-styled terminal output. */
export function renderMarkdownToTerminal(markdown, options = {}) {
    const width = options.width ?? process.stdout.columns ?? 80;
    const showDirectives = options.showDirectives !== false;
    const parser = getASTParser();
    const tokens = parser.parse(markdown);
    const lines = [];
    const ctx = {
        width,
        showDirectives,
        indent: 0,
        listDepth: 0,
        orderedCounters: [],
        colors: options.colors ?? {},
    };
    renderTokens(tokens, lines, ctx);
    return lines.join("\n");
}
function renderTokens(tokens, lines, ctx) {
    let i = 0;
    while (i < tokens.length) {
        const token = tokens[i];
        switch (token.type) {
            case "heading_open": {
                const inlineToken = tokens[i + 1];
                const text = inlineToken ? renderInline(inlineToken) : "";
                const rendered = renderEmojiText(text);
                if (token.tag === "h1") {
                    const h1Style = getStyle(ctx, "h1", chalk.bold.cyan);
                    lines.push(h1Style(rendered));
                    lines.push(h1Style("═".repeat(Math.min(stripAnsi(rendered).length, ctx.width))));
                }
                else if (token.tag === "h2") {
                    const h2Style = getStyle(ctx, "h2", chalk.bold);
                    lines.push(h2Style(rendered));
                    lines.push(h2Style("─".repeat(Math.min(stripAnsi(rendered).length, ctx.width))));
                }
                else {
                    lines.push(getStyle(ctx, "h3", chalk.dim.bold)(rendered));
                }
                lines.push("");
                // skip inline + heading_close
                i += 3;
                break;
            }
            case "paragraph_open": {
                const inlineToken = tokens[i + 1];
                if (inlineToken) {
                    const text = renderInline(inlineToken);
                    const indentStr = "  ".repeat(ctx.indent);
                    lines.push(indentStr + renderEmojiText(text));
                }
                lines.push("");
                // skip inline + paragraph_close
                i += 3;
                break;
            }
            case "fence":
            case "code_block": {
                if (token.type === "fence" && token.info) {
                    lines.push(chalk.dim(`[${token.info.trim()}]`));
                }
                const codeStyle = getStyle(ctx, "code", chalk.gray);
                const codeLines = token.content.replace(/\n$/, "").split("\n");
                for (const line of codeLines) {
                    lines.push(codeStyle("│ " + line));
                }
                lines.push("");
                i++;
                break;
            }
            case "bullet_list_open": {
                ctx.listDepth++;
                i++;
                break;
            }
            case "bullet_list_close": {
                ctx.listDepth--;
                if (ctx.listDepth === 0)
                    lines.push("");
                i++;
                break;
            }
            case "ordered_list_open": {
                ctx.listDepth++;
                ctx.orderedCounters.push(0);
                i++;
                break;
            }
            case "ordered_list_close": {
                ctx.listDepth--;
                ctx.orderedCounters.pop();
                if (ctx.listDepth === 0)
                    lines.push("");
                i++;
                break;
            }
            case "list_item_open": {
                ctx.indent = ctx.listDepth;
                const indentStr = "  ".repeat(ctx.listDepth);
                // Determine if parent is ordered
                const counterIdx = ctx.orderedCounters.length - 1;
                if (counterIdx >= 0) {
                    ctx.orderedCounters[counterIdx]++;
                    const num = ctx.orderedCounters[counterIdx];
                    // Look ahead for inline content
                    const inlineToken = tokens[i + 1];
                    if (inlineToken?.type === "paragraph_open") {
                        const contentToken = tokens[i + 2];
                        if (contentToken) {
                            const text = renderInline(contentToken);
                            lines.push(indentStr + `${num}. ` + renderEmojiText(text));
                        }
                        // skip paragraph_open, inline, paragraph_close
                        i += 4;
                    }
                    else if (inlineToken?.type === "inline") {
                        const text = renderInline(inlineToken);
                        lines.push(indentStr + `${num}. ` + renderEmojiText(text));
                        i += 2;
                    }
                    else {
                        i++;
                    }
                }
                else {
                    // Bullet list
                    const inlineToken = tokens[i + 1];
                    if (inlineToken?.type === "paragraph_open") {
                        const contentToken = tokens[i + 2];
                        if (contentToken) {
                            const text = renderInline(contentToken);
                            lines.push(indentStr + "• " + renderEmojiText(text));
                        }
                        // skip paragraph_open, inline, paragraph_close
                        i += 4;
                    }
                    else if (inlineToken?.type === "inline") {
                        const text = renderInline(inlineToken);
                        lines.push(indentStr + "• " + renderEmojiText(text));
                        i += 2;
                    }
                    else {
                        i++;
                    }
                }
                break;
            }
            case "list_item_close": {
                ctx.indent = Math.max(0, ctx.listDepth - 1);
                i++;
                break;
            }
            case "blockquote_open": {
                ctx.indent++;
                i++;
                break;
            }
            case "blockquote_close": {
                ctx.indent = Math.max(0, ctx.indent - 1);
                lines.push("");
                i++;
                break;
            }
            case "table_open": {
                const tableResult = collectTable(tokens, i);
                renderTable(tableResult.headers, tableResult.rows, lines, ctx);
                lines.push("");
                i = tableResult.endIndex + 1;
                break;
            }
            case "hr": {
                lines.push(getStyle(ctx, "hr", chalk.dim)("─".repeat(ctx.width)));
                lines.push("");
                i++;
                break;
            }
            case "html_block": {
                if (ctx.showDirectives) {
                    const styled = styleDirective(token.content.trim(), ctx);
                    if (styled !== null) {
                        lines.push(styled);
                        lines.push("");
                        i++;
                        break;
                    }
                }
                // Non-directive HTML — pass through dimmed
                lines.push(chalk.dim(token.content.trim()));
                lines.push("");
                i++;
                break;
            }
            default: {
                // Unknown tokens: output content if present
                if (token.content) {
                    lines.push(renderEmojiText(token.content));
                }
                i++;
                break;
            }
        }
    }
}
/** Render an inline token's children into a styled string. */
function renderInline(token) {
    if (!token.children || token.children.length === 0) {
        return token.content;
    }
    let result = "";
    let i = 0;
    const children = token.children;
    while (i < children.length) {
        const child = children[i];
        switch (child.type) {
            case "text":
                result += child.content;
                break;
            case "strong_open": {
                const { text, endIndex } = collectUntil(children, i + 1, "strong_close");
                result += chalk.bold(text);
                i = endIndex;
                break;
            }
            case "em_open": {
                const { text, endIndex } = collectUntil(children, i + 1, "em_close");
                result += chalk.italic(text);
                i = endIndex;
                break;
            }
            case "code_inline":
                result += chalk.gray("`" + child.content + "`");
                break;
            case "link_open": {
                const href = child.attrGet("href") ?? "";
                const { text, endIndex } = collectUntil(children, i + 1, "link_close");
                result += chalk.underline.blue(text);
                if (href) {
                    result += " " + chalk.dim(`(${href})`);
                }
                i = endIndex;
                break;
            }
            case "softbreak":
                result += "\n";
                break;
            case "hardbreak":
                result += "\n";
                break;
            case "image": {
                const alt = child.content || child.attrGet("alt") || "image";
                const src = child.attrGet("src") ?? "";
                result += chalk.dim(`[${alt}]`);
                if (src) {
                    result += " " + chalk.dim(`(${src})`);
                }
                break;
            }
            case "html_inline": {
                result += chalk.dim(child.content);
                break;
            }
            default:
                result += child.content;
                break;
        }
        i++;
    }
    return result;
}
/** Collect text from inline children until a closing token type. */
function collectUntil(children, startIndex, closeType) {
    let text = "";
    let i = startIndex;
    while (i < children.length) {
        const child = children[i];
        if (child.type === closeType) {
            return { text, endIndex: i };
        }
        // Recurse for nested formatting
        if (child.type === "code_inline") {
            text += chalk.gray("`" + child.content + "`");
        }
        else {
            text += child.content;
        }
        i++;
    }
    return { text, endIndex: i - 1 };
}
/** Collect table headers and rows from the token stream. */
function collectTable(tokens, startIndex) {
    const headers = [];
    const rows = [];
    let currentRow = [];
    let inHeader = false;
    let inBody = false;
    let i = startIndex + 1; // skip table_open
    while (i < tokens.length) {
        const token = tokens[i];
        if (token.type === "table_close") {
            return { headers, rows, endIndex: i };
        }
        switch (token.type) {
            case "thead_open":
                inHeader = true;
                break;
            case "thead_close":
                inHeader = false;
                break;
            case "tbody_open":
                inBody = true;
                break;
            case "tbody_close":
                inBody = false;
                break;
            case "tr_open":
                currentRow = [];
                break;
            case "tr_close":
                if (inHeader) {
                    headers.push(...currentRow);
                }
                else if (inBody) {
                    rows.push(currentRow);
                }
                break;
            case "th_open":
            case "td_open":
                break;
            case "th_close":
            case "td_close":
                break;
            case "inline": {
                const text = renderInline(token);
                currentRow.push(text);
                break;
            }
        }
        i++;
    }
    return { headers, rows, endIndex: i - 1 };
}
/** Render a table with chalk styles. */
function renderTable(headers, rows, lines, ctx) {
    if (headers.length === 0)
        return;
    // Compute column widths
    const colWidths = headers.map((h, i) => {
        const contentLens = rows.map((r) => stripAnsi(r[i] ?? "").length);
        return Math.min(Math.max(stripAnsi(h).length, ...contentLens), Math.floor(ctx.width / headers.length));
    });
    const pad = (text, width) => {
        const len = stripAnsi(text).length;
        return len >= width ? text : text + " ".repeat(width - len);
    };
    // Header row
    const headerStyle = getStyle(ctx, "table.header", chalk.bold);
    const headerRow = headers.map((h, i) => pad(headerStyle(h), colWidths[i])).join("  ");
    lines.push(headerRow);
    // Separator
    const separator = colWidths.map((w) => "─".repeat(w)).join("  ");
    lines.push(chalk.dim(separator));
    // Data rows
    for (const row of rows) {
        const formatted = headers.map((_, i) => pad(row[i] ?? "", colWidths[i])).join("  ");
        lines.push(formatted);
    }
}
/** Style a chimera-lab directive HTML comment. */
function styleDirective(content, ctx) {
    if (/<!--\s*cmr:/.test(content)) {
        return getStyle(ctx, "directive.cmr", chalk.magenta)(content);
    }
    if (/<!--\s*fragment[<(]/.test(content)) {
        return getStyle(ctx, "directive.fragment", chalk.yellow)(content);
    }
    if (/<!--\s*llm[<(]/.test(content)) {
        return getStyle(ctx, "directive.llm", chalk.green)(content);
    }
    if (/<!--\s*i18n[<(]/.test(content)) {
        return getStyle(ctx, "directive.i18n", chalk.blue)(content);
    }
    return null;
}
const ANSI_PATTERN = /\u001b\[[0-9;]*m/g;
function stripAnsi(value) {
    return value.replace(ANSI_PATTERN, "");
}
/** Resolve a chalk method chain string (e.g. "bold.cyan") to a chalk styling function. */
function resolveColor(chain) {
    try {
        let style = chalk;
        for (const method of chain.split(".")) {
            const obj = style;
            if (typeof style === "function" && method in obj) {
                style = obj[method];
            }
            else {
                return null;
            }
        }
        return typeof style === "function" ? style : null;
    }
    catch {
        return null;
    }
}
/** Get styling function: user override from settings, or fallback default. */
function getStyle(ctx, element, fallback) {
    const override = ctx.colors[element];
    if (override) {
        const resolved = resolveColor(override);
        if (resolved)
            return resolved;
    }
    return fallback;
}
//# sourceMappingURL=markdown-renderer.js.map