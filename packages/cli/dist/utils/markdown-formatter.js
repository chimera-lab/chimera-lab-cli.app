/**
 * Markdown formatters
 *
 * Clean GFM output for --output md across CLI commands.
 */
import { renderEmojiText } from "@chimera-lab/core";
/** Produce a GFM pipe table with header separator row. */
export function renderMarkdownTable(headers, rows) {
    const render = (v) => renderEmojiText(v);
    const headerRow = `| ${headers.map(render).join(" | ")} |`;
    const separatorRow = `| ${headers.map(() => "---").join(" | ")} |`;
    const dataRows = rows.map((row) => `| ${row.map(render).join(" | ")} |`);
    return [headerRow, separatorRow, ...dataRows].join("\n");
}
/** Produce an indented tree using markdown-safe characters. */
export function renderMarkdownTree(nodes) {
    const lines = nodes.map((node) => {
        const indent = "  ".repeat(node.level);
        const icon = node.icon
            ? renderEmojiText(node.icon)
            : node.suffix === ".topic"
                ? "📚"
                : "📁";
        const suffix = node.suffix ? ` (${node.suffix})` : "";
        return `${indent}${icon} **${renderEmojiText(node.name)}**${suffix}`;
    });
    return lines.join("\n");
}
/** Produce a bullet or ordered list. */
export function renderMarkdownList(items, ordered = false) {
    return items
        .map((item, i) => {
        const prefix = ordered ? `${i + 1}.` : "-";
        return `${prefix} ${renderEmojiText(item)}`;
    })
        .join("\n");
}
/** Produce a key-value list. */
export function renderMarkdownStats(stats) {
    return Object.entries(stats)
        .map(([key, value]) => `- **${renderEmojiText(key)}**: ${renderEmojiText(String(value))}`)
        .join("\n");
}
/** Produce a detail card as a definition-style block. */
export function renderMarkdownCard(fields) {
    if (fields.length === 0) {
        return "";
    }
    const [first, ...rest] = fields;
    const heading = `### ${renderEmojiText(first.label)}\n${renderEmojiText(first.value)}`;
    if (rest.length === 0) {
        return heading;
    }
    const table = renderMarkdownTable(["Field", "Value"], rest.map((f) => [f.label, f.value]));
    return `${heading}\n\n${table}`;
}
//# sourceMappingURL=markdown-formatter.js.map