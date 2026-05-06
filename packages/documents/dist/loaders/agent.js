/**
 * Agent Document Loader
 *
 * Loads agent documents from .github/agents/*.agent.md
 */
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parseFrontmatter } from "@chimera-lab/core";
import { getFrontmatterString, isRecord } from "./type-guards.js";
/**
 * Load an agent document from file path
 */
export function loadAgent(filePath) {
    const rawContent = readFileSync(filePath, "utf-8");
    const { frontmatter, content } = parseFrontmatter(rawContent);
    // Extract agent name from frontmatter or filename
    const name = getFrontmatterString(frontmatter, "name") ?? basename(filePath, ".agent.md");
    // Extract description
    const description = getFrontmatterString(frontmatter, "description");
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
function extractEmbeddedConfig(content) {
    // Look for JSON block in content
    const jsonMatch = content.match(/```json\n([\s\S]*?)\n```/);
    if (!jsonMatch?.[1])
        return undefined;
    try {
        const parsed = JSON.parse(jsonMatch[1]);
        if (isRecord(parsed)) {
            return parsed;
        }
        return undefined;
    }
    catch {
        return undefined;
    }
}
/**
 * Agent document pattern
 */
export const AGENT_PATTERN = ".github/agents/*.agent.md";
//# sourceMappingURL=agent.js.map