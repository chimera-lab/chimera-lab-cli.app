/**
 * Console utilities
 *
 * Chalk-based output formatting.
 */

import chalk from "chalk";

const ANSI_PATTERN = /\u001b\[[0-9;]*m/g;

function stripAnsi(value: string): string {
  return value.replace(ANSI_PATTERN, "");
}

function visibleLength(value: string): number {
  return stripAnsi(value).length;
}

function fitColumnWidths(widths: number[], separator: string): number[] {
  const terminalWidth = process.stdout.columns ?? 120;
  const separatorWidth = separator.length * Math.max(0, widths.length - 1);
  const availableWidth = Math.max(40, terminalWidth - separatorWidth);
  const totalWidth = widths.reduce((sum, width) => sum + width, 0);

  if (totalWidth <= availableWidth) {
    return widths;
  }

  const minWidth = 12;
  const scaled = widths.map((width) =>
    Math.max(minWidth, Math.floor((width / totalWidth) * availableWidth))
  );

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

function formatCell(value: string, width: number): string {
  const plainValue = stripAnsi(value);
  const plainLength = plainValue.length;

  if (plainLength <= width) {
    return value + " ".repeat(width - plainLength);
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
      return formatCell(col, width);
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
  const desiredWidths =
    widths ??
    headers.map((h, i) => {
      const maxContent = Math.max(
        visibleLength(h),
        ...rows.map((r) => visibleLength(r[i] ?? ""))
      );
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
