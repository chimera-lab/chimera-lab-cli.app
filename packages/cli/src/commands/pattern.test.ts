import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { patternCommand } from "./pattern.js";

describe("pattern CLI commands", () => {
  const tempDirs: string[] = [];

  function makeTempRoot(): string {
    const dir = mkdtempSync(join(tmpdir(), "cmr-pattern-cli-"));
    tempDirs.push(dir);
    return dir;
  }

  afterEach(() => {
    vi.restoreAllMocks();
    process.exitCode = undefined;
    for (const dir of tempDirs.splice(0)) {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("pattern apply prints exactly Not implemented yet", async () => {
    const writeSpy = vi.spyOn(process.stdout, "write").mockImplementation(() => true);
    await patternCommand.parseAsync(["apply"], { from: "user" });
    expect(writeSpy).toHaveBeenCalledWith("Not implemented yet\n");
  });

  it("pattern commit prints exactly Not implemented yet", async () => {
    const writeSpy = vi.spyOn(process.stdout, "write").mockImplementation(() => true);
    await patternCommand.parseAsync(["commit"], { from: "user" });
    expect(writeSpy).toHaveBeenCalledWith("Not implemented yet\n");
  });

  it("pattern classify --json --non-interactive marks missing required code as unverified", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(root, ".chimera-lab", "config.json"),
      JSON.stringify({ classification: { scheme: "cdd" } })
    );
    mkdirSync(join(root, "science.topic", ".git"), { recursive: true });

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["classify", root, "--json", "--non-interactive"], {
      from: "user",
    });

    const parsed = JSON.parse(output) as {
      summary: { total: number; unverified: number };
      entries: Array<{ result: { status: string } }>;
    };
    expect(parsed.summary.total).toBe(1);
    expect(parsed.summary.unverified).toBe(1);
    expect(parsed.entries[0]?.result.status).toBe("unverified");
  });

  it("pattern validate --json --non-interactive fails on unknown scheme and passes with support node 0", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, "0_support.topic", ".git"), { recursive: true });

    let okOut = "";
    const spy = vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      okOut += String(chunk);
      return true;
    });
    await patternCommand.parseAsync(["validate", root, "--json", "--non-interactive"], {
      from: "user",
    });
    expect(JSON.parse(okOut).isValid).toBe(true);
    expect(process.exitCode).toBeUndefined();

    let badOut = "";
    spy.mockImplementation((chunk) => {
      badOut += String(chunk);
      return true;
    });
    await patternCommand.parseAsync(
      ["validate", root, "--scheme", "unknown-id", "--json", "--non-interactive"],
      { from: "user" }
    );
    expect(JSON.parse(badOut).isValid).toBe(false);
    expect(process.exitCode).toBe(1);
  });

  it("pattern classify surfaces configIssues and exits 1 on malformed JSON and missing path", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(join(root, ".chimera-lab", "config.json"), "{ bad json");

    let jsonOut = "";
    const spy = vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      jsonOut += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["classify", root, "--json", "--non-interactive"], {
      from: "user",
    });
    const malformedReport = JSON.parse(jsonOut) as { configIssues: Array<{ code: string }> };
    expect(malformedReport.configIssues.some((i) => i.code === "invalid_config")).toBe(true);
    expect(process.exitCode).toBe(1);

    process.exitCode = undefined;
    let tableOut = "";
    spy.mockImplementation((chunk) => {
      tableOut += String(chunk);
      return true;
    });
    const missingPath = join(root, "does-not-exist");
    await patternCommand.parseAsync(["classify", missingPath, "--non-interactive"], {
      from: "user",
    });
    expect(tableOut).toContain("invalid_config");
    expect(tableOut).not.toContain("No topic folders found");
    expect(process.exitCode).toBe(1);
  });
});
