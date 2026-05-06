/**
 * Shared markdown rendering utilities for directive handlers
 */
/**
 * Render a GFM pipe table
 */
export function mdTable(headers, rows) {
    const headerRow = `| ${headers.join(" | ")} |`;
    const separatorRow = `| ${headers.map(() => "---").join(" | ")} |`;
    const dataRows = rows.map((row) => `| ${row.join(" | ")} |`);
    return [headerRow, separatorRow, ...dataRows].join("\n");
}
/**
 * Render key-value markdown stats
 */
export function mdStats(stats) {
    return Object.entries(stats)
        .map(([key, value]) => `- **${key}**: ${value}`)
        .join("\n");
}
//# sourceMappingURL=utils.js.map