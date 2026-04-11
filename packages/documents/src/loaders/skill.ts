/**
 * Skill Document Loader
 *
 * Loads skill documents from .github/skills/{name}/SKILL.md
 */

import { readFileSync } from "node:fs";
import { basename, dirname } from "node:path";
import { parseFrontmatter, type SkillDocument } from "@chimera-lab/core";

/**
 * Load a skill document from file path
 */
export function loadSkill(filePath: string): SkillDocument {
  const rawContent = readFileSync(filePath, "utf-8");
  const { frontmatter, content } = parseFrontmatter(rawContent);

  // Extract skill name from folder name or frontmatter
  const folderPath = dirname(filePath);
  const name =
    (frontmatter?.["name"] as string) ?? basename(folderPath);

  // Extract description
  const description = frontmatter?.["description"] as string | undefined;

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
