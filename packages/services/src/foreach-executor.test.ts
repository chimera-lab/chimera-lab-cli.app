import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { ForeachExecutor } from "./foreach-executor.js";

const GIT_ARGS = ["-c", "protocol.file.allow=always", "-c", "user.name=t", "-c", "user.email=t@t"];

function git(cwd: string, ...args: string[]): void {
  execFileSync("git", [...GIT_ARGS, ...args], { cwd, stdio: "ignore" });
}

function makeRepo(dir: string, metaType?: string): void {
  mkdirSync(dir, { recursive: true });
  git(dir, "init", "-q");
  if (metaType) {
    mkdirSync(join(dir, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(dir, ".chimera-lab", "meta.json"),
      JSON.stringify({ repo: { type: metaType } })
    );
  }
  git(dir, "add", "-A");
  git(dir, "commit", "-q", "--allow-empty", "-m", "init");
}

describe("ForeachExecutor.listSubmodules with byType", () => {
  let root: string;
  let org: string;

  beforeAll(() => {
    root = mkdtempSync(join(tmpdir(), "foreach-by-type-"));
    const src = join(root, "src");
    makeRepo(join(src, "topic"));
    makeRepo(join(src, "app"));
    makeRepo(join(src, "plain"), "topic");

    org = join(root, "org");
    makeRepo(org);
    git(org, "submodule", "add", join(src, "topic"), "alpha.topic");
    git(org, "submodule", "add", join(src, "app"), "beta.app");
    git(org, "submodule", "add", join(src, "plain"), "gamma");
    git(org, "commit", "-q", "-m", "add submodules");

    git(join(org, "beta.app"), "submodule", "add", join(src, "topic"), "delta.topic");
    git(join(org, "beta.app"), "commit", "-q", "-m", "add nested topic");
  });

  afterAll(() => {
    rmSync(root, { recursive: true, force: true });
  });

  it("returns all submodules when no type is given", async () => {
    const paths = (await new ForeachExecutor(org).listSubmodules(false)).map((s) => s.path);
    expect(paths.sort()).toEqual(["alpha.topic", "beta.app", "gamma"]);
  });

  it("keeps submodules whose type comes from meta.json or the name suffix", async () => {
    const paths = (
      await new ForeachExecutor(org).listSubmodules(false, false, undefined, "topic")
    ).map((s) => s.path);
    expect(paths.sort()).toEqual(["alpha.topic", "gamma"]);
  });

  it("searches inside non-matching submodules when recursive", async () => {
    const paths = (
      await new ForeachExecutor(org).listSubmodules(true, false, undefined, "topic")
    ).map((s) => s.path);
    expect(paths.sort()).toEqual(["alpha.topic", "beta.app/delta.topic", "gamma"]);
  });

  it("runs the command only in submodules of the requested type", async () => {
    const result = await new ForeachExecutor(org).execute({
      command: "true",
      cwd: org,
      recursive: false,
      byType: "app",
      quiet: true,
    });
    expect(result.results.map((r) => r.path)).toEqual(["beta.app"]);
  });
});
