/**
 * Knowledge Document Loader
 *
 * Loads knowledge documents from docs/knowledge/*.knowledge.md
 */
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parseFrontmatter } from "@chimera-lab/core";
import { getFrontmatterString } from "./type-guards.js";
/**
 * Load a knowledge document from file path
 */
export function loadKnowledge(filePath) {
    const rawContent = readFileSync(filePath, "utf-8");
    const { frontmatter, content } = parseFrontmatter(rawContent);
    // Extract name from frontmatter or filename
    const name = getFrontmatterString(frontmatter, "name") ?? basename(filePath, ".knowledge.md");
    // Extract description
    const description = getFrontmatterString(frontmatter, "description");
    return {
        type: "knowledge",
        path: filePath,
        frontmatter: frontmatter ?? {},
        content,
        name,
        description,
    };
}
/**
 * Knowledge document pattern
 */
export const KNOWLEDGE_PATTERN = "docs/knowledge/*.knowledge.md";
//# sourceMappingURL=knowledge.js.map