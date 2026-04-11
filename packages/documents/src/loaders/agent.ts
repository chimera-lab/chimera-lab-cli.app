/**
 * Agent Document Loader
 *
 * Loads agent documents from .github/agents/*.agent.md
 */

import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parseFrontmatter, type AgentDocument } from "@chimera-lab/core";

/**
 * Load an agent document from file path
 */
export function loadAgent(filePath: string): AgentDocument {
  const rawContent = readFileSync(filePath, "utf-8");
  const { frontmatter, content } = parseFrontmatter(rawContent);

  // Extract agent name from frontmatter or filename
  const name =
    (frontmatter?.["name"] as string) ??
    basename(filePath, ".agent.md");

  // Extract description
  const description = frontmatter?.["description"] as string | undefined;

  // Extract embedded JSON config (if present in content)
  const config = extractEmbeddedConfig(content);

  return {
    type: "agent",
    path: filePath,
    frontmatter: frontmatter ?? {},
    content,
    name,
    description,
    config,
  };
}

/**
 * Extract embedded JSON configuration from agent content
 */
function extractEmbeddedConfig(
  content: string
): Record<string, unknown> | undefined {
  // Look for JSON block in content
  const jsonMatch = content.match(/```json\n([\s\S]*?)\n```/);
  if (!jsonMatch?.[1]) return undefined;

  try {
    return JSON.parse(jsonMatch[1]) as Record<string, unknown>;
  } catch {
    return undefined;
  }
}

/**
 * Agent document pattern
 */
export const AGENT_PATTERN = ".github/agents/*.agent.md";
