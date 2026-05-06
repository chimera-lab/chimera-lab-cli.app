/**
 * Meta command group
 *
 * Manage repository metadata (meta.json) explicitly.
 */
import { Command } from "commander";
import { type RepoMetadata } from "@chimera-lab/core";
export declare const metaCommand: Command;
export declare function inferRepoType(repoName: string): string;
export interface RunMetaInitOptions {
    importantOnly?: boolean;
    nonInteractive?: boolean;
    dryRun?: boolean;
    silent?: boolean;
}
export interface RunMetaInitResult {
    filled: string[];
    inferred: string[];
    skipped: string[];
    metadata: RepoMetadata;
    saved: boolean;
}
/**
 * Programmatic entry point for the `meta init` flow. Reusable from
 * other commands (e.g. `repo init`, `repo template install`).
 *
 * Returns a structured result instead of exiting; callers decide
 * how to surface errors.
 */
export declare function runMetaInit(options?: RunMetaInitOptions): Promise<RunMetaInitResult>;
//# sourceMappingURL=meta.d.ts.map