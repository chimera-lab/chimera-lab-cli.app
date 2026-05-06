/**
 * Table Format Rule
 *
 * Validates GFM table structure and formatting.
 */
import { BaseRule } from "../base.js";
function parseTables(content) {
    const lines = content.split("\n");
    const tables = [];
    let currentTable = null;
    let i = 0;
    while (i < lines.length) {
        const line = lines[i];
        const trimmed = line.trim();
        // Check if line looks like a table row
        if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
            // Parse cells
            const cells = trimmed
                .slice(1, -1)
                .split("|")
                .map((c) => c.trim());
            // Check if separator row
            const isSeparator = cells.length > 0 && cells.every((c) => /^:?-+:?$/.test(c));
            if (currentTable === null && !isSeparator) {
                // Start new table
                currentTable = {
                    startLine: i + 1,
                    rows: [],
                    columnCount: cells.length,
                };
            }
            if (currentTable !== null) {
                currentTable.rows.push({
                    line: i + 1,
                    cells,
                    isSeparator,
                });
            }
        }
        else {
            // End current table if any
            if (currentTable !== null && currentTable.rows.length >= 2) {
                tables.push(currentTable);
            }
            currentTable = null;
        }
        i++;
    }
    // Don't forget the last table
    if (currentTable !== null && currentTable.rows.length >= 2) {
        tables.push(currentTable);
    }
    return tables;
}
export class TableFormatRule extends BaseRule {
    name = "table-format";
    description = "Validate GFM table structure and formatting";
    category = "formatting";
    defaultSeverity = "error";
    check(context) {
        const issues = [];
        const { document } = context;
        const tables = parseTables(document.content);
        for (const table of tables) {
            // Check minimum rows (header + separator)
            if (table.rows.length < 2) {
                continue;
            }
            // Check separator row (should be second row)
            const separatorRow = table.rows[1];
            if (!separatorRow || !separatorRow.isSeparator) {
                issues.push(this.createIssue("Table separator row must contain at least 3 dashes per column (e.g., | --- |)", separatorRow?.line ?? table.startLine + 1, {
                    context: { rowContent: separatorRow?.cells ?? [] },
                }));
                continue; // Can't validate further without proper separator
            }
            // Check consistent column counts
            const expectedCols = table.columnCount;
            for (const row of table.rows) {
                if (row.cells.length !== expectedCols) {
                    issues.push(this.createIssue(`Inconsistent column count: expected ${expectedCols}, got ${row.cells.length}`, row.line, {
                        context: {
                            expectedCols,
                            actualCols: row.cells.length,
                            rowCells: row.cells,
                        },
                    }));
                }
            }
        }
        return issues;
    }
}
//# sourceMappingURL=table-format.js.map