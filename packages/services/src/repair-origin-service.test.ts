/**
 * RepairOriginService tests
 *
 * Uses constructor injection for all external dependencies to avoid ESM
 * module-mock complexity with Node.js built-in named imports.
 */

import { describe, it, expect, vi } from "vitest";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  RepairOriginService,
  type SpawnSyncFn,
  type ExecFileSyncFn,
  type GitClientLike,
} from "./repair-origin-service.js";

function makeTempDir(): string {
  return mkdtempSync(join(tmpdir(), "repair-origin-test-"));
}

function makeGitClient(overrides: {
  isRepo?: boolean;
  hasChanges?: boolean;
  remoteUrl?: string | null;
}): GitClientLike {
  return {
    async isRepo(): Promise<boolean> {
      return overrides.isRepo ?? true;
    },
    async hasChanges(): Promise<boolean> {
      return overrides.hasChanges ?? false;
    },
    async getRemoteUrl(): Promise<string> {
      return overrides.remoteUrl ?? "https://github.com/owner/myrepo.app.git";
    },
  };
}

function makeSpawnFn(ghStdout: string, ghStatus = 0, gitStatusOutput = ""): SpawnSyncFn {
  return vi.fn((cmd: string, _args: string[]) => {
    if (cmd === "git")
      return { status: gitStatusOutput === "" ? 0 : 1, stdout: gitStatusOutput, stderr: "" };
    return { status: ghStatus, stdout: ghStdout, stderr: "" };
  });
}

const goodPreflight = {
  workingTreeClean: true,
  remoteReachable: true,
  githubTemplateMissing: true,
  owner: "owner",
  repoName: "myrepo.app",
  templateName: "app.template",
  issues: [] as string[],
  canProceed: true,
};

describe("RepairOriginService.runPreflight", () => {
  it("reports 'not a git repository' when isRepo returns false", async () => {
    const service = new RepairOriginService("/org", makeSpawnFn("null"), vi.fn(), () =>
      makeGitClient({ isRepo: false })
    );
    const result = await service.runPreflight("/fake/myrepo.app");
    expect(result.canProceed).toBe(false);
    expect(result.issues).toContain("Not a git repository");
  });

  it("reports dirty working tree", async () => {
    const service = new RepairOriginService(
      "/org",
      makeSpawnFn("null", 0, "M  somefile.ts"),
      vi.fn(),
      () => makeGitClient({})
    );
    const result = await service.runPreflight("/fake/myrepo.app");
    expect(result.workingTreeClean).toBe(false);
    expect(result.issues.some((i) => i.includes("uncommitted changes"))).toBe(true);
    expect(result.canProceed).toBe(false);
  });

  it("detects that template is already set and blocks proceed", async () => {
    const spawnFn = makeSpawnFn(JSON.stringify({ nameWithOwner: "owner/app.template" }));
    const service = new RepairOriginService("/org", spawnFn, vi.fn(), () => makeGitClient({}));
    const result = await service.runPreflight("/fake/myrepo.app");
    expect(result.githubTemplateMissing).toBe(false);
    expect(result.canProceed).toBe(false);
    expect(result.issues.some((i) => i.includes("already has a template_repository"))).toBe(true);
  });

  it("reports gh auth failure when spawnFn returns non-zero status", async () => {
    const service = new RepairOriginService("/org", makeSpawnFn("", 1), vi.fn(), () =>
      makeGitClient({})
    );
    const result = await service.runPreflight("/fake/myrepo.app");
    expect(result.remoteReachable).toBe(false);
    expect(result.issues.some((i) => i.includes("GitHub CLI is not authenticated"))).toBe(true);
    expect(result.canProceed).toBe(false);
  });

  it("reports canProceed=true when all checks pass", async () => {
    const service = new RepairOriginService("/org", makeSpawnFn("null"), vi.fn(), () =>
      makeGitClient({})
    );
    const result = await service.runPreflight("/fake/myrepo.app");
    expect(result.workingTreeClean).toBe(true);
    expect(result.remoteReachable).toBe(true);
    expect(result.githubTemplateMissing).toBe(true);
    expect(result.owner).toBe("owner");
    expect(result.repoName).toBe("myrepo.app");
    expect(result.templateName).toBe("app.template");
    expect(result.issues).toHaveLength(0);
    expect(result.canProceed).toBe(true);
  });
});

describe("RepairOriginService.buildCheckpointPlan", () => {
  const service = new RepairOriginService("/org");

  it("returns 4 pending checkpoints", () => {
    const plan = service.buildCheckpointPlan(goodPreflight);
    expect(plan).toHaveLength(4);
    expect(plan.map((c) => c.id)).toEqual(["backup", "archive", "create", "push"]);
    expect(plan.every((c) => c.status === "pending")).toBe(true);
  });

  it("archive checkpoint label contains repo name and date stamp", () => {
    const plan = service.buildCheckpointPlan({ ...goodPreflight, repoName: "my-project.app" });
    const archiveCp = plan.find((c) => c.id === "archive")!;
    expect(archiveCp.label).toMatch(/my-project\.app\.archive\.\d{8}/);
  });
});

describe("RepairOriginService.createLocalBackup", () => {
  it("calls git clone --mirror and git bundle create", () => {
    const execMock: ExecFileSyncFn = vi.fn();
    const service = new RepairOriginService("/org", undefined, execMock);
    const backupDir = makeTempDir();
    try {
      service.createLocalBackup("/fake/myrepo.app", "myrepo.app", backupDir);
      expect(execMock).toHaveBeenCalledWith(
        "git",
        expect.arrayContaining(["clone", "--mirror"]),
        expect.anything()
      );
      expect(execMock).toHaveBeenCalledWith(
        "git",
        expect.arrayContaining(["bundle", "create"]),
        expect.anything()
      );
    } finally {
      rmSync(backupDir, { recursive: true, force: true });
    }
  });
});

describe("RepairOriginService.execute", () => {
  it("returns failure immediately when canProceed is false", async () => {
    const service = new RepairOriginService("/org");
    const result = await service.execute("/fake/myrepo.app", {
      ...goodPreflight,
      canProceed: false,
      issues: ["Not a git repository"],
    });
    expect(result.success).toBe(false);
    expect(result.checkpoints).toHaveLength(0);
    expect(result.error).toMatch(/Preflight checks failed/);
  });
});
