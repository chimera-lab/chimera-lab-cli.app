/**
 * Issue Template Document Loader
 *
 * Loads issue templates from .github/ISSUE_TEMPLATE/*.yml
 */

import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parse as parseYaml } from "yaml";
import type { IssueTemplateDocument } from "@chimera-lab/core";

/**
 * Load an issue template from file path
 */
export function loadIssueTemplate(filePath: string): IssueTemplateDocument {
  const rawContent = readFileSync(filePath, "utf-8");

  let parsed: Record<string, unknown>;
  try {
    parsed = parseYaml(rawContent) as Record<string, unknown>;
  } catch {
    parsed = {};
  }

  // Extract template properties
  const name = (parsed["name"] as string) ?? basename(filePath, ".yml");
  const description = parsed["description"] as string | undefined;
  const labels = (parsed["labels"] as string[]) ?? [];
  const body = (parsed["body"] as Array<Record<string, unknown>>) ?? [];

  return {
    type: "issue_template",
    path: filePath,
    name,
    description,
    labels,
    body,
  };
}

/**
 * Issue template pattern
 */
export const ISSUE_TEMPLATE_PATTERN = ".github/ISSUE_TEMPLATE/*.yml";
