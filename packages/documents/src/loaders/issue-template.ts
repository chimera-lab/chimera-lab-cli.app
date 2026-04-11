/**
 * Issue Template Document Loader
 *
 * Loads issue templates from .github/ISSUE_TEMPLATE/*.yml
 */

import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { parse as parseYaml } from "yaml";
import {
  IssueTemplateDocumentSchema,
  type IssueTemplateDocument,
} from "@chimera-lab/core";
import { isRecord } from "./type-guards.js";

/**
 * Load an issue template from file path
 */
export function loadIssueTemplate(filePath: string): IssueTemplateDocument {
  const rawContent = readFileSync(filePath, "utf-8");

  let parsed: Record<string, unknown>;
  try {
    const rawParsed: unknown = parseYaml(rawContent);
    parsed = isRecord(rawParsed) ? rawParsed : {};
  } catch {
    parsed = {};
  }

  // Extract template properties
  const name =
    typeof parsed["name"] === "string"
      ? parsed["name"]
      : basename(filePath, ".yml");
  const description =
    typeof parsed["description"] === "string" ? parsed["description"] : undefined;
  const labels = Array.isArray(parsed["labels"])
    ? parsed["labels"].filter((label): label is string => typeof label === "string")
    : [];
  const body = Array.isArray(parsed["body"])
    ? parsed["body"].filter(
        (item): item is Record<string, unknown> =>
          typeof item === "object" && item !== null && !Array.isArray(item)
      )
    : [];

  const candidate = {
    type: "issue_template",
    path: filePath,
    name,
    description,
    labels,
    body,
  };

  const validated = IssueTemplateDocumentSchema.safeParse(candidate);
  if (validated.success) {
    return validated.data;
  }

  return {
    type: "issue_template",
    path: filePath,
    name: basename(filePath, ".yml"),
    labels: [],
    body: [],
  };
}

/**
 * Issue template pattern
 */
export const ISSUE_TEMPLATE_PATTERN = ".github/ISSUE_TEMPLATE/*.yml";
