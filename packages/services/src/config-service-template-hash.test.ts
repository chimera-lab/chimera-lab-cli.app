import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ConfigService } from "./config-service.js";

describe("ConfigService metadata templateHash", () => {
  let repoDir: string;

  beforeEach(() => {
    repoDir = join(tmpdir(), `cl-template-hash-${Date.now()}`);
    mkdirSync(join(repoDir, ".chimera-lab"), { recursive: true });
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
  });

  it("loads repo.templateHash from meta.json", () => {
    writeFileSync(
      join(repoDir, ".chimera-lab", "meta.json"),
      JSON.stringify({
        repo: {
          template: "org.template",
          templateHash: "abc123",
        },
      })
    );

    const service = new ConfigService(repoDir);
    const metadata = service.loadMetadata();

    expect(metadata?.repo?.template).toBe("org.template");
    expect(metadata?.repo?.templateHash).toBe("abc123");
  });
});
