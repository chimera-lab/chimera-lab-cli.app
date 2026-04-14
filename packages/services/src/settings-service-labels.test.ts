/**
 * Tests for SettingsService label/milestone inheritance logic.
 *
 * resolveEffectiveLabels / resolveEffectiveMilestones merge org-level
 * definitions with repo-level overrides.
 * upsertLabelDefinition / upsertMilestoneDefinition persist definitions
 * into settings.json.
 */

import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SettingsService } from "./settings-service.js";
import type { RepoSettings } from "@chimera-lab/core";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function write(dir: string, settings: Partial<RepoSettings>): void {
  const settingsDir = join(dir, ".chimera-lab");
  mkdirSync(settingsDir, { recursive: true });
  writeFileSync(
    join(settingsDir, "settings.json"),
    JSON.stringify(settings, null, 2)
  );
}

const makeSettings = (partial: Partial<RepoSettings>): RepoSettings =>
  partial as RepoSettings;

// ---------------------------------------------------------------------------
// resolveEffectiveLabels — uses real tmp files for org/repo inheritance
// ---------------------------------------------------------------------------

describe("SettingsService.resolveEffectiveLabels", () => {
  let orgDir: string;
  let repoDir: string;

  beforeEach(() => {
    orgDir = join(tmpdir(), `cl-test-org-${Date.now()}`);
    repoDir = join(tmpdir(), `cl-test-repo-${Date.now()}`);
  });

  afterEach(() => {
    rmSync(orgDir, { recursive: true, force: true });
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("returns org labels when repo has none", () => {
    write(orgDir, {
      labels: {
        default: [
          { name: "bug", color: "d73a4a", description: "Something broken" },
          { name: "enhancement", color: "a2eeef" },
        ],
      },
    });
    write(repoDir, {});

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveLabels(orgDir);

    expect(result).toHaveLength(2);
    expect(result.map((l) => l.name)).toContain("bug");
    expect(result.map((l) => l.name)).toContain("enhancement");
  });

  it("repo label overrides org label with same name", () => {
    write(orgDir, {
      labels: { default: [{ name: "bug", color: "d73a4a", description: "Org bug" }] },
    });
    write(repoDir, {
      labels: { default: [{ name: "bug", color: "ee0701", description: "Critical bug" }] },
    });

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveLabels(orgDir);

    expect(result).toHaveLength(1);
    expect(result[0].color).toBe("ee0701");
    expect(result[0].description).toBe("Critical bug");
  });

  it("repo-only labels are added alongside org labels", () => {
    write(orgDir, {
      labels: { default: [{ name: "bug", color: "d73a4a" }] },
    });
    write(repoDir, {
      labels: { default: [{ name: "feature", color: "0075ca" }] },
    });

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveLabels(orgDir);

    expect(result).toHaveLength(2);
    expect(result.map((l) => l.name)).toContain("bug");
    expect(result.map((l) => l.name)).toContain("feature");
  });

  it("returns empty array when neither org nor repo has definitions", () => {
    write(orgDir, {});
    write(repoDir, {});

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveLabels(orgDir);

    expect(result).toHaveLength(0);
  });

  it("works with orgPath = null (repo-only mode)", () => {
    write(repoDir, {
      labels: { default: [{ name: "docs", color: "0075ca" }] },
    });

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveLabels(null);

    expect(result).toHaveLength(1);
    expect(result[0].name).toBe("docs");
  });
});

// ---------------------------------------------------------------------------
// upsertLabelDefinition — spies on loadSettings/saveSettings
// ---------------------------------------------------------------------------

describe("SettingsService.upsertLabelDefinition", () => {
  it("adds a new label when none exist", () => {
    const saved: RepoSettings[] = [];
    const svc = new SettingsService("/fake/repo");
    vi.spyOn(svc, "loadSettings").mockReturnValue(makeSettings({ labels: {} }));
    vi.spyOn(svc, "saveSettings").mockImplementation((s) => { saved.push(s); });

    svc.upsertLabelDefinition({ name: "bug", color: "d73a4a" });

    expect(saved).toHaveLength(1);
    expect(saved[0].labels!["default"]).toHaveLength(1);
    expect(saved[0].labels!["default"][0].name).toBe("bug");
  });

  it("replaces an existing label with the same name", () => {
    const saved: RepoSettings[] = [];
    const svc = new SettingsService("/fake/repo");
    vi.spyOn(svc, "loadSettings").mockReturnValue(
      makeSettings({ labels: { default: [{ name: "bug", color: "d73a4a", description: "old" }] } })
    );
    vi.spyOn(svc, "saveSettings").mockImplementation((s) => { saved.push(s); });

    svc.upsertLabelDefinition({ name: "bug", color: "ee0701", description: "new" });

    expect(saved[0].labels!["default"]).toHaveLength(1);
    expect(saved[0].labels!["default"][0].color).toBe("ee0701");
    expect(saved[0].labels!["default"][0].description).toBe("new");
  });

  it("name match is case-insensitive", () => {
    const saved: RepoSettings[] = [];
    const svc = new SettingsService("/fake/repo");
    vi.spyOn(svc, "loadSettings").mockReturnValue(
      makeSettings({ labels: { default: [{ name: "Bug", color: "d73a4a" }] } })
    );
    vi.spyOn(svc, "saveSettings").mockImplementation((s) => { saved.push(s); });

    svc.upsertLabelDefinition({ name: "bug", color: "ffffff" });

    expect(saved[0].labels!["default"]).toHaveLength(1);
    expect(saved[0].labels!["default"][0].color).toBe("ffffff");
  });
});

// ---------------------------------------------------------------------------
// upsertMilestoneDefinition
// ---------------------------------------------------------------------------

describe("SettingsService.upsertMilestoneDefinition", () => {
  it("adds a new milestone when none exist", () => {
    const saved: RepoSettings[] = [];
    const svc = new SettingsService("/fake/repo");
    vi.spyOn(svc, "loadSettings").mockReturnValue(makeSettings({ milestones: {} }));
    vi.spyOn(svc, "saveSettings").mockImplementation((s) => { saved.push(s); });

    svc.upsertMilestoneDefinition({ title: "v1.0" });

    expect(saved[0].milestones!["default"]).toHaveLength(1);
    expect(saved[0].milestones!["default"][0].title).toBe("v1.0");
  });

  it("replaces an existing milestone with the same title", () => {
    const saved: RepoSettings[] = [];
    const svc = new SettingsService("/fake/repo");
    vi.spyOn(svc, "loadSettings").mockReturnValue(
      makeSettings({ milestones: { default: [{ title: "v1.0", description: "old" }] } })
    );
    vi.spyOn(svc, "saveSettings").mockImplementation((s) => { saved.push(s); });

    svc.upsertMilestoneDefinition({ title: "v1.0", description: "updated" });

    expect(saved[0].milestones!["default"]).toHaveLength(1);
    expect(saved[0].milestones!["default"][0].description).toBe("updated");
  });
});

// ---------------------------------------------------------------------------
// resolveEffectiveMilestones — uses real tmp files
// ---------------------------------------------------------------------------

describe("SettingsService.resolveEffectiveMilestones", () => {
  let orgDir: string;
  let repoDir: string;

  beforeEach(() => {
    orgDir = join(tmpdir(), `cl-test-org-${Date.now()}`);
    repoDir = join(tmpdir(), `cl-test-repo-${Date.now()}`);
  });

  afterEach(() => {
    rmSync(orgDir, { recursive: true, force: true });
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("repo milestone overrides org milestone with same title", () => {
    write(orgDir, {
      milestones: { default: [{ title: "v1.0", description: "Public release", dueOn: "2024-06-01" }] },
    });
    write(repoDir, {
      milestones: { default: [{ title: "v1.0", description: "Internal release", dueOn: "2024-05-01" }] },
    });

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveMilestones(orgDir);

    expect(result).toHaveLength(1);
    expect(result[0].description).toBe("Internal release");
    expect(result[0].dueOn).toBe("2024-05-01");
  });

  it("combines distinct org and repo milestones", () => {
    write(orgDir, { milestones: { default: [{ title: "v1.0" }] } });
    write(repoDir, { milestones: { default: [{ title: "v2.0-beta" }] } });

    const svc = new SettingsService(repoDir);
    const result = svc.resolveEffectiveMilestones(orgDir);

    expect(result).toHaveLength(2);
    expect(result.map((m) => m.title)).toContain("v1.0");
    expect(result.map((m) => m.title)).toContain("v2.0-beta");
  });
});
