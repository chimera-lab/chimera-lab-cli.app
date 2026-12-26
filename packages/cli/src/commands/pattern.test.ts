import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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

  it("pattern preview --to --json is read-only and reports pivot transitions", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(root, ".chimera-lab", "config.json"),
      JSON.stringify({ classification: { scheme: "cdd" } })
    );
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });
    const before = readFileSync(join(root, ".chimera-lab", "config.json"), "utf8");

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "lcc", "--json"], {
      from: "user",
    });

    const parsed = JSON.parse(output) as {
      targetScheme: string;
      entries: Array<{ sourceScheme: string; transition: { status: string } }>;
    };
    expect(parsed.targetScheme).toBe("lcc");
    expect(parsed.entries).toHaveLength(1);
    expect(parsed.entries[0]?.sourceScheme).toBe("cdd");
    expect(process.exitCode).toBeUndefined();
    expect(readFileSync(join(root, ".chimera-lab", "config.json"), "utf8")).toBe(before);
  });

  it("pattern preview supports a custom destination scheme from classification.schemes", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(root, ".chimera-lab", "config.json"),
      JSON.stringify({
        classification: {
          scheme: "cdd",
          schemes: {
            "my-lib": {
              id: "my-lib",
              label: "My Library",
              requireCode: true,
              nodes: [
                {
                  id: "my-math",
                  code: "M",
                  slug: "math",
                  label: "Math",
                  canonicalRef: "science-mathematics",
                },
              ],
            },
          },
          mappings: { fromCanonical: { "my-lib": { "science-mathematics": ["my-math"] } } },
        },
      })
    );
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "my-lib", "--json"], {
      from: "user",
    });

    const parsed = JSON.parse(output) as {
      targetScheme: string;
      issues: Array<{ code: string; severity: string }>;
      entries: Array<{ transition: { targetNodeIds: string[] } }>;
    };
    expect(parsed.targetScheme).toBe("my-lib");
    expect(parsed.issues.filter((i) => i.severity === "error")).toEqual([]);
    expect(parsed.entries[0]?.transition.targetNodeIds).toEqual(["my-math"]);
    expect(process.exitCode).toBeUndefined();
  });

  it("pattern preview fails with exit code 1 for an unknown destination scheme", async () => {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(root, ".chimera-lab", "config.json"),
      JSON.stringify({ classification: { scheme: "cdd" } })
    );
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "nope", "--json"], {
      from: "user",
    });

    const parsed = JSON.parse(output) as { issues: Array<{ severity: string }> };
    expect(parsed.issues.some((i) => i.severity === "error")).toBe(true);
    expect(process.exitCode).toBe(1);
  });

  function writePreviewRoot(mappings: Record<string, unknown>): string {
    const root = makeTempRoot();
    mkdirSync(join(root, ".chimera-lab"), { recursive: true });
    writeFileSync(
      join(root, ".chimera-lab", "config.json"),
      JSON.stringify({ classification: { scheme: "cdd", mappings } })
    );
    mkdirSync(join(root, "500_science.topic", ".git"), { recursive: true });
    return root;
  }

  it("pattern preview shows an invalid toCanonical entry and exits 1", async () => {
    const root = writePreviewRoot({
      toCanonical: { cdd: { "500": "not-a-canonical-node" } },
    });
    const before = readFileSync(join(root, ".chimera-lab", "config.json"), "utf8");

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "lcc", "--json"], { from: "user" });

    const parsed = JSON.parse(output) as {
      issues: Array<{ code: string; severity: string; message: string }>;
    };
    expect(
      parsed.issues.some(
        (i) =>
          i.code === "unmapped_target" &&
          i.severity === "error" &&
          i.message.includes("not-a-canonical-node")
      )
    ).toBe(true);
    expect(process.exitCode).toBe(1);
    expect(readFileSync(join(root, ".chimera-lab", "config.json"), "utf8")).toBe(before);
  });

  it("pattern preview shows an invalid fromCanonical entry and exits 1", async () => {
    const root = writePreviewRoot({
      fromCanonical: { lcc: { "science-mathematics": ["NOT-IN-LCC"] } },
    });

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "lcc", "--json"], { from: "user" });

    const parsed = JSON.parse(output) as {
      issues: Array<{ code: string; severity: string; message: string }>;
    };
    expect(
      parsed.issues.some(
        (i) =>
          i.code === "unmapped_target" && i.severity === "error" && i.message.includes("NOT-IN-LCC")
      )
    ).toBe(true);
    expect(process.exitCode).toBe(1);
  });

  it("pattern preview table output lists invalid mappings and exits 1", async () => {
    const root = writePreviewRoot({
      toCanonical: { "cdd-typo": { "500": "science-mathematics" } },
    });

    let output = "";
    vi.spyOn(process.stdout, "write").mockImplementation((chunk) => {
      output += String(chunk);
      return true;
    });

    await patternCommand.parseAsync(["preview", root, "--to", "lcc"], { from: "user" });

    expect(output).toContain("unknown_scheme");
    expect(output).toContain("cdd-typo");
    expect(process.exitCode).toBe(1);
  });
});
