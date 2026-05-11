/**
 * Repo Type Contract Rule
 *
 * Verifies a repository's README contains all `requiredDirectives` declared
 * for its type in the REPO_TYPE_REGISTRY.
 */

import { existsSync, readFileSync } from "node:fs";
import { join, basename } from "node:path";
import type { Issue } from "@chimera-lab/core";
import { inferRepoType, getTypeDefinition } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

/**
 * Read the repo type from `.chimera-lab/meta.json` if present.
 * Returns undefined when the file is absent or unparseable.
 */
function readMetaType(repoRoot: string): string | undefined {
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

export class RepoTypeContractRule extends BaseRule {
  readonly name = "repo-type-contract";
  readonly description =
    "Verify README contains all required directives declared for the repository type";
  readonly category = "template" as const;
  readonly defaultSeverity = "error" as const;

  check(context: DocumentContext): Issue[] {
    const { document, repoRoot } = context;
    const issues: Issue[] = [];

    // Only validate the README — required directives are a README-level concern
    if (basename(context.filePath) !== "README.md") return issues;

    // 1. Determine repo type — meta.json takes precedence, then directory-name inference
    const metaType = readMetaType(repoRoot);
    const repoType = inferRepoType(basename(repoRoot), metaType);

    // 2. Skip when type is unknown
    if (!repoType) return issues;

    // 3. Resolve definition
    const definition = getTypeDefinition(repoType);
    if (!definition) return issues;

    // 4. Check that every required directive is present in the document
    const { content } = document;
    for (const directive of definition.requiredDirectives) {
      // A required directive can appear in any of the equivalent CMR syntaxes:
      //   standard:   <!-- <cmr cmd="org.stats"> -->
      //   flat-cmr:   <!-- <cmr:org.stats> -->  or  <!-- <cmr:org.stats[params]> -->
      const satisfied =
        content.includes(`<!-- <cmr cmd="${directive}`) ||
        content.includes(`<!-- <cmr:${directive}`);
      if (!satisfied) {
        issues.push(
          this.createIssue(
            `Missing required directive for .${repoType} repos: <!-- <cmr cmd="${directive}"> -->`
          )
        );
      }
    }

    return issues;
  }
}
