/**
 * Knowledge Document Loader
 *
 * Loads knowledge documents from docs/knowledge/*.knowledge.md
 */

import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parseFrontmatter, type KnowledgeDocument } from "@chimera-lab/core";

/**
 * Load a knowledge document from file path
 */
export function loadKnowledge(filePath: string): KnowledgeDocument {
  const rawContent = readFileSync(filePath, "utf-8");
  const { frontmatter, content } = parseFrontmatter(rawContent);

  // Extract name from frontmatter or filename
  const name =
    (frontmatter?.["name"] as string) ??
    basename(filePath, ".knowledge.md");

  // Extract description
  const description = frontmatter?.["description"] as string | undefined;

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
