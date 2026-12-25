/**
 * Resolve a repository's type from its root directory.
 *
 * `.chimera-lab/meta.json` takes precedence; the directory name is the fallback.
 */

import { existsSync, readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { inferRepoType } from "./repo-type-registry.js";

/**
 * Read `repo.type` from `.chimera-lab/meta.json`.
 * Returns undefined when the file is absent or unparseable.
 */
export function readMetaRepoType(repoRoot: string): string | undefined {
  const metaPath = join(repoRoot, ".chimera-lab", "meta.json");
  if (!existsSync(metaPath)) return undefined;
  try {
    const raw = JSON.parse(readFileSync(metaPath, "utf-8")) as Record<string, unknown>;
    const repo = raw["repo"];
    if (typeof repo === "object" && repo !== null && "type" in repo) {
      const t = (repo as Record<string, unknown>)["type"];
      if (typeof t === "string") return t;
    }
  } catch {
    // malformed JSON — ignore
  }
  return undefined;
}

/**
 * Resolve the repo type (suffix without leading dot, or "" if unknown) for a repo root.
 */
export function resolveRepoType(repoRoot: string): string {
  return inferRepoType(basename(repoRoot), readMetaRepoType(repoRoot));
}
