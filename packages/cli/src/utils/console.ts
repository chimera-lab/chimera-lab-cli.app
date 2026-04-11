/**
 * Console utilities
 *
 * Chalk-based output formatting.
 */

import chalk from "chalk";

/**
 * Output helpers
 */
export const output = {
  success: (message: string): void => {
    console.log(chalk.green("✓"), message);
  },

  error: (message: string): void => {
    console.error(chalk.red("✗"), message);
  },

  warning: (message: string): void => {
    console.warn(chalk.yellow("⚠"), message);
  },

  info: (message: string): void => {
    console.log(chalk.blue("ℹ"), message);
  },

  heading: (message: string): void => {
    console.log(chalk.bold.cyan(message));
  },

  dim: (message: string): void => {
    console.log(chalk.dim(message));
  },

  list: (items: string[], prefix = "•"): void => {
    for (const item of items) {
      console.log(chalk.dim(prefix), item);
    }
  },
};

/**
 * Format table row
 */
export function formatRow(
  columns: string[],
  widths: number[],
  separator = "  "
): string {
  return columns
    .map((col, i) => {
      const width = widths[i] ?? 20;
      return col.padEnd(width);
    })
    .join(separator);
}

/**
 * Print a simple table
 */
export function printTable(
  headers: string[],
  rows: string[][],
  widths?: number[]
): void {
  const columnWidths =
    widths ??
    headers.map((h, i) => {
      const maxContent = Math.max(h.length, ...rows.map((r) => (r[i] ?? "").length));
      return Math.min(maxContent, 50);
    });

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
  check: chalk.green("✓"),
  cross: chalk.red("✗"),
  warning: chalk.yellow("⚠"),
  info: chalk.blue("ℹ"),
  arrow: chalk.cyan("→"),
  bullet: chalk.dim("•"),
};

export function exitWithError(message: string, code = 1): never {
  output.error(message);
  process.exit(code);
}

export function failAndExit(
  spinner: { fail: (message?: string) => unknown },
  message: string,
  code = 1
): never {
  spinner.fail(message);
  process.exit(code);
}
