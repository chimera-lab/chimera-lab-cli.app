/**
 * Frontmatter Parser
 *
 * Extracts YAML frontmatter from markdown documents.
 */

import { parse as parseYaml, stringify as stringifyYaml } from "yaml";
import { FrontmatterSchema, type Frontmatter } from "../types/markdown.js";

/**
 * Frontmatter extraction result
 */
export interface FrontmatterResult {
  /** Parsed frontmatter object */
  frontmatter: Frontmatter | null;
  /** Content after frontmatter */
  content: string;
  /** Raw frontmatter YAML */
  raw: string | null;
  /** Line where content starts (after frontmatter) */
  contentStartLine: number;
}

/**
 * Frontmatter delimiter regex
 */
const FRONTMATTER_REGEX = /^---\r?\n([\s\S]*?)\r?\n---\r?\n/;

/**
 * Parse frontmatter from markdown content
 */
export function parseFrontmatter(content: string): FrontmatterResult {
  const match = FRONTMATTER_REGEX.exec(content);

  if (!match || !match[1]) {
    return {
      frontmatter: null,
      content,
      raw: null,
      contentStartLine: 1,
    };
  }

  const raw = match[1];
  const fullMatch = match[0];

  try {
    const parsed: unknown = parseYaml(raw);
    const validated = FrontmatterSchema.safeParse(parsed);
    const contentStartLine = fullMatch.split("\n").length;

    if (!validated.success) {
      return {
        frontmatter: null,
        content: content.slice(fullMatch.length),
        raw,
        contentStartLine,
      };
    }

    return {
      frontmatter: validated.data,
      content: content.slice(fullMatch.length),
      raw,
      contentStartLine,
    };
  } catch {
    // Invalid YAML, return null frontmatter but preserve content
    return {
      frontmatter: null,
      content: content.slice(fullMatch.length),
      raw,
      contentStartLine: fullMatch.split("\n").length,
    };
  }
}

/**
 * Check if content has frontmatter
 */
export function hasFrontmatter(content: string): boolean {
  return FRONTMATTER_REGEX.test(content);
}

/**
 * Serialize frontmatter to YAML string
 */
export function serializeFrontmatter(frontmatter: Frontmatter): string {
  return `---\n${stringifyYaml(frontmatter)}---\n`;
}
