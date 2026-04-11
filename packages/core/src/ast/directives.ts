/**
 * Template Directives Parser
 *
 * Parse and handle special comment directives in markdown files:
 * - fragment: Include content from another repository
 * - llm: AI-generated content placeholder
 * - ignore: Disable specific validation rules
 *
 * @example
 * <!-- fragment<github@chimera-lab/repo/blob/main/README.md#section> -->
 * <!-- llm<Generate a simple overview based on #codebase> -->
 * <!-- ignore<header-emoji> -->
 * Section content here
 * <!-- end-ignore -->
 */

import type Token from "markdown-it/lib/token.mjs";

/**
 * Directive types
 */
export type DirectiveType = "fragment" | "llm" | "ignore" | "end-ignore";

/**
 * Base directive interface
 */
export interface BaseDirective {
  /** Directive type */
  type: DirectiveType;
  /** Line number in source file */
  line: number;
  /** Raw directive text */
  raw: string;
}

/**
 * Fragment directive - include content from another source
 *
 * Format: github@owner/repo/blob/branch/path#anchor
 */
export interface FragmentDirective extends BaseDirective {
  type: "fragment";
  /** Source provider (github, local) */
  provider: "github" | "local";
  /** Repository owner (for github) */
  owner?: string;
  /** Repository name (for github) */
  repo?: string;
  /** Branch name */
  branch?: string;
  /** File path */
  path: string;
  /** Section anchor (optional) */
  anchor?: string;
}

/**
 * LLM directive - AI-generated content placeholder
 */
export interface LlmDirective extends BaseDirective {
  type: "llm";
  /** Prompt for AI generation */
  prompt: string;
  /** Optional context references (#codebase, #file:path, etc.) */
  contextRefs: string[];
}

/**
 * Ignore directive - disable specific rules
 */
export interface IgnoreDirective extends BaseDirective {
  type: "ignore";
  /** Rules to ignore (empty = all rules) */
  rules: string[];
}

/**
 * End-ignore directive - end an ignore block
 */
export interface EndIgnoreDirective extends BaseDirective {
  type: "end-ignore";
}

/**
 * Union type for all directives
 */
export type Directive =
  | FragmentDirective
  | LlmDirective
  | IgnoreDirective
  | EndIgnoreDirective;

/**
 * Ignore range in document
 */
export interface IgnoreRange {
  /** Start line (1-indexed) */
  startLine: number;
  /** End line (1-indexed), undefined = to end of file */
  endLine?: number;
  /** Rules to ignore */
  rules: string[];
}

/**
 * Directive regex patterns
 */
const DIRECTIVE_PATTERN = /<!--\s*(fragment|llm|ignore|end-ignore)(?:<([^>]*)>)?\s*-->/gi;
const GITHUB_FRAGMENT_PATTERN = /^github@([^/]+)\/([^/]+)(?:\/blob\/([^/]+))?\/(.+?)(?:#(.+))?$/;
const LOCAL_FRAGMENT_PATTERN = /^local@(.+?)(?:#(.+))?$/;
const CONTEXT_REF_PATTERN = /#(\w+(?::[^\s,]+)?)/g;

/**
 * Parse a single directive string
 */
export function parseDirective(
  match: RegExpExecArray,
  line: number
): Directive | null {
  const raw = match[0];
  const type = match[1];
  const content = match[2] ?? "";
  
  if (!type) return null;
  
  const directiveType = type.toLowerCase() as DirectiveType;

  switch (directiveType) {
    case "fragment":
      return parseFragmentDirective(raw, content, line);

    case "llm":
      return parseLlmDirective(raw, content, line);

    case "ignore":
      return parseIgnoreDirective(raw, content, line);

    case "end-ignore":
      return { type: "end-ignore", line, raw };

    default:
      return null;
  }
}

/**
 * Parse fragment directive
 */
function parseFragmentDirective(
  raw: string,
  content: string,
  line: number
): FragmentDirective | null {
  // Try GitHub pattern
  const githubMatch = content.match(GITHUB_FRAGMENT_PATTERN);
  if (githubMatch) {
    const owner = githubMatch[1] ?? "";
    const repo = githubMatch[2] ?? "";
    const branch = githubMatch[3] ?? "main";
    const path = githubMatch[4] ?? "";
    const anchor = githubMatch[5];
    
    if (!owner || !repo || !path) return null;
    
    return {
      type: "fragment",
      provider: "github",
      owner,
      repo,
      branch,
      path,
      anchor,
      line,
      raw,
    };
  }

  // Try local pattern
  const localMatch = content.match(LOCAL_FRAGMENT_PATTERN);
  if (localMatch) {
    const path = localMatch[1];
    const anchor = localMatch[2];
    
    if (!path) return null;
    
    return {
      type: "fragment",
      provider: "local",
      path,
      anchor,
      line,
      raw,
    };
  }

  // Invalid format - treat as local path
  if (content) {
    return {
      type: "fragment",
      provider: "local",
      path: content,
      line,
      raw,
    };
  }

  return null;
}

/**
 * Parse LLM directive
 */
function parseLlmDirective(
  raw: string,
  content: string,
  line: number
): LlmDirective {
  // Extract context references
  const contextRefs: string[] = [];
  let match: RegExpExecArray | null;

  // Reset lastIndex for global regex
  CONTEXT_REF_PATTERN.lastIndex = 0;
  
  while ((match = CONTEXT_REF_PATTERN.exec(content)) !== null) {
    const ref = match[1];
    if (ref) {
      contextRefs.push(ref);
    }
  }

  return {
    type: "llm",
    prompt: content,
    contextRefs,
    line,
    raw,
  };
}

/**
 * Parse ignore directive
 */
function parseIgnoreDirective(
  raw: string,
  content: string,
  line: number
): IgnoreDirective {
  // Parse comma-separated rule names
  const rules = content
    .split(",")
    .map((r) => r.trim())
    .filter((r) => r.length > 0);

  return {
    type: "ignore",
    rules,
    line,
    raw,
  };
}

/**
 * Extract all directives from markdown content
 */
export function extractDirectives(content: string): Directive[] {
  const directives: Directive[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i] ?? "";
    DIRECTIVE_PATTERN.lastIndex = 0;

    let match: RegExpExecArray | null;
    while ((match = DIRECTIVE_PATTERN.exec(line)) !== null) {
      const directive = parseDirective(match, i + 1);
      if (directive) {
        directives.push(directive);
      }
    }
  }

  return directives;
}

/**
 * Extract directives from markdown-it tokens
 */
export function extractDirectivesFromTokens(tokens: Token[]): Directive[] {
  const directives: Directive[] = [];

  for (const token of tokens) {
    if (token.type === "html_block" || token.type === "html_inline") {
      const line = token.map?.[0] ? token.map[0] + 1 : 1;
      DIRECTIVE_PATTERN.lastIndex = 0;

      let match: RegExpExecArray | null;
      while ((match = DIRECTIVE_PATTERN.exec(token.content)) !== null) {
        const directive = parseDirective(match, line);
        if (directive) {
          directives.push(directive);
        }
      }
    }
  }

  return directives;
}

/**
 * Calculate ignore ranges from directives
 */
export function calculateIgnoreRanges(directives: Directive[]): IgnoreRange[] {
  const ranges: IgnoreRange[] = [];
  const openIgnores: IgnoreDirective[] = [];

  for (const directive of directives) {
    if (directive.type === "ignore") {
      openIgnores.push(directive);
    } else if (directive.type === "end-ignore") {
      const lastIgnore = openIgnores.pop();
      if (lastIgnore) {
        ranges.push({
          startLine: lastIgnore.line,
          endLine: directive.line,
          rules: lastIgnore.rules,
        });
      }
    }
  }

  // Any unclosed ignores extend to end of file
  for (const ignore of openIgnores) {
    ranges.push({
      startLine: ignore.line,
      endLine: undefined,
      rules: ignore.rules,
    });
  }

  return ranges;
}

/**
 * Check if a line should be ignored for a specific rule
 */
export function isLineIgnored(
  line: number,
  ruleName: string,
  ranges: IgnoreRange[]
): boolean {
  for (const range of ranges) {
    const inRange =
      line >= range.startLine &&
      (range.endLine === undefined || line <= range.endLine);

    if (inRange) {
      // Empty rules array means ignore all rules
      if (range.rules.length === 0 || range.rules.includes(ruleName)) {
        return true;
      }
    }
  }

  return false;
}

/**
 * Get all fragments from content
 */
export function getFragments(content: string): FragmentDirective[] {
  return extractDirectives(content).filter(
    (d): d is FragmentDirective => d.type === "fragment"
  );
}

/**
 * Get all LLM directives from content
 */
export function getLlmDirectives(content: string): LlmDirective[] {
  return extractDirectives(content).filter(
    (d): d is LlmDirective => d.type === "llm"
  );
}

/**
 * Generate GitHub raw URL for fragment
 */
export function getFragmentUrl(fragment: FragmentDirective): string | null {
  if (fragment.provider !== "github") {
    return null;
  }

  const branch = fragment.branch ?? "main";
  return `https://raw.githubusercontent.com/${fragment.owner}/${fragment.repo}/${branch}/${fragment.path}`;
}

/**
 * Generate fragment placeholder for rendering
 */
export function renderFragmentPlaceholder(fragment: FragmentDirective): string {
  if (fragment.provider === "github") {
    const url = `https://github.com/${fragment.owner}/${fragment.repo}/blob/${fragment.branch ?? "main"}/${fragment.path}`;
    const anchor = fragment.anchor ? `#${fragment.anchor}` : "";
    return `<!-- [Fragment: ${url}${anchor}] -->`;
  }

  return `<!-- [Fragment: ${fragment.path}${fragment.anchor ? `#${fragment.anchor}` : ""}] -->`;
}

/**
 * Render LLM placeholder
 */
export function renderLlmPlaceholder(llm: LlmDirective): string {
  return `<!-- [AI: ${llm.prompt}] -->`;
}
