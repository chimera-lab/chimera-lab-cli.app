import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  applyMigrationStub,
  classifyDirectory,
  commitMigrationStub,
  hasGitDirectory,
  previewMigration,
  validateDirectory,
} from "./classification-service.js";

function writeConfig(dir: string, data: Record<string, unknown>): void {
  const cfgDir = join(dir, ".chimera-lab");
  mkdirSync(cfgDir, { recursive: true });
  writeFileSync(join(cfgDir, "config.json"), JSON.stringify(data, null, 2));
}

describe("classification-service", () => {
  const tempDirs: string[] = [];

  function makeTempRoot(): string {
    const dir = mkdtempSync(join(tmpdir(), "cmr-class-"));
    tempDirs.push(dir);
    return dir;
  }

  afterEach(() => {
    vi.unstubAllEnvs();
    for (const dir of tempDirs.splice(0)) {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("detects .git directory and .git submodule pointer file", () => {
    const root = makeTempRoot();
    const withDir = join(root, "a.topic");
    const withFile = join(root, "b.topic");
    const without = join(root, "c.topic");

    mkdirSync(join(withDir, ".git"), { recursive: true });
    mkdirSync(withFile, { recursive: true });
    writeFileSync(join(withFile, ".git"), "gitdir: ../.git/modules/b.topic\n");
    mkdirSync(without, { recursive: true });

    expect(hasGitDirectory(withDir)).toBe(true);
    expect(hasGitDirectory(withFile)).toBe(true);
    expect(hasGitDirectory(without)).toBe(false);
  });

  it("walks recursively and cascades nearest config.json to descendants without named patterns", () => {
    const root = makeTempRoot();
    writeConfig(root, { classification: { scheme: "chimera-lab" } });

    const support = join(root, "0_support.topic");
    mkdirSync(join(support, ".git"), { recursive: true });

    const parent = join(root, "5_technology-engineering.topic");
    mkdirSync(join(parent, ".git"), { recursive: true });
    writeConfig(parent, { classification: { scheme: "cdd" } });

    const childValid = join(parent, "500_science.topic");
    mkdirSync(join(childValid, ".git"), { recursive: true });

    const childNoCode = join(parent, "unclassified.topic");
    mkdirSync(join(childNoCode, ".git"), { recursive: true });

    const report = classifyDirectory(root, { isTTY: false });
    expect(report.summary.total).toBe(4);
    expect(report.summary.support).toBe(1);

    const byRel = new Map(report.entries.map((e) => [e.relativePath, e]));
    expect(byRel.get("0_support.topic")?.result.status).toBe("valid");
    expect(byRel.get("5_technology-engineering.topic")?.effective.schemeId).toBe("cdd");
    expect(byRel.get("5_technology-engineering.topic/500_science.topic")?.result.status).toBe(
      "valid"
    );
    expect(byRel.get("5_technology-engineering.topic/unclassified.topic")?.result.status).toBe(
      "unverified"
    );
  });

  it("validates unknown scheme as failing and support node 0 as non-failing", () => {
    const root = makeTempRoot();
    const support = join(root, "0_support.topic");
    mkdirSync(join(support, ".git"), { recursive: true });

    const ok = validateDirectory(root, { isTTY: false });
    expect(ok.isValid).toBe(true);

    const bad = validateDirectory(root, { schemeOverride: "does-not-exist", isTTY: false });
    expect(bad.isValid).toBe(false);
    expect(bad.issues.some((i) => i.code === "unknown_scheme")).toBe(true);
  });

  it("previews pivot migration read-only and returns exact stub messages", () => {
    const root = makeTempRoot();
    writeConfig(root, { classification: { scheme: "cdd" } });
    const topic = join(root, "500_science.topic");
    mkdirSync(join(topic, ".git"), { recursive: true });

    const preview = previewMigration(root, "chimera-lab");
    expect(preview.entries).toHaveLength(1);
    expect(preview.entries[0]?.transition.canonicalNodeIds).toEqual(["science-mathematics"]);

    expect(applyMigrationStub()).toEqual({ implemented: false, message: "Not implemented yet" });
    expect(commitMigrationStub()).toEqual({ implemented: false, message: "Not implemented yet" });
  });

  it("inherits org-level scheme when classifying a nested repo path regardless of cwd", () => {
    const outerParent = makeTempRoot();
    // Config above the org root MUST be ignored
    writeConfig(outerParent, { classification: { scheme: "lcc" } });

    const orgRoot = join(outerParent, "acme.org");
    mkdirSync(orgRoot, { recursive: true });
    writeConfig(orgRoot, { classification: { scheme: "cdd" } });

    const repoDir = join(orgRoot, "repo.app");
    const topicNoCode = join(repoDir, "science.topic");
    mkdirSync(join(topicNoCode, ".git"), { recursive: true });

    const report = classifyDirectory(repoDir, { isTTY: false });
    expect(report.rootEffective.schemeId).toBe("cdd");
    expect(report.entries).toHaveLength(1);
    expect(report.entries[0]?.result.status).toBe("unverified");
  });

  it("ignores ancestor configs when no org root exists above the target repo", () => {
    const outerParent = makeTempRoot();
    writeConfig(outerParent, { classification: { scheme: "lcc" } });

    const standaloneRepo = join(outerParent, "standalone");
    const topic = join(standaloneRepo, "knowledge.topic");
    mkdirSync(join(topic, ".git"), { recursive: true });

    const report = classifyDirectory(standaloneRepo, { isTTY: false });
    expect(report.rootEffective.schemeId).toBe("chimera-lab");
    expect(report.entries[0]?.result.status).toBe("valid");
  });

  it("anchors the cascade on the target git root when no org root exists", () => {
    const outerParent = makeTempRoot();
    writeConfig(outerParent, { classification: { scheme: "lcc" } });

    const repo = join(outerParent, "standalone");
    mkdirSync(join(repo, ".git"), { recursive: true });
    writeConfig(repo, { classification: { scheme: "cdd" } });

    const target = join(repo, "sub");
    mkdirSync(join(target, "knowledge.topic", ".git"), { recursive: true });

    const report = classifyDirectory(target, { isTTY: false });
    expect(report.rootEffective.schemeId).toBe("cdd");
    expect(report.configIssues).toEqual([]);
  });

  it("uses CHIMERA_LAB_CLI_ORG_PATH when it is an ancestor of the target", () => {
    const outerParent = makeTempRoot();
    writeConfig(outerParent, { classification: { scheme: "cdd" } });

    const target = join(outerParent, "x", "repo.app");
    mkdirSync(target, { recursive: true });

    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", outerParent);
    const report = classifyDirectory(target, { isTTY: false });
    expect(report.rootEffective.schemeId).toBe("cdd");
    expect(report.configIssues).toEqual([]);
  });

  it("reports invalid_org_path when CHIMERA_LAB_CLI_ORG_PATH is outside the target and falls back", () => {
    const outerParent = makeTempRoot();
    writeConfig(outerParent, { classification: { scheme: "cdd" } });
    const unrelated = makeTempRoot();

    const repo = join(outerParent, "repo.app");
    mkdirSync(repo, { recursive: true });

    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", unrelated);
    const report = classifyDirectory(repo, { isTTY: false });
    const issue = report.configIssues.find((i) => i.code === "invalid_org_path");
    expect(issue?.severity).toBe("error");
    expect(issue?.message).toContain("not an ancestor of the target");
    // No org root or git root exists, so the ancestor config is not inherited
    expect(report.rootEffective.schemeId).toBe("chimera-lab");
  });

  it("reports invalid_org_path when CHIMERA_LAB_CLI_ORG_PATH does not exist", () => {
    const outerParent = makeTempRoot();
    const repo = join(outerParent, "repo.app");
    mkdirSync(repo, { recursive: true });

    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", join(outerParent, "missing"));
    const report = classifyDirectory(repo, { isTTY: false });
    const issue = report.configIssues.find((i) => i.code === "invalid_org_path");
    expect(issue?.message).toContain("is not an existing directory");
  });

  it("surfaces invalid_config errors for malformed config JSON and missing/non-directory roots", () => {
    const root = makeTempRoot();
    const cfgDir = join(root, ".chimera-lab");
    mkdirSync(cfgDir, { recursive: true });
    writeFileSync(join(cfgDir, "config.json"), "{ invalid json");

    const malformed = validateDirectory(root, { isTTY: false });
    expect(malformed.isValid).toBe(false);
    expect(malformed.issues.some((i) => i.code === "invalid_config")).toBe(true);

    const missing = validateDirectory(join(root, "does-not-exist"), { isTTY: false });
    expect(missing.isValid).toBe(false);
    expect(missing.issues.some((i) => i.code === "invalid_config")).toBe(true);

    const filePath = join(root, "not-a-dir.txt");
    writeFileSync(filePath, "hello");
    const notDir = validateDirectory(filePath, { isTTY: false });
    expect(notDir.isValid).toBe(false);
    expect(notDir.issues.some((i) => i.code === "invalid_config")).toBe(true);
  });

  it("includes custom active scheme nodes in previewMigration and detects destination collisions", () => {
    const root = makeTempRoot();
    writeConfig(root, {
      classification: {
        scheme: "cdd",
        nodes: [
          {
            id: "610",
            code: "610",
            slug: "medicine",
            label: "Medicine",
            canonicalRef: "science-mathematics",
          },
        ],
      },
    });
    mkdirSync(join(root, "610_medicine.topic", ".git"), { recursive: true });
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });

    const preview = previewMigration(root, "chimera-lab");
    expect(preview.entries).toHaveLength(2);
    const med = preview.entries.find((e) => e.folderName === "610_medicine.topic");
    expect(med?.transition.canonicalNodeIds).toEqual(["science-mathematics"]);
    expect(med?.transition.targetNodeIds).toEqual(["science-mathematics"]);
    expect(
      preview.issues.some(
        (i) => i.code === "collision" && i.message.includes("chimera-lab:science-mathematics")
      )
    ).toBe(true);
  });

  it("aggregates invalid toCanonical and fromCanonical config issues in previewMigration without duplicates", () => {
    const root = makeTempRoot();
    writeConfig(root, {
      classification: {
        scheme: "cdd",
        mappings: {
          toCanonical: { cdd: { "500": "bogus-canonical" } },
          fromCanonical: { lcc: { "science-mathematics": ["NOPE-LCC"] } },
        },
      },
    });
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });

    const preview = previewMigration(root, "lcc");
    // Config-level message appears exactly once; the per-folder diagnostic
    // (with a path) is a distinct, intentional issue for the same root cause.
    const bogus = preview.issues.filter((i) => i.message.startsWith('toCanonical["cdd"]["500"]'));
    const nope = preview.issues.filter((i) => i.message.startsWith('fromCanonical["lcc"]'));
    expect(bogus).toHaveLength(1);
    expect(bogus[0]?.severity).toBe("error");
    expect(nope).toHaveLength(1);
    expect(nope[0]?.severity).toBe("error");
    const keys = preview.issues.map((i) => JSON.stringify(i));
    expect(new Set(keys).size).toBe(keys.length);
  });

  it("integrates classification cascade into ConfigResolver and ConfigTrace", async () => {
    vi.resetModules();
    vi.doMock("node:fs", () => ({ existsSync: (): boolean => true }));
    vi.doMock("./path-resolver.js", () => ({
      getPathResolver: (): {
        getRepoPath: () => Promise<string>;
        getOrgPath: () => Promise<string>;
      } => ({
        getRepoPath: async (): Promise<string> => "/repo",
        getOrgPath: async (): Promise<string> => "/org",
      }),
    }));
    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): { classification: { scheme: string } } {
          return { classification: { scheme: "lcc" } };
        }
        loadMetadata(): null {
          return null;
        }
      },
    }));
    vi.doMock("./json-io.js", () => ({
      readValidatedJsonFile: (): {
        data: { classification: { scheme: string; requireCode: boolean } };
      } => ({
        data: { classification: { scheme: "cdd", requireCode: true } },
      }),
    }));

    const { ConfigResolver } = await import("./config-resolver.js");
    const result = await new ConfigResolver().resolve();

    expect(result.effective.classification?.schemeId).toBe("lcc");
    expect(result.effective.classification?.requireCode).toBe(true);
    expect(result.trace.classification).toBe("repo");
    expect(result.trace.classificationScheme).toBe("repo");
  });
});
