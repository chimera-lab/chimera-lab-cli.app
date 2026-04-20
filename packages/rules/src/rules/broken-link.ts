/**
 * Broken Link Rule
 *
 * Validates that local file links point to existing files.
 */

import { existsSync, readdirSync, statSync } from "node:fs";
import { resolve, dirname, basename, relative } from "node:path";
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

export class BrokenLinkRule extends BaseRule {
  readonly name = "broken-link";
  readonly description = "Check that local file links point to existing files";
  readonly category = "links" as const;
  readonly defaultSeverity = "error" as const;

  check(context: DocumentContext): Issue[] {
    const issues: Issue[] = [];
    const { document, filePath, repoRoot } = context;

    for (const link of document.links) {
      // Skip external links
      if (link.isExternal) continue;

      // Skip anchor-only links
      if (link.href.startsWith("#")) continue;

      // Skip mailto and other schemes
      if (link.href.includes(":")) continue;

      // Remove anchor from path
      const pathPart = link.href.split("#")[0];
      if (!pathPart) continue;

      // Resolve path relative to current file
      const basePath = dirname(filePath);
      let targetPath: string;

      if (pathPart.startsWith("/")) {
        // Absolute from repo root
        targetPath = resolve(repoRoot, pathPart.slice(1));
      } else {
        // Relative to current file
        targetPath = resolve(basePath, pathPart);
      }

      // Check if file exists
      if (!existsSync(targetPath)) {
        issues.push(
          this.createIssue(
            `Broken link: "${link.href}" - file not found`,
            link.line,
            {
              context: {
                href: link.href,
                targetPath,
                text: link.text,
              },
              fix: `Remove or fix link to "${link.href}"`,
            }
          )
        );
      }
    }

    return issues;
  }

  fix(context: DocumentContext): string | null {
    const { document, filePath, repoRoot } = context;
    const lines = document.content.split("\n");
    let hasChanges = false;

    // Collect broken links with their line indices
    const brokenLinks: Array<{ link: typeof document.links[0]; lineIndex: number }> = [];

    for (const link of document.links) {
      // Skip external links
      if (link.isExternal) continue;

      // Skip anchor-only links
      if (link.href.startsWith("#")) continue;

      // Skip mailto and other schemes
      if (link.href.includes(":")) continue;

      // Remove anchor from path
      const pathPart = link.href.split("#")[0];
      if (!pathPart) continue;

      // Resolve path relative to current file
      const basePath = dirname(filePath);
      let targetPath: string;

      if (pathPart.startsWith("/")) {
        // Absolute from repo root
        targetPath = resolve(repoRoot, pathPart.slice(1));
      } else {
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
        const filename = basename(pathPart);

        // Search for the file in the repo
        const matches = this.findFileInRepo(repoRoot, filename);

        // Only fix if there's exactly one match
        if (matches.length === 1) {
          const foundPath = matches[0];
          const currentDir = dirname(filePath);
          let relativePath = relative(currentDir, foundPath);

          // Ensure relative path uses forward slashes
          relativePath = relativePath.replace(/\\/g, "/");

          // Add ./ prefix if needed
          if (!relativePath.startsWith("../")) {
            relativePath = "./" + relativePath;
          }

          // Verify the computed path resolves correctly
          const verifyPath = resolve(currentDir, relativePath);
          if (existsSync(verifyPath)) {
            const newHref = relativePath + anchor;
            const line = lines[lineIndex];
            lines[lineIndex] = line.replace(link.href, newHref);
            hasChanges = true;
          }
        }
      });

    return hasChanges ? lines.join("\n") : null;
  }

  private findFileInRepo(dir: string, filename: string): string[] {
    const results: string[] = [];

    try {
      const entries = readdirSync(dir);

      for (const entry of entries) {
        // Skip excluded directories
        if (entry === "node_modules" || entry === ".git" || entry === "original.topic") {
          continue;
        }

        const fullPath = resolve(dir, entry);

        try {
          const stat = statSync(fullPath);

          if (stat.isDirectory()) {
            // Recurse into subdirectories
            results.push(...this.findFileInRepo(fullPath, filename));
          } else if (stat.isFile() && entry === filename) {
            // Found a matching file
            results.push(fullPath);
          }
        } catch {
          // Skip entries we can't stat (permissions, etc.)
          continue;
        }
      }
    } catch {
      // Skip directories we can't read
    }

    return results;
  }
}
