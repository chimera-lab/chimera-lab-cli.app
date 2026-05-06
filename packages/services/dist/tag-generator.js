/**
 * Submodule Tag Generator
 *
 * Generates tag content for submodule tag directives.
 * Tags are derived from the submodule name, type suffix, and `.chimera-lab/meta.json`.
 */
import { existsSync, readFileSync } from "node:fs";
import { join, basename } from "node:path";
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
function parseSubmoduleName(name) {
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
function readMetaTags(submoduleAbsPath) {
    const metaPath = join(submoduleAbsPath, ".chimera-lab", "meta.json");
    if (!existsSync(metaPath))
        return [];
    try {
        const raw = JSON.parse(readFileSync(metaPath, "utf-8"));
        const metaTags = raw.tags;
        if (Array.isArray(metaTags)) {
            return metaTags.filter((t) => typeof t === "string" && t.length > 0);
        }
    }
    catch {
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
    repoRoot;
    constructor(repoRoot) {
        this.repoRoot = repoRoot;
    }
    /**
     * Generate tags for a submodule.
     *
     * @param submodulePath - Relative path from repo root (e.g., "arts.topic" or "arts.topic/")
     * @param submoduleName - Display name; defaults to the basename of `submodulePath`
     */
    generate(submodulePath, submoduleName) {
        const name = submoduleName ?? basename(submodulePath.replace(/\/$/, ""));
        const parts = parseSubmoduleName(name);
        const absPath = join(this.repoRoot, submodulePath);
        const tags = [];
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
//# sourceMappingURL=tag-generator.js.map