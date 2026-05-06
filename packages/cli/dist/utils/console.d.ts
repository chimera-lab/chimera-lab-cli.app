/**
 * Console utilities
 *
 * Chalk-based output formatting.
 */
/**
 * Output helpers
 */
export declare const output: {
    success: (message: string) => void;
    error: (message: string) => void;
    warning: (message: string) => void;
    info: (message: string) => void;
    heading: (message: string) => void;
    dim: (message: string) => void;
    list: (items: string[], prefix?: string) => void;
};
/**
 * Format table row
 */
export declare function formatRow(columns: string[], widths: number[], separator?: string): string;
/**
 * Print a simple table
 */
export declare function printTable(headers: string[], rows: string[][], widths?: number[]): void;
/**
 * Status icons
 */
export declare const icons: {
    check: string;
    cross: string;
    warning: string;
    info: string;
    arrow: string;
    bullet: string;
};
export declare function exitWithError(message: string, code?: number): never;
export declare function failAndExit(spinner: {
    fail: (message?: string) => unknown;
}, message: string, code?: number): never;
//# sourceMappingURL=console.d.ts.map