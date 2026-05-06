/**
 * Frontmatter Parser
 *
 * Extracts YAML frontmatter from markdown documents.
 */
import { type Frontmatter } from "../types/markdown.js";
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
 * Parse frontmatter from markdown content
 */
export declare function parseFrontmatter(content: string): FrontmatterResult;
/**
 * Check if content has frontmatter
 */
export declare function hasFrontmatter(content: string): boolean;
/**
 * Serialize frontmatter to YAML string
 */
export declare function serializeFrontmatter(frontmatter: Frontmatter): string;
//# sourceMappingURL=frontmatter.d.ts.map