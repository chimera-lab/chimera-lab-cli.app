/**
 * Broken Link Rule
 *
 * Validates that local file links point to existing files.
 */

import { existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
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
}
