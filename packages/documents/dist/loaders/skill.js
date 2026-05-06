/**
 * Skill Document Loader
 *
 * Loads skill documents from .github/skills/{name}/SKILL.md
 */
import { readFileSync } from "node:fs";
import { basename, dirname } from "node:path";
import { parseFrontmatter } from "@chimera-lab/core";
import { getFrontmatterString } from "./type-guards.js";
/**
 * Load a skill document from file path
 */
export function loadSkill(filePath) {
    const rawContent = readFileSync(filePath, "utf-8");
    const { frontmatter, content } = parseFrontmatter(rawContent);
    // Extract skill name from folder name or frontmatter
    const folderPath = dirname(filePath);
    const name = getFrontmatterString(frontmatter, "name") ?? basename(folderPath);
    // Extract description
    const description = getFrontmatterString(frontmatter, "description");
    return {
        type: "skill",
        path: filePath,
        frontmatter: frontmatter ?? {},
        content,
        name,
        description,
        folderPath,
    };
}
/**
 * Skill document pattern
 */
export const SKILL_PATTERN = ".github/skills/*/SKILL.md";
//# sourceMappingURL=skill.js.map