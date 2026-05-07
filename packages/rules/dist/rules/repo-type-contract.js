/**
 * Repo Type Contract Rule
 *
 * Verifies a repository's README contains all `requiredDirectives` declared
 * for its type in the REPO_TYPE_REGISTRY.
 */
import { existsSync, readFileSync } from "node:fs";
import { join, basename } from "node:path";
import { inferRepoType, getTypeDefinition } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
/**
 * Read the repo type from `.chimera-lab/meta.json` if present.
 * Returns undefined when the file is absent or unparseable.
 */
function readMetaType(repoRoot) {
    const metaPath = join(repoRoot, ".chimera-lab", "meta.json");
    if (!existsSync(metaPath))
        return undefined;
    try {
        const raw = JSON.parse(readFileSync(metaPath, "utf-8"));
        const repo = raw["repo"];
        if (typeof repo === "object" && repo !== null && "type" in repo) {
            const t = repo["type"];
            if (typeof t === "string")
                return t;
        }
    }
    catch {
        // malformed JSON — ignore
    }
    return undefined;
}
export class RepoTypeContractRule extends BaseRule {
    name = "repo-type-contract";
    description = "Verify README contains all required directives declared for the repository type";
    category = "template";
    defaultSeverity = "error";
    check(context) {
        const { document, repoRoot } = context;
        const issues = [];
        // Only validate the README — required directives are a README-level concern
        if (basename(context.filePath) !== "README.md")
            return issues;
        // 1. Determine repo type — meta.json takes precedence, then directory-name inference
        const metaType = readMetaType(repoRoot);
        const repoType = inferRepoType(basename(repoRoot), metaType);
        // 2. Skip when type is unknown
        if (!repoType)
            return issues;
        // 3. Resolve definition
        const definition = getTypeDefinition(repoType);
        if (!definition)
            return issues;
        // 4. Check that every required directive is present in the document
        const { content } = document;
        for (const directive of definition.requiredDirectives) {
            // Match prefix only — the cmd value may have params appended, e.g.
            // `submodule.list[output=json,...]` — so we do not require the closing `"`
            // immediately after the directive name.
            const prefix = `<!-- <cmr cmd="${directive}`;
            if (!content.includes(prefix)) {
                issues.push(this.createIssue(`Missing required directive for .${repoType} repos: <!-- <cmr cmd="${directive}"> -->`));
            }
        }
        return issues;
    }
}
//# sourceMappingURL=repo-type-contract.js.map