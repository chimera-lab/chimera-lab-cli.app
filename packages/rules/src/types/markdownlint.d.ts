/**
 * Ambient type declarations for markdownlint (no official TypeScript types)
 */

interface MarkdownLintFixInfo {
  lineNumber?: number;
  editColumn?: number;
  deleteCount?: number;
  insertText?: string;
}

interface MarkdownLintError {
  lineNumber: number;
  ruleNames: string[];
  ruleDescription: string;
  errorDetail: string | null;
  errorContext: string | null;
  errorRange: [number, number] | null;
  fixInfo: MarkdownLintFixInfo | null;
}

interface MarkdownLintResults {
  [key: string]: MarkdownLintError[] | undefined;
}

interface MarkdownLintConfig {
  default?: boolean;
  [rule: string]: boolean | Record<string, unknown> | undefined;
}

interface MarkdownLintOptions {
  strings?: Record<string, string>;
  config?: MarkdownLintConfig;
  frontMatter?: RegExp;
}

declare module "markdownlint/sync" {
  export function lint(options: MarkdownLintOptions): MarkdownLintResults;
}

declare module "markdownlint" {
  export function applyFixes(
    input: string,
    errors: MarkdownLintError[]
  ): string;
  export function applyFix(
    line: string,
    fixInfo: MarkdownLintFixInfo,
    lineEnding?: string
  ): string | null;
}
