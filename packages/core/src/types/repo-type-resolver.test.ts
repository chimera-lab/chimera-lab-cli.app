import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { resolveRepoType } from "./repo-type-resolver.js";

let tmpRoot: string;

function makeRepo(name: string): string {
  const repoRoot = join(tmpRoot, name);
  mkdirSync(repoRoot, { recursive: true });
  return repoRoot;
}

describe("resolveRepoType", () => {
  beforeEach(() => {
    tmpRoot = mkdtempSync(join(tmpdir(), "repo-type-"));
  });

  afterEach(() => {
    rmSync(tmpRoot, { recursive: true, force: true });
  });

  it("uses meta.json type when the directory name has no known suffix", () => {
    const repoRoot = makeRepo("chimera-lab-demo");
    mkdirSync(join(repoRoot, ".chimera-lab"));
    writeFileSync(
      join(repoRoot, ".chimera-lab", "meta.json"),
      JSON.stringify({ repo: { type: "org" } })
    );

    expect(resolveRepoType(repoRoot)).toBe("org");
  });

  it("falls back to the directory-name suffix when meta.json is absent", () => {
    expect(resolveRepoType(makeRepo("my-tool.app"))).toBe("app");
  });
});
