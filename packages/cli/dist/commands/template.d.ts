/**
 * Template command group
 *
 * Commands: sync-directives
 */
import { Command } from "commander";
export interface SyncDirectivesOptions {
    /** Override README path (absolute). Defaults to README.md in repoPath. */
    readmePath?: string;
    /** When true, do not write to disk — only report what would change. */
    dryRun?: boolean;
}
export interface SyncDirectivesResult {
    /** Type suffix without leading dot, e.g. "topic" */
    repoType: string;
    /** Directives already present in the README */
    alreadyPresent: string[];
    /** Directives that were (or would be) injected */
    injected: string[];
    /** Updated content (identical to original when nothing changed) */
    content: string;
}
/**
 * Inject missing requiredDirectives into a README.
 *
 * @param repoPath  Absolute path to the repository root.
 * @param opts      Optional overrides and flags.
 * @returns         Summary of what was (or would be) changed, plus updated content.
 * @throws          On unresolvable repo type or missing README.
 */
export declare function syncDirectives(repoPath: string, opts?: SyncDirectivesOptions): SyncDirectivesResult;
export declare const templateCommand: Command;
//# sourceMappingURL=template.d.ts.map