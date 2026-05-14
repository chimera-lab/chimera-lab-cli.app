/**
 * Tests for ResourceStore label/milestone inheritance logic.
 *
 * ResourceStore.resolveEffective() merges org-level definitions with
 * repo-level overrides. ResourceStore.upsertItem() persists definitions
 * into settings.json.
 */

import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ResourceStore } from "./resource-store.js";
import type { LabelDefinition, MilestoneDefinition, RepoConfig } from "@chimera-lab/core";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function write(dir: string, settings: Partial<RepoConfig>): void {
  const settingsDir = join(dir, ".chimera-lab");
  mkdirSync(settingsDir, { recursive: true });
  writeFileSync(join(settingsDir, "config.json"), JSON.stringify(settings, null, 2));
}

function flatValues<T>(groups: Record<string, T[]>): T[] {
  return Object.values(groups).flat();
}

const labelStore = new ResourceStore<LabelDefinition>({
  file: "settings",
  section: "labels",
  orgInheritance: true,
  matchKey: (l): string => l.name.toLowerCase(),
});

const milestoneStore = new ResourceStore<MilestoneDefinition>({
  file: "settings",
  section: "milestones",
  orgInheritance: true,
  matchKey: (m): string => m.title.toLowerCase(),
});

// ---------------------------------------------------------------------------
// resolveEffective (labels) — uses real tmp files for org/repo inheritance
// ---------------------------------------------------------------------------

describe("ResourceStore (labels) resolveEffective", () => {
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

    const result = labelStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(2);
    expect(flat.map((l) => l.name)).toContain("bug");
    expect(flat.map((l) => l.name)).toContain("enhancement");
  });

  it("repo label overrides org label with same name", () => {
    write(orgDir, {
      labels: { default: [{ name: "bug", color: "d73a4a", description: "Org bug" }] },
    });
    write(repoDir, {
      labels: { default: [{ name: "bug", color: "ee0701", description: "Critical bug" }] },
    });

    const result = labelStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(1);
    expect(flat[0]!.color).toBe("ee0701");
    expect(flat[0]!.description).toBe("Critical bug");
  });

  it("repo-only labels are added alongside org labels", () => {
    write(orgDir, {
      labels: { default: [{ name: "bug", color: "d73a4a" }] },
    });
    write(repoDir, {
      labels: { default: [{ name: "feature", color: "0075ca" }] },
    });

    const result = labelStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(2);
    expect(flat.map((l) => l.name)).toContain("bug");
    expect(flat.map((l) => l.name)).toContain("feature");
  });

  it("returns empty when neither org nor repo has definitions", () => {
    write(orgDir, {});
    write(repoDir, {});

    const result = labelStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(0);
  });

  it("works with orgPath = null (repo-only mode)", () => {
    write(repoDir, {
      labels: { default: [{ name: "docs", color: "0075ca" }] },
    });

    const result = labelStore.resolveEffective(repoDir, null);
    const flat = flatValues(result);

    expect(flat).toHaveLength(1);
    expect(flat[0]!.name).toBe("docs");
  });
});

// ---------------------------------------------------------------------------
// upsertItem (labels) — uses real tmp files
// ---------------------------------------------------------------------------

describe("ResourceStore (labels) upsertItem", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = join(tmpdir(), `cl-test-repo-${Date.now()}`);
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("adds a new label when none exist", () => {
    write(repoDir, { labels: {} });

    labelStore.upsertItem(repoDir, { name: "bug", color: "d73a4a" }, "default");

    const groups = labelStore.loadGroups(repoDir);
    expect(groups["default"]).toHaveLength(1);
    expect(groups["default"]![0]!.name).toBe("bug");
  });

  it("replaces an existing label with the same name", () => {
    write(repoDir, {
      labels: { default: [{ name: "bug", color: "d73a4a", description: "old" }] },
    });

    labelStore.upsertItem(repoDir, { name: "bug", color: "ee0701", description: "new" }, "default");

    const groups = labelStore.loadGroups(repoDir);
    expect(groups["default"]).toHaveLength(1);
    expect(groups["default"]![0]!.color).toBe("ee0701");
    expect(groups["default"]![0]!.description).toBe("new");
  });

  it("name match is case-insensitive", () => {
    write(repoDir, {
      labels: { default: [{ name: "Bug", color: "d73a4a" }] },
    });

    labelStore.upsertItem(repoDir, { name: "bug", color: "ffffff" }, "default");

    const groups = labelStore.loadGroups(repoDir);
    expect(groups["default"]).toHaveLength(1);
    expect(groups["default"]![0]!.color).toBe("ffffff");
  });
});

// ---------------------------------------------------------------------------
// upsertItem (milestones)
// ---------------------------------------------------------------------------

describe("ResourceStore (milestones) upsertItem", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = join(tmpdir(), `cl-test-repo-${Date.now()}`);
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("adds a new milestone when none exist", () => {
    write(repoDir, { milestones: {} });

    milestoneStore.upsertItem(repoDir, { title: "v1.0" }, "default");

    const groups = milestoneStore.loadGroups(repoDir);
    expect(groups["default"]).toHaveLength(1);
    expect(groups["default"]![0]!.title).toBe("v1.0");
  });

  it("replaces an existing milestone with the same title", () => {
    write(repoDir, {
      milestones: { default: [{ title: "v1.0", description: "old" }] },
    });

    milestoneStore.upsertItem(repoDir, { title: "v1.0", description: "updated" }, "default");

    const groups = milestoneStore.loadGroups(repoDir);
    expect(groups["default"]).toHaveLength(1);
    expect(groups["default"]![0]!.description).toBe("updated");
  });
});

// ---------------------------------------------------------------------------
// resolveEffective (milestones) — uses real tmp files
// ---------------------------------------------------------------------------

describe("ResourceStore (milestones) resolveEffective", () => {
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
      milestones: {
        default: [{ title: "v1.0", description: "Public release", dueOn: "2024-06-01" }],
      },
    });
    write(repoDir, {
      milestones: {
        default: [{ title: "v1.0", description: "Internal release", dueOn: "2024-05-01" }],
      },
    });

    const result = milestoneStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(1);
    expect(flat[0]!.description).toBe("Internal release");
    expect(flat[0]!.dueOn).toBe("2024-05-01");
  });

  it("combines distinct org and repo milestones", () => {
    write(orgDir, { milestones: { default: [{ title: "v1.0" }] } });
    write(repoDir, { milestones: { default: [{ title: "v2.0-beta" }] } });

    const result = milestoneStore.resolveEffective(repoDir, orgDir);
    const flat = flatValues(result);

    expect(flat).toHaveLength(2);
    expect(flat.map((m) => m.title)).toContain("v1.0");
    expect(flat.map((m) => m.title)).toContain("v2.0-beta");
  });
});
