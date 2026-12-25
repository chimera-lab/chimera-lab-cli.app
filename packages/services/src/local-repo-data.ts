/**
 * Local repository data helpers
 *
 * Read badge-relevant metadata from local repository files and git history.
 * Used to generate static shields.io badges for private repositories where
 * the GitHub API cannot be accessed.
 */

import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import type { RepoMetadata } from "@chimera-lab/core";

/**
 * Detect the license type from the local LICENSE file.
 * Returns a short SPDX-style identifier like "MIT", "Apache-2.0", etc., or null.
 */
export function detectLicense(repoPath: string): string | null {
  const candidates = ["LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "LICENCE.md"];
  for (const file of candidates) {
    const filePath = join(repoPath, file);
    if (existsSync(filePath)) {
      try {
        const content = readFileSync(filePath, "utf-8").slice(0, 800);
        if (/\bMIT License\b/i.test(content)) return "MIT";
        if (/Apache License\s+(Version\s+)?2\.0/i.test(content)) return "Apache-2.0";
        if (/GNU GENERAL PUBLIC LICENSE\s+Version 3/i.test(content)) return "GPL-3.0";
        if (/GNU GENERAL PUBLIC LICENSE\s+Version 2/i.test(content)) return "GPL-2.0";
        if (/GNU LESSER GENERAL PUBLIC LICENSE/i.test(content)) return "LGPL-2.1";
        if (/Mozilla Public License\s+(Version\s+)?2\.0/i.test(content)) return "MPL-2.0";
        if (/BSD 3-Clause/i.test(content)) return "BSD-3-Clause";
        if (/BSD 2-Clause/i.test(content)) return "BSD-2-Clause";
        if (/\bISC License\b/i.test(content)) return "ISC";
        if (/Creative Commons/i.test(content)) return "CC";
        return "Custom";
      } catch {
        return null;
      }
    }
  }
  return null;
}

/**
 * Get the date of the last commit in a local git repository.
 * Returns an ISO date string like "2026-04-28", or null.
 */
export function getLastCommitDate(repoPath: string): string | null {
  try {
    const result = execFileSync("git", ["log", "-1", "--format=%as"], {
      cwd: repoPath,
      timeout: 3000,
      encoding: "utf-8",
    }).trim();
    return result || null;
  } catch {
    return null;
  }
}

/**
 * Get the open issue count from repository metadata.
 * Counts entries in meta.json `repo.issues.repo` that exist on GitHub (`is_created`)
 * and are still open. Local-only issues are excluded. Returns null when no entry
 * is known to exist on GitHub, so the badge is omitted rather than showing a wrong count.
 */
export function getLocalIssuesCount(meta: RepoMetadata | null): number | null {
  const repoExtra = meta?.repo as Record<string, unknown> | undefined;
  if (!repoExtra) return null;
  const issues = repoExtra["issues"];
  if (!issues || typeof issues !== "object") return null;
  const repoIssues = (issues as Record<string, unknown>)["repo"];
  if (!Array.isArray(repoIssues)) return null;
  const created = repoIssues.filter(
    (issue): issue is Record<string, unknown> =>
      typeof issue === "object" && issue !== null && issue["is_created"] === true
  );
  if (created.length === 0) return null;
  return created.filter((issue) => issue["state"] === "open").length;
}

/**
 * HTML comment that explains why a badge was left out of a rendered README or card.
 */
export function badgeOmittedComment(name: string, reason: string): string {
  return `<!-- badge "${name}" omitted: ${reason} -->`;
}
