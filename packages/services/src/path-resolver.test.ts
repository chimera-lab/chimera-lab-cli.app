import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  PathResolver,
  isSameOrDescendantPath,
  resolveOrgOverride,
  resolveTargetOrgRoot,
} from "./path-resolver.js";

const created: string[] = [];

function makeTempRoot(): string {
  const dir = mkdtempSync(join(tmpdir(), "cmr-path-resolver-"));
  created.push(dir);
  return dir;
}

/** Creates an org root (two repo-suffixed children) with a nested target directory. */
function makeOrg(): { base: string; org: string; target: string } {
  const base = makeTempRoot();
  const org = join(base, "orgroot");
  mkdirSync(join(org, "a.topic"), { recursive: true });
  mkdirSync(join(org, "b.topic"), { recursive: true });
  const target = join(org, "a.topic", "deep");
  mkdirSync(target, { recursive: true });
  return { base, org, target };
}

afterEach(() => {
  vi.unstubAllEnvs();
  for (const dir of created.splice(0)) {
    rmSync(dir, { recursive: true, force: true });
  }
});

describe("isSameOrDescendantPath", () => {
  it("accepts the base itself and nested descendants", () => {
    expect(isSameOrDescendantPath("/a/b", "/a/b")).toBe(true);
    expect(isSameOrDescendantPath("/a/b", "/a/b/c/d")).toBe(true);
  });

  it("rejects siblings and parents", () => {
    expect(isSameOrDescendantPath("/a/b", "/a")).toBe(false);
    expect(isSameOrDescendantPath("/a/b", "/a/c")).toBe(false);
  });

  it("does not reject descendant names that merely begin with '..'", () => {
    expect(isSameOrDescendantPath("/a/b", "/a/b/..foo")).toBe(true);
    expect(isSameOrDescendantPath("/a/b", "/a/b/..foo/bar")).toBe(true);
  });
});

describe("resolveOrgOverride", () => {
  it("returns none when the override is unset or blank", () => {
    expect(resolveOrgOverride("/a/b", undefined)).toEqual({ kind: "none" });
    expect(resolveOrgOverride("/a/b", "   ")).toEqual({ kind: "none" });
  });

  it("is valid for an existing ancestor-or-self directory", () => {
    const { org, target } = makeOrg();
    expect(resolveOrgOverride(target, org)).toEqual({ kind: "valid", root: org });
    expect(resolveOrgOverride(org, org)).toEqual({ kind: "valid", root: org });
  });

  it("is invalid when the directory does not exist or is not a directory", () => {
    const { base, target } = makeOrg();
    const missing = join(base, "missing");
    expect(resolveOrgOverride(target, missing)).toMatchObject({
      kind: "invalid",
      reason: "is not an existing directory",
    });
  });

  it("is invalid when the directory is outside the target", () => {
    const { target } = makeOrg();
    const outside = makeTempRoot();
    expect(resolveOrgOverride(target, outside)).toMatchObject({
      kind: "invalid",
      reason: "is not an ancestor of the target",
    });
  });
});

describe("resolveTargetOrgRoot", () => {
  it("uses a valid override", () => {
    const { org, target } = makeOrg();
    expect(resolveTargetOrgRoot(target, org)).toEqual({ root: org, source: "env" });
  });

  it("reports an invalid override and falls back to the detected org root", () => {
    const { org, target } = makeOrg();
    const outside = makeTempRoot();
    const resolution = resolveTargetOrgRoot(target, outside);
    expect(resolution.root).toBe(org);
    expect(resolution.source).toBe("detected");
    expect(resolution.invalidOverride?.reason).toBe("is not an ancestor of the target");
  });
});

describe("PathResolver.getOrgPath (config and pattern lookup)", () => {
  beforeEach(() => {
    vi.unstubAllEnvs();
  });

  it("returns the override when it is a valid ancestor of the target", async () => {
    const { org, target } = makeOrg();
    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", org);
    expect(await new PathResolver().getOrgPath(target)).toBe(org);
  });

  it("ignores an outside override and detects the org root like classification does", async () => {
    const { org, target } = makeOrg();
    const outside = makeTempRoot();
    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", outside);
    const config = await new PathResolver().getOrgPath(target);
    const classification = resolveTargetOrgRoot(target);
    expect(config).toBe(org);
    expect(config).toBe(classification.root);
  });

  it("ignores a missing override and detects the org root", async () => {
    const { base, org, target } = makeOrg();
    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", join(base, "missing"));
    expect(await new PathResolver().getOrgPath(target)).toBe(org);
  });

  it("returns null when neither an override nor an org root exists", async () => {
    const base = makeTempRoot();
    const target = join(base, "plain");
    mkdirSync(target, { recursive: true });
    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", "");
    expect(await new PathResolver().getOrgPath(target)).toBeNull();
  });

  it("uses the current directory when no target is given", async () => {
    const { org, target } = makeOrg();
    vi.stubEnv("CHIMERA_LAB_CLI_ORG_PATH", org);
    const previous = process.cwd();
    process.chdir(target);
    try {
      expect(await new PathResolver().getOrgPath()).toBe(org);
    } finally {
      process.chdir(previous);
    }
  });
});
