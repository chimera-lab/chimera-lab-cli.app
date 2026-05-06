/**
 * Console utilities
 *
 * Chalk-based output formatting.
 */
import chalk from "chalk";
import { renderEmojiText } from "@chimera-lab/core";
const ANSI_PATTERN = /\u001b\[[0-9;]*m/g;
function stripAnsi(value) {
    return value.replace(ANSI_PATTERN, "");
}
function visibleLength(value) {
    return stripAnsi(value).length;
}
function fitColumnWidths(widths, separator) {
    const terminalWidth = process.stdout.columns ?? 120;
    const separatorWidth = separator.length * Math.max(0, widths.length - 1);
    const availableWidth = Math.max(40, terminalWidth - separatorWidth);
    const totalWidth = widths.reduce((sum, width) => sum + width, 0);
    if (totalWidth <= availableWidth) {
        return widths;
    }
    const minWidth = 12;
    const scaled = widths.map((width) => Math.max(minWidth, Math.floor((width / totalWidth) * availableWidth)));
    let currentWidth = scaled.reduce((sum, width) => sum + width, 0);
    while (currentWidth > availableWidth) {
        const index = scaled.findIndex((width) => width > minWidth);
        if (index === -1) {
            break;
        }
        const current = scaled[index];
        if (current === undefined) {
            break;
        }
        scaled[index] = current - 1;
        currentWidth -= 1;
    }
    while (currentWidth < availableWidth) {
        let targetIndex = 0;
        for (let i = 1; i < scaled.length; i++) {
            const candidate = scaled[i];
            const target = scaled[targetIndex];
            if (candidate !== undefined && target !== undefined && candidate > target) {
                targetIndex = i;
            }
        }
        const target = scaled[targetIndex];
        if (target === undefined) {
            break;
        }
        scaled[targetIndex] = target + 1;
        currentWidth += 1;
    }
    return scaled;
}
function formatCell(value, width) {
    const renderedValue = renderEmojiText(value);
    const plainValue = stripAnsi(renderedValue);
    const plainLength = plainValue.length;
    if (plainLength <= width) {
        return renderedValue + " ".repeat(width - plainLength);
    }
    if (width <= 1) {
        return "…";
    }
    return `${plainValue.slice(0, Math.max(0, width - 1))}…`;
}
/**
 * Output helpers
 */
export const output = {
    success: (message) => {
        console.log(chalk.green(renderEmojiText(":check_mark:")), renderEmojiText(message));
    },
    error: (message) => {
        console.error(chalk.red(renderEmojiText(":cross_mark:")), renderEmojiText(message));
    },
    warning: (message) => {
        console.warn(chalk.yellow(renderEmojiText(":warning:")), renderEmojiText(message));
    },
    info: (message) => {
        console.log(chalk.blue(renderEmojiText(":information_source:")), renderEmojiText(message));
    },
    heading: (message) => {
        console.log(chalk.bold.cyan(renderEmojiText(message)));
    },
    dim: (message) => {
        console.log(chalk.dim(renderEmojiText(message)));
    },
    list: (items, prefix = ":small_blue_diamond:") => {
        for (const item of items) {
            console.log(chalk.dim(renderEmojiText(prefix)), renderEmojiText(item));
        }
    },
};
/**
 * Format table row
 */
export function formatRow(columns, widths, separator = "  ") {
    return columns
        .map((col, i) => {
        const width = widths[i] ?? 20;
        return formatCell(col, width);
    })
        .join(separator);
}
/**
 * Print a simple table
 */
export function printTable(headers, rows, widths) {
    const desiredWidths = widths ??
        headers.map((h, i) => {
            const maxContent = Math.max(visibleLength(h), ...rows.map((r) => visibleLength(r[i] ?? "")));
            return Math.min(maxContent, 50);
        });
    const columnWidths = fitColumnWidths(desiredWidths, "  ");
    // Header
    console.log(chalk.bold(formatRow(headers, columnWidths)));
    console.log(chalk.dim("─".repeat(columnWidths.reduce((a, b) => a + b + 2, 0))));
    // Rows
    for (const row of rows) {
        console.log(formatRow(row, columnWidths));
    }
}
/**
 * Status icons
 */
export const icons = {
    check: chalk.green(renderEmojiText(":check_mark:")),
    cross: chalk.red(renderEmojiText(":cross_mark:")),
    warning: chalk.yellow(renderEmojiText(":warning:")),
    info: chalk.blue(renderEmojiText(":information_source:")),
    arrow: chalk.cyan(renderEmojiText(":arrow_right:")),
    bullet: chalk.dim(renderEmojiText(":small_blue_diamond:")),
};
export function exitWithError(message, code = 1) {
    output.error(message);
    process.exit(code);
}
export function failAndExit(spinner, message, code = 1) {
    spinner.fail(message);
    process.exit(code);
}
//# sourceMappingURL=console.js.map