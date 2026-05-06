/**
 * Repair Origin Service
 *
 * Handles the full lifecycle of repairing a GitHub repository's template origin.
 * A repository "lacks template origin" when it was created on GitHub without using
 * a template, meaning GitHub's `template_repository` metadata is null.
 *
 * Safe cutover flow:
 *   1. Preflight checks (clean tree, reachable remote, etc.)
 *   2. Local backup  (git clone --mirror + git bundle)
 *   3. Archive remote (rename old repo to <name>.archive.<YYYYMMDD>)
 *   4. Create new repo from template
 *   5. Push history to new repo
 */
import { type RepairOriginPreflightResult, type RepairOriginCheckpoint, type RepairOriginResult } from "@chimera-lab/core";
/**
 * Options for the repair-origin operation
 */
export interface RepairOriginOptions {
    /** Directory to store local backups (default: ~/.chimera-lab/backups/<date>) */
    backupDir?: string;
    /** Skip backup creation (requires force=true) */
    skipBackup?: boolean;
    /** Skip interactive confirmations */
    force?: boolean;
    /** Perform dry-run only — no changes */
    dryRun?: boolean;
}
/**
 * Minimal type for the spawnSync call used by this service.
 * Injected at construction time to allow test isolation.
 */
export type SpawnSyncFn = (cmd: string, args: string[], options?: {
    cwd?: string;
    encoding?: string;
    stdio?: unknown;
}) => {
    status: number | null;
    stdout: string;
    stderr: string;
};
/**
 * Minimal type for the execFileSync call used by this service.
 */
export type ExecFileSyncFn = (cmd: string, args: string[], options?: {
    cwd?: string;
    stdio?: unknown;
}) => void;
/**
 * Minimal interface for git operations used by RepairOriginService.
 * Kept narrow to simplify testing.
 */
export interface GitClientLike {
    isRepo(): Promise<boolean>;
    hasChanges(): Promise<boolean>;
    getRemoteUrl(remote?: string): Promise<string | null>;
}
/**
 * Repair Origin Service
 */
export declare class RepairOriginService {
    private readonly orgPath;
    private readonly spawnFn;
    private readonly execFn;
    private readonly gitClientFactory;
    constructor(orgPath: string, spawnFn?: SpawnSyncFn, execFn?: ExecFileSyncFn, gitClientFactory?: (repoPath: string) => GitClientLike);
    /**
     * Run all preflight checks for a repository.
     * Does not modify any state.
     * @param templateOverride - explicit template name to use instead of auto-detecting
     */
    runPreflight(repoPath: string, templateOverride?: string): Promise<RepairOriginPreflightResult>;
    /**
     * Build a checkpoint plan (no-op list) for --dry-run display.
     */
    buildCheckpointPlan(preflight: RepairOriginPreflightResult): RepairOriginCheckpoint[];
    /**
     * Create a local backup via mirror clone and git bundle.
     * Returns paths to the created artifacts.
     */
    createLocalBackup(repoPath: string, repoName: string, backupDir: string): {
        mirrorPath: string;
        bundlePath: string;
    };
    /**
     * Rename the remote repository to archive it.
     * Returns the new archived name.
     */
    archiveRemoteRepo(owner: string, repoName: string, repoPath: string): string;
    /**
     * Create a new repository from the resolved template.
     * Returns the new remote URL.
     */
    createFromTemplate(owner: string, repoName: string, templateName: string, repoPath: string): string;
    /**
     * Update the local origin remote and push all refs to the new repo.
     */
    pushToNew(repoPath: string, newRemoteUrl: string): void;
    /**
     * Execute the full repair-origin operation.
     *
     * Runs checkpoints sequentially. On failure, stops immediately and reports
     * which checkpoint failed so the caller can display rollback instructions.
     */
    execute(repoPath: string, preflight: RepairOriginPreflightResult, options?: RepairOriginOptions): Promise<RepairOriginResult>;
}
//# sourceMappingURL=repair-origin-service.d.ts.map