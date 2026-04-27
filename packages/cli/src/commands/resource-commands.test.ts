/**
 * Tests for the generic resource command factory (createResourceCommand)
 * and the three concrete adapters: issues, labels, milestones.
 *
 * Strategy:
 * - Command-structure tests verify subcommands, options, and flag uniqueness
 *   without running actions (no mocking needed).
 * - Local-operation tests (plan, list --local, delete --local) use real
 *   ResourceStore with temp directories and mock only the path resolver.
 */

import { mkdirSync, writeFileSync, rmSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Command } from "commander";

// ---------------------------------------------------------------------------
// Mocks — must be declared before dynamic imports
// ---------------------------------------------------------------------------

const mockGetRepoPath = vi.fn<() => Promise<string | null>>();
const mockGetOrgPath = vi.fn<() => Promise<string | null>>();

vi.mock("@chimera-lab/services", async () => {
  const actual = await vi.importActual<typeof import("@chimera-lab/services")>(
    "@chimera-lab/services"
  );
  return {
    ...actual,
    getPathResolver: () => ({
      getRepoPath: mockGetRepoPath,
      getOrgPath: mockGetOrgPath,
    }),
    getGitHubBackend: vi.fn().mockRejectedValue(new Error("GitHub not mocked")),
  };
});

// Silence console output during tests
vi.spyOn(console, "log").mockImplementation(() => { });
vi.spyOn(console, "warn").mockImplementation(() => { });
vi.spyOn(console, "error").mockImplementation(() => { });

// Prevent process.exit from killing the test runner
vi.spyOn(process, "exit").mockImplementation((() => { }) as never);

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeTmpDir(prefix: string): string {
  const dir = join(tmpdir(), `cl-test-${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`);
  mkdirSync(dir, { recursive: true });
  return dir;
}

function writeSettings(dir: string, data: Record<string, unknown>): void {
  const settingsDir = join(dir, ".chimera-lab");
  mkdirSync(settingsDir, { recursive: true });
  writeFileSync(join(settingsDir, "settings.json"), JSON.stringify(data, null, 2));
}

function writeMeta(dir: string, data: Record<string, unknown>): void {
  const metaDir = join(dir, ".chimera-lab");
  mkdirSync(metaDir, { recursive: true });
  writeFileSync(join(metaDir, "meta.json"), JSON.stringify(data, null, 2));
}

function readMeta(dir: string): Record<string, unknown> {
  const content = readFileSync(join(dir, ".chimera-lab", "meta.json"), "utf-8");
  return JSON.parse(content) as Record<string, unknown>;
}

function readSettings(dir: string): Record<string, unknown> {
  const content = readFileSync(join(dir, ".chimera-lab", "settings.json"), "utf-8");
  return JSON.parse(content) as Record<string, unknown>;
}

/**
 * Collect all option flags (short + long) from a Commander command,
 * returning an array of individual flags like ["-l", "--local", "-s", "--state"].
 */
function collectFlags(cmd: Command): string[] {
  const flags: string[] = [];
  for (const opt of cmd.options) {
    if (opt.short) flags.push(opt.short);
    if (opt.long) flags.push(opt.long);
  }
  return flags;
}

/**
 * Run a commander command by simulating parseAsync.
 * Wraps in a parent command to avoid commander exiting on parse errors.
 */
async function runCommand(cmd: Command, args: string[]): Promise<void> {
  const parent = new Command();
  parent.exitOverride(); // throw instead of process.exit
  parent.addCommand(cmd);
  await parent.parseAsync([cmd.name(), ...args], { from: "user" });
}

// ============================================================================
// 1. Command Structure Tests
// ============================================================================

describe("Command structure", () => {
  let issuesCmd: Command;
  let labelsCmd: Command;
  let milestonesCmd: Command;

  beforeEach(async () => {
    const issues = await import("./issues.js");
    const labels = await import("./labels.js");
    const milestones = await import("./milestones.js");
    issuesCmd = issues.issuesCommand;
    labelsCmd = labels.labelsCommand;
    milestonesCmd = milestones.milestonesCommand;
  });

  const expectedSubcommands = [
    "list", "info", "plan", "create", "update",
    "delete", "check", "apply", "sync",
  ];

  it.each([
    ["issues", () => issuesCmd],
    ["labels", () => labelsCmd],
    ["milestones", () => milestonesCmd],
  ])("%s has all 9 base subcommands", (_name, getCmd) => {
    const cmd = getCmd();
    const subNames = cmd.commands.map((c) => c.name());
    for (const expected of expectedSubcommands) {
      expect(subNames).toContain(expected);
    }
  });

  it("issues and milestones have close subcommand", () => {
    expect(issuesCmd.commands.map((c) => c.name())).toContain("close");
    expect(milestonesCmd.commands.map((c) => c.name())).toContain("close");
  });

  it("labels does not have close subcommand", () => {
    expect(labelsCmd.commands.map((c) => c.name())).not.toContain("close");
  });

  it.each([
    ["issues", () => issuesCmd],
    ["labels", () => labelsCmd],
    ["milestones", () => milestonesCmd],
  ])("%s list has --local and --json options", (_name, getCmd) => {
    const listCmd = getCmd().commands.find((c) => c.name() === "list")!;
    const flags = collectFlags(listCmd);
    expect(flags).toContain("--local");
    expect(flags).toContain("--json");
  });

  it("issues list has --state and --labels options", () => {
    const listCmd = issuesCmd.commands.find((c) => c.name() === "list")!;
    const flags = collectFlags(listCmd);
    expect(flags).toContain("--state");
    expect(flags).toContain("--labels");
  });

  it("milestones list has --state option", () => {
    const listCmd = milestonesCmd.commands.find((c) => c.name() === "list")!;
    const flags = collectFlags(listCmd);
    expect(flags).toContain("--state");
  });

  it("issues list uses -m/--milestone as group flag", () => {
    const listCmd = issuesCmd.commands.find((c) => c.name() === "list")!;
    const flags = collectFlags(listCmd);
    expect(flags).toContain("--milestone");
    expect(flags).toContain("-m");
  });

  it("labels list uses -g/--group as group flag", () => {
    const listCmd = labelsCmd.commands.find((c) => c.name() === "list")!;
    const flags = collectFlags(listCmd);
    expect(flags).toContain("--group");
    expect(flags).toContain("-g");
  });

  it.each([
    ["issues", () => issuesCmd],
    ["labels", () => labelsCmd],
    ["milestones", () => milestonesCmd],
  ])("%s has no duplicate short flags on list", (_name, getCmd) => {
    const listCmd = getCmd().commands.find((c) => c.name() === "list")!;
    const shorts = listCmd.options
      .map((o) => o.short)
      .filter((s): s is string => s !== undefined);
    const unique = new Set(shorts);
    expect(shorts.length).toBe(unique.size);
  });

  it.each([
    ["issues", () => issuesCmd],
    ["labels", () => labelsCmd],
    ["milestones", () => milestonesCmd],
  ])("%s has no duplicate short flags on any subcommand", (_name, getCmd) => {
    for (const sub of getCmd().commands) {
      const shorts = sub.options
        .map((o) => o.short)
        .filter((s): s is string => s !== undefined);
      const unique = new Set(shorts);
      expect(shorts.length, `${sub.name()} has duplicate short flags`).toBe(unique.size);
    }
  });
});

// ============================================================================
// 2. Issues — Local Operations
// ============================================================================

describe("issues local operations", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = makeTmpDir("issues");
    writeMeta(repoDir, {});
    mockGetRepoPath.mockResolvedValue(repoDir);
    mockGetOrgPath.mockResolvedValue(null);
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("plan creates an issue locally", async () => {
    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, [
      "plan", "-t", "Fix login bug", "-m", "v1.0",
    ]);

    const meta = readMeta(repoDir);
    const repo = meta["repo"] as Record<string, unknown>;
    const issues = repo["issues"] as Record<string, unknown[]>;
    expect(issues["v1.0"]).toHaveLength(1);

    const issue = issues["v1.0"]![0] as Record<string, unknown>;
    expect(issue["title"]).toBe("Fix login bug");
    expect(issue["status"]).toBe("planned");
    expect(issue["milestone"]).toBe("v1.0");
  });

  it("plan defaults to 'unassigned' group when -m unassigned is explicit", async () => {
    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, [
      "plan", "-t", "Standalone task", "-m", "unassigned",
    ]);

    const meta = readMeta(repoDir);
    const repo = meta["repo"] as Record<string, unknown>;
    const issues = repo["issues"] as Record<string, unknown[]>;
    expect(issues["unassigned"]).toHaveLength(1);
  });

  it("plan with labels creates comma-separated labels", async () => {
    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, [
      "plan", "-t", "Labeled issue", "--labels", "bug,urgent", "-m", "backlog",
    ]);

    const meta = readMeta(repoDir);
    const repo = meta["repo"] as Record<string, unknown>;
    const issues = repo["issues"] as Record<string, unknown[]>;
    const items = issues["backlog"]!;
    const issue = items[0] as Record<string, unknown>;
    expect(issue["labels"]).toEqual(["bug", "urgent"]);
  });

  it("plan increments localId across calls", async () => {
    // Pre-seed one issue, then plan another to verify ID increments
    writeMeta(repoDir, {
      repo: {
        issues: {
          sprint: [
            { localId: 3, title: "Existing", state: "open", labels: [], status: "planned" },
          ],
        },
      },
    });

    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, ["plan", "-t", "Next one", "-m", "sprint"]);

    const meta = readMeta(repoDir);
    const repo = meta["repo"] as Record<string, unknown>;
    const issues = repo["issues"] as Record<string, unknown[]>;
    const items = issues["sprint"]!;
    expect(items).toHaveLength(2);

    const newItem = items[1] as Record<string, unknown>;
    expect(newItem["localId"]).toBe(4);
    expect(newItem["title"]).toBe("Next one");
  });

  it("list --local shows planned issues", async () => {
    writeMeta(repoDir, {
      repo: {
        issues: {
          "v1.0": [
            { localId: 1, title: "Issue A", state: "open", labels: [], status: "planned" },
            { localId: 2, title: "Issue B", state: "open", labels: ["bug"], status: "planned" },
          ],
        },
      },
    });

    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, ["list", "--local"]);

    // Verify no process.exit was called (i.e., command succeeded)
    expect(process.exit).not.toHaveBeenCalled();
  });

  it("list --local --json outputs valid JSON", async () => {
    writeMeta(repoDir, {
      repo: {
        issues: {
          "v1.0": [
            { localId: 1, title: "Issue A", state: "open", labels: [], status: "planned" },
          ],
        },
      },
    });

    const logSpy = vi.mocked(console.log);
    logSpy.mockClear();

    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, ["list", "--local", "--json"]);

    // Find the JSON output call (the one that's valid JSON)
    const jsonCall = logSpy.mock.calls.find((call) => {
      try {
        JSON.parse(String(call[0]));
        return true;
      } catch {
        return false;
      }
    });

    expect(jsonCall).toBeTruthy();
    const parsed = JSON.parse(String(jsonCall![0]));
    expect(parsed).toHaveProperty("v1.0");
    expect(parsed["v1.0"]).toHaveLength(1);
  });

  it("delete --local removes an issue by title", async () => {
    writeMeta(repoDir, {
      repo: {
        issues: {
          "v1.0": [
            { localId: 1, title: "Keep me", state: "open", labels: [], status: "planned" },
            { localId: 2, title: "Delete me", state: "open", labels: [], status: "planned" },
          ],
        },
      },
    });

    const { issuesCommand } = await import("./issues.js");
    await runCommand(issuesCommand, ["delete", "--local", "Delete me"]);

    const meta = readMeta(repoDir);
    const repo = meta["repo"] as Record<string, unknown>;
    const issues = repo["issues"] as Record<string, unknown[]>;
    expect(issues["v1.0"]).toHaveLength(1);

    const remaining = issues["v1.0"]![0] as Record<string, unknown>;
    expect(remaining["title"]).toBe("Keep me");
  });
});

// ============================================================================
// 3. Labels — Local Operations
// ============================================================================

describe("labels local operations", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = makeTmpDir("labels");
    writeSettings(repoDir, {});
    mockGetRepoPath.mockResolvedValue(repoDir);
    mockGetOrgPath.mockResolvedValue(null);
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("plan creates a label locally", async () => {
    const { labelsCommand } = await import("./labels.js");
    await runCommand(labelsCommand, [
      "plan", "-n", "bug", "-c", "d73a4a", "-d", "Something broken",
    ]);

    const settings = readSettings(repoDir);
    const labels = settings["labels"] as Record<string, unknown[]>;
    expect(labels["default"]).toHaveLength(1);

    const label = labels["default"]![0] as Record<string, unknown>;
    expect(label["name"]).toBe("bug");
    expect(label["color"]).toBe("d73a4a");
    expect(label["description"]).toBe("Something broken");
  });

  it("plan rejects invalid color", async () => {
    const { labelsCommand } = await import("./labels.js");

    // buildPlanItem throws for invalid color
    await expect(
      runCommand(labelsCommand, ["plan", "-n", "bad", "-c", "xyz"])
    ).rejects.toThrow(/[Ii]nvalid color/);
  });

  it("plan creates label in custom group", async () => {
    const { labelsCommand } = await import("./labels.js");
    await runCommand(labelsCommand, [
      "plan", "-n", "priority:high", "-c", "ff0000", "-g", "priority",
    ]);

    const settings = readSettings(repoDir);
    const labels = settings["labels"] as Record<string, unknown[]>;
    expect(labels["priority"]).toHaveLength(1);
    expect(labels["default"]).toBeUndefined();
  });

  it("list --local shows labels from settings", async () => {
    writeSettings(repoDir, {
      labels: {
        default: [
          { name: "bug", color: "d73a4a", description: "Something broken" },
          { name: "feature", color: "0075ca" },
        ],
      },
    });

    const { labelsCommand } = await import("./labels.js");
    await runCommand(labelsCommand, ["list", "--local"]);

    expect(process.exit).not.toHaveBeenCalled();
  });

  it("list --local resolves org inheritance", async () => {
    const orgDir = makeTmpDir("labels-org");
    writeSettings(orgDir, {
      labels: {
        default: [{ name: "org-label", color: "aaaaaa" }],
      },
    });
    writeSettings(repoDir, {
      labels: {
        default: [{ name: "repo-label", color: "bbbbbb" }],
      },
    });

    mockGetOrgPath.mockResolvedValue(orgDir);

    const logSpy = vi.mocked(console.log);
    logSpy.mockClear();

    const { labelsCommand } = await import("./labels.js");
    await runCommand(labelsCommand, ["list", "--local", "--json"]);

    const jsonCall = logSpy.mock.calls.find((call) => {
      try {
        JSON.parse(String(call[0]));
        return true;
      } catch {
        return false;
      }
    });

    expect(jsonCall).toBeTruthy();
    const parsed = JSON.parse(String(jsonCall![0])) as Record<string, unknown[]>;
    const allLabels = Object.values(parsed).flat() as Array<Record<string, unknown>>;
    const names = allLabels.map((l) => l["name"]);

    expect(names).toContain("org-label");
    expect(names).toContain("repo-label");

    rmSync(orgDir, { recursive: true, force: true });
  });

  it("delete --local removes a label by name", async () => {
    writeSettings(repoDir, {
      labels: {
        default: [
          { name: "bug", color: "d73a4a" },
          { name: "feature", color: "0075ca" },
        ],
      },
    });

    const { labelsCommand } = await import("./labels.js");
    await runCommand(labelsCommand, ["delete", "--local", "bug"]);

    const settings = readSettings(repoDir);
    const labels = settings["labels"] as Record<string, unknown[]>;
    expect(labels["default"]).toHaveLength(1);

    const remaining = labels["default"]![0] as Record<string, unknown>;
    expect(remaining["name"]).toBe("feature");
  });
});

// ============================================================================
// 4. Milestones — Local Operations
// ============================================================================

describe("milestones local operations", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = makeTmpDir("milestones");
    writeSettings(repoDir, {});
    mockGetRepoPath.mockResolvedValue(repoDir);
    mockGetOrgPath.mockResolvedValue(null);
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("plan creates a milestone locally", async () => {
    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, [
      "plan", "-t", "v1.0", "-d", "First release", "--due", "2025-06-01",
    ]);

    const settings = readSettings(repoDir);
    const milestones = settings["milestones"] as Record<string, unknown[]>;
    expect(milestones["default"]).toHaveLength(1);

    const milestone = milestones["default"]![0] as Record<string, unknown>;
    expect(milestone["title"]).toBe("v1.0");
    expect(milestone["description"]).toBe("First release");
    expect(milestone["dueOn"]).toBe("2025-06-01");
  });

  it("plan creates milestone in custom group", async () => {
    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, [
      "plan", "-t", "v2.0-beta", "-g", "beta",
    ]);

    const settings = readSettings(repoDir);
    const milestones = settings["milestones"] as Record<string, unknown[]>;
    expect(milestones["beta"]).toHaveLength(1);
    expect(milestones["default"]).toBeUndefined();
  });

  it("plan adds to existing milestones in same group", async () => {
    // Pre-seed one milestone, then plan another
    writeSettings(repoDir, {
      milestones: {
        default: [{ title: "v1.0" }],
      },
    });

    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, ["plan", "-t", "v2.0", "-g", "default"]);

    const settings = readSettings(repoDir);
    const milestones = settings["milestones"] as Record<string, unknown[]>;
    expect(milestones["default"]).toHaveLength(2);

    const titles = (milestones["default"]! as Array<Record<string, unknown>>).map((m) => m["title"]);
    expect(titles).toContain("v1.0");
    expect(titles).toContain("v2.0");
  });

  it("list --local --json outputs milestones as JSON", async () => {
    writeSettings(repoDir, {
      milestones: {
        default: [
          { title: "v1.0", description: "First release" },
        ],
      },
    });

    const logSpy = vi.mocked(console.log);
    logSpy.mockClear();

    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, ["list", "--local", "--json"]);

    const jsonCall = logSpy.mock.calls.find((call) => {
      try {
        JSON.parse(String(call[0]));
        return true;
      } catch {
        return false;
      }
    });

    expect(jsonCall).toBeTruthy();
    const parsed = JSON.parse(String(jsonCall![0]));
    expect(parsed).toHaveProperty("default");
    expect(parsed["default"]).toHaveLength(1);
    expect(parsed["default"][0]["title"]).toBe("v1.0");
  });

  it("list --local resolves org inheritance", async () => {
    const orgDir = makeTmpDir("ms-org");
    writeSettings(orgDir, {
      milestones: {
        default: [{ title: "org-ms" }],
      },
    });
    writeSettings(repoDir, {
      milestones: {
        default: [{ title: "repo-ms" }],
      },
    });

    mockGetOrgPath.mockResolvedValue(orgDir);

    const logSpy = vi.mocked(console.log);
    logSpy.mockClear();

    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, ["list", "--local", "--json"]);

    const jsonCall = logSpy.mock.calls.find((call) => {
      try {
        JSON.parse(String(call[0]));
        return true;
      } catch {
        return false;
      }
    });

    expect(jsonCall).toBeTruthy();
    const parsed = JSON.parse(String(jsonCall![0])) as Record<string, unknown[]>;
    const all = Object.values(parsed).flat() as Array<Record<string, unknown>>;
    const titles = all.map((m) => m["title"]);

    expect(titles).toContain("org-ms");
    expect(titles).toContain("repo-ms");

    rmSync(orgDir, { recursive: true, force: true });
  });

  it("delete --local removes a milestone by title", async () => {
    writeSettings(repoDir, {
      milestones: {
        default: [
          { title: "v1.0" },
          { title: "v2.0" },
        ],
      },
    });

    const { milestonesCommand } = await import("./milestones.js");
    await runCommand(milestonesCommand, ["delete", "--local", "v1.0"]);

    const settings = readSettings(repoDir);
    const milestones = settings["milestones"] as Record<string, unknown[]>;
    expect(milestones["default"]).toHaveLength(1);

    const remaining = milestones["default"]![0] as Record<string, unknown>;
    expect(remaining["title"]).toBe("v2.0");
  });
});
