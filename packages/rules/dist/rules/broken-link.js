/**
 * Broken Link Rule
 *
 * Validates that local file links point to existing files.
 */
import { existsSync } from "node:fs";
import { resolve, dirname, relative } from "node:path";
import { BaseRule } from "../base.js";
export class BrokenLinkRule extends BaseRule {
    name = "broken-link";
    description = "Check that local file links point to existing files";
    category = "links";
    defaultSeverity = "error";
    check(context) {
        const issues = [];
        const { document, filePath, repoRoot } = context;
        for (const link of document.links) {
            // Skip external links
            if (link.isExternal)
                continue;
            // Skip anchor-only links
            if (link.href.startsWith("#"))
                continue;
            // Skip mailto and other schemes
            if (link.href.includes(":"))
                continue;
            // Remove anchor from path
            const pathPart = link.href.split("#")[0];
            if (!pathPart)
                continue;
            // Resolve path relative to current file
            const basePath = dirname(filePath);
            let targetPath;
            if (pathPart.startsWith("/")) {
                // Absolute from repo root
                targetPath = resolve(repoRoot, pathPart.slice(1));
            }
            else {
                // Relative to current file
                targetPath = resolve(basePath, pathPart);
            }
            // Check if file exists
            if (!existsSync(targetPath)) {
                issues.push(this.createIssue(`Broken link: "${link.href}" - file not found`, link.line, {
                    context: {
                        href: link.href,
                        targetPath,
                        text: link.text,
                    },
                    fix: `Remove or fix link to "${link.href}"`,
                }));
            }
        }
        return issues;
    }
    fix(context) {
        const { document, filePath, repoRoot } = context;
        const lines = document.content.split("\n");
        let hasChanges = false;
        // Collect broken links with their line indices
        const brokenLinks = [];
        for (const link of document.links) {
            // Skip external links
            if (link.isExternal)
                continue;
            // Skip anchor-only links
            if (link.href.startsWith("#"))
                continue;
            // Skip mailto and other schemes
            if (link.href.includes(":"))
                continue;
            // Remove anchor from path
            const pathPart = link.href.split("#")[0];
            if (!pathPart)
                continue;
            // Resolve path relative to current file
            const basePath = dirname(filePath);
            let targetPath;
            if (pathPart.startsWith("/")) {
                // Absolute from repo root
                targetPath = resolve(repoRoot, pathPart.slice(1));
            }
            else {
                // Relative to current file
                targetPath = resolve(basePath, pathPart);
            }
            // Only process broken links
            if (!existsSync(targetPath)) {
                brokenLinks.push({ link, lineIndex: link.line - 1 });
            }
        }
        // Process fixes bottom-to-top to preserve line numbers
        brokenLinks
            .sort((a, b) => b.lineIndex - a.lineIndex)
            .forEach(({ link, lineIndex }) => {
            const pathPart = link.href.split("#")[0];
            const anchor = link.href.includes("#") ? "#" + link.href.split("#")[1] : "";
            if (!pathPart)
                return;
            const currentDir = dirname(filePath);
            const corrected = this.findCorrectPath(pathPart, currentDir, repoRoot);
            if (corrected) {
                const newHref = corrected + anchor;
                const line = lines[lineIndex];
                if (line !== undefined) {
                    lines[lineIndex] = line.replace(link.href, newHref);
                    hasChanges = true;
                }
            }
        });
        return hasChanges ? lines.join("\n") : null;
    }
    /**
     * Try to find the correct relative path for a broken link.
     *
     * Strategy: strip leading ./ and ../ prefixes to get the path suffix
     * (the intended target), then walk upward from the current directory
     * toward repo root checking if the suffix exists at each level.
     */
    findCorrectPath(brokenHref, currentDir, repoRoot) {
        // Extract the meaningful suffix from the broken path
        // e.g., "../../README.md" → "README.md"
        // e.g., "./.github/skills/template/SKILL.md" → ".github/skills/template/SKILL.md"
        const suffix = brokenHref.replace(/^(\.\.\/|\.\/)+/, "");
        if (!suffix)
            return null;
        // Walk upward from currentDir to repoRoot, checking each level
        let searchDir = currentDir;
        const normalizedRoot = resolve(repoRoot);
        while (searchDir.startsWith(normalizedRoot)) {
            const candidate = resolve(searchDir, suffix);
            if (existsSync(candidate)) {
                let rel = relative(currentDir, candidate);
                // Normalize to forward slashes
                rel = rel.replace(/\\/g, "/");
                // Add ./ prefix for same-directory or child paths
                if (!rel.startsWith("../")) {
                    rel = "./" + rel;
                }
                return rel;
            }
            const parent = dirname(searchDir);
            if (parent === searchDir)
                break;
            searchDir = parent;
        }
        return null;
    }
}
//# sourceMappingURL=broken-link.js.map