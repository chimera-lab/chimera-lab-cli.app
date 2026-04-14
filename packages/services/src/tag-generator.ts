/**
 * Submodule Tag Generator
 *
 * Generates tag content for submodule tag directives.
 * Tags are derived from the submodule name, type suffix, and `.chimera-lab/meta.json`.
 */

import { existsSync, readFileSync } from "node:fs";
import { join, basename } from "node:path";

/**
 * Parsed submodule name components
 */
interface SubmoduleNameParts {
  /** Base name without type suffix (e.g., "arts") */
  name: string;
  /** Repository type suffix (e.g., "topic", "app", "scaffold") */
  type: string;
  /** Full original name */
  full: string;
}

/**
 * Generated tag result for a submodule
 */
export interface SubmoduleTagResult {
  /** Submodule display name */
  submodule: string;
  /** Deduplicated list of generated tags */
  tags: string[];
  /** Formatted Markdown content to insert after the directive */
  content: string;
}

/**
 * Known chimera-lab repository type suffixes
 */
const KNOWN_TYPES = [
  "topic",
  "app",
  "scaffold",
  "template",
  "project",
  "package",
  "service",
  "library",
  "plugin",
  "extension",
];

/**
 * Parse a submodule name into its components.
 *
 * Examples:
 * - "arts.topic"                     → { name: "arts",              type: "topic",    ... }
 * - "laravel-php-fpm_docker.scaffold" → { name: "laravel-php-fpm_docker", type: "scaffold", ... }
 * - "chimera-lab-cli.app"            → { name: "chimera-lab-cli",   type: "app",      ... }
 */
function parseSubmoduleName(name: string): SubmoduleNameParts {
  const lastDot = name.lastIndexOf(".");
  if (lastDot !== -1) {
    const possibleType = name.slice(lastDot + 1);
    if (KNOWN_TYPES.includes(possibleType)) {
      return { name: name.slice(0, lastDot), type: possibleType, full: name };
    }
  }
  return { name, type: "", full: name };
}

/**
 * Read additional tags from `.chimera-lab/meta.json` of a submodule.
 */
function readMetaTags(submoduleAbsPath: string): string[] {
  const metaPath = join(submoduleAbsPath, ".chimera-lab", "meta.json");
  if (!existsSync(metaPath)) return [];
  try {
    const raw = JSON.parse(readFileSync(metaPath, "utf-8")) as Record<string, unknown>;
    const metaTags = (raw as { tags?: unknown }).tags;
    if (Array.isArray(metaTags)) {
      return metaTags.filter((t): t is string => typeof t === "string" && t.length > 0);
    }
  } catch {
    // Ignore parse errors
  }
  return [];
}

/**
 * Submodule Tag Generator
 *
 * Derives tags from the submodule name structure and local metadata.
 */
export class SubmoduleTagGenerator {
  private readonly repoRoot: string;

  constructor(repoRoot: string) {
    this.repoRoot = repoRoot;
  }

  /**
   * Generate tags for a submodule.
   *
   * @param submodulePath - Relative path from repo root (e.g., "arts.topic" or "arts.topic/")
   * @param submoduleName - Display name; defaults to the basename of `submodulePath`
   */
  generate(submodulePath: string, submoduleName?: string): SubmoduleTagResult {
    const name = submoduleName ?? basename(submodulePath.replace(/\/$/, ""));
    const parts = parseSubmoduleName(name);
    const absPath = join(this.repoRoot, submodulePath);

    const tags: string[] = [];

    // Type tag (e.g., "topic", "app")
    if (parts.type) {
      tags.push(parts.type);
    }

    // Name words split on common separators
    const nameWords = parts.name
      .split(/[-_.]/)
      .map((w) => w.toLowerCase())
      .filter((w) => w.length > 1);
    tags.push(...nameWords);

    // Tags from meta.json
    const metaTags = readMetaTags(absPath);
    tags.push(...metaTags);

    // Deduplicate preserving insertion order
    const unique = [...new Set(tags)];

    // Format as Markdown bullet list
    const content = unique.map((t) => `- ${t}`).join("\n");

    return { submodule: name, tags: unique, content };
  }
}
