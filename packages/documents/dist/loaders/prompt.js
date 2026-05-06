/**
 * Prompt Document Loader
 *
 * Loads prompt documents from .github/prompts/*.prompt.md
 */
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parseFrontmatter } from "@chimera-lab/core";
import { getFrontmatterString } from "./type-guards.js";
/**
 * Load a prompt document from file path
 */
export function loadPrompt(filePath) {
    const rawContent = readFileSync(filePath, "utf-8");
    const { frontmatter, content } = parseFrontmatter(rawContent);
    // Extract name from frontmatter or filename
    const name = getFrontmatterString(frontmatter, "name") ?? basename(filePath, ".prompt.md");
    // Extract description and agent reference
    const description = getFrontmatterString(frontmatter, "description");
    const agent = getFrontmatterString(frontmatter, "agent");
    return {
        type: "prompt",
        path: filePath,
        frontmatter: frontmatter ?? {},
        content,
        name,
        description,
        agent,
    };
}
/**
 * Prompt document pattern
 */
export const PROMPT_PATTERN = ".github/prompts/*.prompt.md";
//# sourceMappingURL=prompt.js.map