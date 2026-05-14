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

import { execFileSync, spawnSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import {
  type RepairOriginPreflightResult,
  type RepairOriginCheckpoint,
  type RepairOriginResult,
} from "@chimera-lab/core";
import { GitClient } from "./git-client.js";
import { TemplateService } from "./template-service.js";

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
export type SpawnSyncFn = (
  cmd: string,
  args: string[],
  options?: { cwd?: string; encoding?: string; stdio?: unknown }
) => { status: number | null; stdout: string; stderr: string };

/**
 * Minimal type for the execFileSync call used by this service.
 */
export type ExecFileSyncFn = (
  cmd: string,
  args: string[],
  options?: { cwd?: string; stdio?: unknown }
) => void;

/**
 * Parse owner and repo name from a GitHub remote URL.
 *
 * Handles both HTTPS and SSH formats:
 *   https://github.com/owner/repo.git
 *   git@github.com:owner/repo.git
 */
function parseGitHubRemote(url: string): { owner: string; repoName: string } | null {
  // Match repo name allowing dots (e.g. myrepo.app), strip optional .git suffix
  const httpsMatch = url.match(/github\.com[/:]([^/]+)\/([^/]+?)(?:\.git)?$/);
  if (httpsMatch) {
    return { owner: httpsMatch[1]!, repoName: httpsMatch[2]! };
  }
  return null;
}

/**
 * Run a gh CLI command and return parsed JSON output.
 * Returns null on failure.
 */
function ghJson<T>(args: string[], spawnFn: SpawnSyncFn, cwd?: string): T | null {
  try {
    const result = spawnFn("gh", args, {
      cwd,
      encoding: "utf-8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    if (result.status !== 0) return null;
    return JSON.parse(result.stdout) as T;
  } catch {
    return null;
  }
}

/**
 * Run a gh CLI command and return the raw string output.
 * Returns null on failure.
 */
function ghRaw(args: string[], spawnFn: SpawnSyncFn, cwd?: string): string | null {
  try {
    const result = spawnFn("gh", args, {
      cwd,
      encoding: "utf-8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    if (result.status !== 0) return null;
    return result.stdout.trim();
  } catch {
    return null;
  }
}

/**
 * Return today's date as YYYYMMDD string.
 */
function todayStamp(): string {
  return new Date().toISOString().slice(0, 10).replace(/-/g, "");
}

/**
 * Build the remote URL for the recreated repository.
 * Defaults to SSH so git pushes do not depend on gh OAuth workflow scope.
 */
function getRepairedRemoteUrl(owner: string, repoName: string): string {
  const protocol = (
    process.env["CHIMERA_LAB_REPAIR_ORIGIN_REMOTE_PROTOCOL"] ?? "ssh"
  ).toLowerCase();

  if (protocol === "https") {
    return `https://github.com/${owner}/${repoName}.git`;
  }

  return `git@github.com:${owner}/${repoName}.git`;
}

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
export class RepairOriginService {
  private readonly orgPath: string;
  private readonly spawnFn: SpawnSyncFn;
  private readonly execFn: ExecFileSyncFn;
  private readonly gitClientFactory: (repoPath: string) => GitClientLike;

  constructor(
    orgPath: string,
    spawnFn?: SpawnSyncFn,
    execFn?: ExecFileSyncFn,
    gitClientFactory?: (repoPath: string) => GitClientLike
  ) {
    this.orgPath = orgPath;
    this.spawnFn =
      spawnFn ??
      ((cmd, args, opts): { status: number | null; stdout: string; stderr: string } =>
        spawnSync(cmd, args, opts as Parameters<typeof spawnSync>[2]) as {
          status: number | null;
          stdout: string;
          stderr: string;
        });
    this.execFn =
      execFn ??
      ((cmd, args, opts): void => {
        execFileSync(cmd, args, opts as Parameters<typeof execFileSync>[2]);
      });
    this.gitClientFactory = gitClientFactory ?? ((path): GitClientLike => new GitClient(path));
  }

  // ---------------------------------------------------------------------------
  // Preflight
  // ---------------------------------------------------------------------------

  /**
   * Run all preflight checks for a repository.
   * Does not modify any state.
   * @param templateOverride - explicit template name to use instead of auto-detecting
   */
  async runPreflight(
    repoPath: string,
    templateOverride?: string
  ): Promise<RepairOriginPreflightResult> {
    const issues: string[] = [];

    const git = this.gitClientFactory(repoPath);

    // 1. Is it even a git repository?
    const isRepo = await git.isRepo().catch(() => false);
    if (!isRepo) {
      return {
        workingTreeClean: false,
        remoteReachable: false,
        githubTemplateMissing: false,
        owner: null,
        repoName: null,
        templateName: null,
        issues: ["Not a git repository"],
        canProceed: false,
      };
    }

    // 2. Working tree must be clean (ignore submodule internal state)
    const gitStatus = this.spawnFn("git", ["status", "--porcelain", "--ignore-submodules=all"], {
      cwd: repoPath,
      encoding: "utf8",
    });
    const workingTreeClean = gitStatus.status === 0 && gitStatus.stdout.trim() === "";
    if (!workingTreeClean) {
      issues.push("Working tree has uncommitted changes — commit or stash before repairing");
    }

    // 3. Resolve remote URL and parse owner/repoName
    const remoteUrl = await git.getRemoteUrl("origin").catch(() => null);
    let owner: string | null = null;
    let repoName: string | null = null;

    if (!remoteUrl) {
      issues.push("No 'origin' remote found");
    } else {
      const parsed = parseGitHubRemote(remoteUrl);
      if (!parsed) {
        issues.push(`Remote URL does not look like a GitHub URL: ${remoteUrl}`);
      } else {
        owner = parsed.owner;
        repoName = parsed.repoName;
      }
    }

    // 4. Remote must be reachable (gh auth check)
    const authOk = ghRaw(["auth", "status"], this.spawnFn, repoPath) !== null;
    const remoteReachable = authOk && owner !== null;
    if (!authOk) {
      issues.push("GitHub CLI is not authenticated — run 'gh auth login'");
    }

    // 5. Check whether GitHub template_repository is already set
    let githubTemplateMissing = false;
    if (owner && repoName) {
      type RepoInfo = { templateRepository: { nameWithOwner: string } | null };
      const repoInfo = ghJson<RepoInfo>(
        ["api", `repos/${owner}/${repoName}`, "--jq", ".templateRepository"],
        this.spawnFn,
        repoPath
      );
      // repoInfo is null (api error) or the templateRepository field value
      githubTemplateMissing = repoInfo === null || repoInfo === undefined;
    }

    if (!githubTemplateMissing && owner && repoName) {
      issues.push(
        "Repository already has a template_repository set on GitHub — repair is not needed"
      );
    }

    // 6. Resolve template name
    const templateService = new TemplateService(this.orgPath);
    const { templateName: detectedTemplateName } = templateService.detect(repoPath);
    const templateName = templateOverride ?? detectedTemplateName;

    if (!templateName) {
      issues.push(
        "Could not detect template name — use --template <name> or ensure .chimera-lab/settings.json has a 'template' field or the repo name ends with a known suffix"
      );
    }

    const canProceed =
      issues.length === 0 &&
      workingTreeClean &&
      remoteReachable &&
      githubTemplateMissing &&
      owner !== null &&
      repoName !== null &&
      templateName !== null;

    return {
      workingTreeClean,
      remoteReachable,
      githubTemplateMissing,
      owner,
      repoName,
      templateName,
      issues,
      canProceed,
    };
  }

  // ---------------------------------------------------------------------------
  // Checkpoint builders
  // ---------------------------------------------------------------------------

  /**
   * Build a checkpoint plan (no-op list) for --dry-run display.
   */
  buildCheckpointPlan(preflight: RepairOriginPreflightResult): RepairOriginCheckpoint[] {
    const stamp = todayStamp();
    return [
      {
        id: "backup",
        label: "Create local backup (mirror + bundle)",
        status: "pending",
      },
      {
        id: "archive",
        label: `Archive remote repo as ${preflight.repoName}.archive.${stamp}`,
        status: "pending",
      },
      {
        id: "create",
        label: `Create new repo ${preflight.owner}/${preflight.repoName} from template ${preflight.templateName}`,
        status: "pending",
      },
      {
        id: "push",
        label: "Push history to new repo",
        status: "pending",
      },
    ];
  }

  // ---------------------------------------------------------------------------
  // Execution steps
  // ---------------------------------------------------------------------------

  /**
   * Create a local backup via mirror clone and git bundle.
   * Returns paths to the created artifacts.
   */
  createLocalBackup(
    repoPath: string,
    repoName: string,
    backupDir: string
  ): { mirrorPath: string; bundlePath: string } {
    const stamp = todayStamp();
    mkdirSync(backupDir, { recursive: true });

    const mirrorPath = join(backupDir, `${repoName}.mirror`);
    const bundlePath = join(backupDir, `${repoName}-${stamp}.bundle`);

    // Mirror clone (bare with all refs)
    this.execFn("git", ["clone", "--mirror", repoPath, mirrorPath], { stdio: "pipe" });

    // Bundle (all refs)
    this.execFn("git", ["bundle", "create", bundlePath, "--all"], {
      cwd: repoPath,
      stdio: "pipe",
    });

    return { mirrorPath, bundlePath };
  }

  /**
   * Rename the remote repository to archive it.
   * Returns the new archived name.
   */
  archiveRemoteRepo(owner: string, repoName: string, repoPath: string): string {
    const stamp = todayStamp();
    const archivedName = `${repoName}.archive.${stamp}`;

    this.execFn(
      "gh",
      ["api", "--method", "PATCH", `repos/${owner}/${repoName}`, "-f", `name=${archivedName}`],
      { cwd: repoPath, stdio: "pipe" }
    );

    return archivedName;
  }

  /**
   * Create a new repository from the resolved template.
   * Returns the new remote URL.
   */
  createFromTemplate(
    owner: string,
    repoName: string,
    templateName: string,
    repoPath: string
  ): string {
    this.execFn(
      "gh",
      [
        "repo",
        "create",
        `${owner}/${repoName}`,
        "--template",
        `${owner}/${templateName}`,
        "--private",
        "--clone=false",
      ],
      { cwd: repoPath, stdio: "pipe" }
    );

    return getRepairedRemoteUrl(owner, repoName);
  }

  /**
   * Update the local origin remote and push all refs to the new repo.
   */
  pushToNew(repoPath: string, newRemoteUrl: string): void {
    this.execFn("git", ["remote", "set-url", "origin", newRemoteUrl], {
      cwd: repoPath,
      stdio: "pipe",
    });
    this.execFn("git", ["push", "--mirror", "origin"], {
      cwd: repoPath,
      stdio: "pipe",
    });
  }

  // ---------------------------------------------------------------------------
  // Full repair execution
  // ---------------------------------------------------------------------------

  /**
   * Execute the full repair-origin operation.
   *
   * Runs checkpoints sequentially. On failure, stops immediately and reports
   * which checkpoint failed so the caller can display rollback instructions.
   */
  async execute(
    repoPath: string,
    preflight: RepairOriginPreflightResult,
    options: RepairOriginOptions = {}
  ): Promise<RepairOriginResult> {
    if (!preflight.canProceed) {
      return {
        success: false,
        checkpoints: [],
        backupMirrorPath: null,
        backupBundlePath: null,
        archivedRepoName: null,
        newRepoName: null,
        newRemoteUrl: null,
        error: "Preflight checks failed — cannot proceed",
      };
    }

    const { owner, repoName, templateName } = preflight;
    const stamp = todayStamp();

    const defaultBackupDir = join(process.env["HOME"] ?? "/tmp", ".chimera-lab", "backups", stamp);
    const backupDir = options.backupDir ?? defaultBackupDir;

    const checkpoints: RepairOriginCheckpoint[] = this.buildCheckpointPlan(preflight);
    let backupMirrorPath: string | null = null;
    let backupBundlePath: string | null = null;
    let archivedRepoName: string | null = null;
    let newRepoName: string | null = null;
    let newRemoteUrl: string | null = null;

    const markRunning = (id: string): void => {
      const cp = checkpoints.find((c) => c.id === id);
      if (cp) cp.status = "running";
    };
    const markDone = (id: string): void => {
      const cp = checkpoints.find((c) => c.id === id);
      if (cp) cp.status = "done";
    };
    const markFailed = (id: string, error: string): void => {
      const cp = checkpoints.find((c) => c.id === id);
      if (cp) {
        cp.status = "failed";
        cp.error = error;
      }
    };

    // Checkpoint 1: Backup
    if (!options.skipBackup) {
      markRunning("backup");
      try {
        const paths = this.createLocalBackup(repoPath, repoName!, backupDir);
        backupMirrorPath = paths.mirrorPath;
        backupBundlePath = paths.bundlePath;
        markDone("backup");
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        markFailed("backup", msg);
        return {
          success: false,
          checkpoints,
          backupMirrorPath,
          backupBundlePath,
          archivedRepoName,
          newRepoName,
          newRemoteUrl,
          error: `Backup failed: ${msg}`,
        };
      }
    } else {
      checkpoints.find((c) => c.id === "backup")!.status = "skipped";
    }

    // Checkpoint 2: Archive remote
    markRunning("archive");
    try {
      archivedRepoName = this.archiveRemoteRepo(owner!, repoName!, repoPath);
      markDone("archive");
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      markFailed("archive", msg);
      return {
        success: false,
        checkpoints,
        backupMirrorPath,
        backupBundlePath,
        archivedRepoName,
        newRepoName,
        newRemoteUrl,
        error: `Archive failed: ${msg}. Rollback: the remote is still named '${repoName}'.`,
      };
    }

    // Checkpoint 3: Create from template
    markRunning("create");
    try {
      newRemoteUrl = this.createFromTemplate(owner!, repoName!, templateName!, repoPath);
      newRepoName = repoName;
      markDone("create");
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      markFailed("create", msg);
      return {
        success: false,
        checkpoints,
        backupMirrorPath,
        backupBundlePath,
        archivedRepoName,
        newRepoName,
        newRemoteUrl,
        error: `Create failed: ${msg}. Rollback: rename '${archivedRepoName}' back to '${repoName}' on GitHub.`,
      };
    }

    // Checkpoint 4: Push history
    markRunning("push");
    try {
      this.pushToNew(repoPath, newRemoteUrl);
      markDone("push");
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      markFailed("push", msg);
      return {
        success: false,
        checkpoints,
        backupMirrorPath,
        backupBundlePath,
        archivedRepoName,
        newRepoName,
        newRemoteUrl,
        error: `Push failed: ${msg}. Rollback: delete '${repoName}', rename '${archivedRepoName}' back to '${repoName}', then restore origin URL.`,
      };
    }

    return {
      success: true,
      checkpoints,
      backupMirrorPath,
      backupBundlePath,
      archivedRepoName,
      newRepoName,
      newRemoteUrl,
    };
  }
}
