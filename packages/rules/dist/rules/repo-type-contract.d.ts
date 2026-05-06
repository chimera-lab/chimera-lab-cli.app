/**
 * Repo Type Contract Rule
 *
 * Verifies a repository's README contains all `requiredDirectives` declared
 * for its type in the REPO_TYPE_REGISTRY.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class RepoTypeContractRule extends BaseRule {
    readonly name = "repo-type-contract";
    readonly description = "Verify README contains all required directives declared for the repository type";
    readonly category: "template";
    readonly defaultSeverity: "error";
    check(context: DocumentContext): Issue[];
}
//# sourceMappingURL=repo-type-contract.d.ts.map