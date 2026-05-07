/**
 * Tests for the syncDirectives core logic exported from template.ts
 */

import { mkdirSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { syncDirectives } from "./template.js";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeTmpRepo(nameSuffix: string): string {
  const dir = join(
    tmpdir(),
    `cl-tpl-test-${Date.now()}-${Math.random().toString(36).slice(2, 8)}.${nameSuffix}`
  );
  mkdirSync(dir, { recursive: true });
  return dir;
}

function writeReadme(dir: string, content: string): void {
  writeFileSync(join(dir, "README.md"), content, "utf-8");
}

function readReadme(dir: string): string {
  return readFileSync(join(dir, "README.md"), "utf-8");
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("syncDirectives", () => {
  let repoDir: string;

  afterEach(() => {
    if (repoDir) rmSync(repoDir, { recursive: true, force: true });
  });

  describe("topic repository (.topic suffix)", () => {
    beforeEach(() => {
      repoDir = makeTmpRepo("topic");
    });

    it("dry-run: already present — returns alreadyPresent, no file change", () => {
      writeReadme(
        repoDir,
        `# My Topic\n\n<!-- <cmr cmd="submodule.list"> --><!-- </cmr> -->\n`
      );

      const result = syncDirectives(repoDir, { dryRun: true });

      expect(result.alreadyPresent).toContain("submodule.list");
      expect(result.injected).toHaveLength(0);

      // File must not be modified in dry-run
      const diskContent = readReadme(repoDir);
      expect(diskContent).toContain('<!-- <cmr cmd="submodule.list"> -->');
      const occurrences = (diskContent.match(/<!-- <cmr cmd="submodule\.list"/g) ?? []).length;
      expect(occurrences).toBe(1);
    });

    it("dry-run: missing directive — returns injected list, no file change", () => {
      writeReadme(repoDir, `# My Topic\n\nSome content.\n`);

      const result = syncDirectives(repoDir, { dryRun: true });

      expect(result.injected).toContain("submodule.list");
      expect(result.alreadyPresent).toHaveLength(0);

      // File must NOT be modified in dry-run
      const diskContent = readReadme(repoDir);
      expect(diskContent).not.toContain('<!-- <cmr cmd="submodule.list"');

      // Returned content should contain the directive even though disk is unchanged
      expect(result.content).toContain('<!-- <cmr cmd="submodule.list"');
    });

    it("injects missing directive when not in dry-run mode", () => {
      writeReadme(repoDir, `# My Topic\n\nSome content.\n`);

      const result = syncDirectives(repoDir);

      expect(result.injected).toContain("submodule.list");
      const diskContent = readReadme(repoDir);
      expect(diskContent).toContain('<!-- <cmr cmd="submodule.list"> --><!-- </cmr> -->');
    });

    it("idempotent: running twice produces the same file content", () => {
      writeReadme(repoDir, `# My Topic\n\nSome content.\n`);

      syncDirectives(repoDir);
      const afterFirst = readReadme(repoDir);

      const second = syncDirectives(repoDir);
      const afterSecond = readReadme(repoDir);

      expect(afterSecond).toBe(afterFirst);
      expect(second.injected).toHaveLength(0);
      expect(second.alreadyPresent).toContain("submodule.list");

      const occurrences = (afterSecond.match(/<!-- <cmr cmd="submodule\.list"/g) ?? []).length;
      expect(occurrences).toBe(1);
    });

    it("injects before the last <!-- </llm> --> when present", () => {
      const llmBlock =
        `# My Topic\n\n<!-- <llm prompt="Overview" applied> -->\n\nSome text.\n\n<!-- </llm> -->\n`;
      writeReadme(repoDir, llmBlock);

      syncDirectives(repoDir);

      const content = readReadme(repoDir);
      const directiveIdx = content.indexOf('<!-- <cmr cmd="submodule.list"');
      const llmCloseIdx = content.lastIndexOf("<!-- </llm> -->");
      expect(directiveIdx).toBeGreaterThan(-1);
      expect(directiveIdx).toBeLessThan(llmCloseIdx);
    });
  });

  describe("template repository (.template suffix)", () => {
    beforeEach(() => {
      repoDir = makeTmpRepo("template");
    });

    it("returns empty injected/alreadyPresent for .template type (no requiredDirectives)", () => {
      writeReadme(repoDir, `# My Template\n`);

      const result = syncDirectives(repoDir, { dryRun: true });

      expect(result.injected).toHaveLength(0);
      expect(result.alreadyPresent).toHaveLength(0);
      expect(result.repoType).toBe("template");

      // File unchanged
      expect(readReadme(repoDir)).toBe("# My Template\n");
    });
  });

  describe("--path override", () => {
    beforeEach(() => {
      repoDir = makeTmpRepo("topic");
    });

    it("reads from and writes to the specified path", () => {
      const customPath = join(repoDir, "CUSTOM.md");
      writeFileSync(customPath, `# Custom\n`, "utf-8");

      const result = syncDirectives(repoDir, { readmePath: customPath });

      expect(result.injected).toContain("submodule.list");
      const diskContent = readFileSync(customPath, "utf-8");
      expect(diskContent).toContain('<!-- <cmr cmd="submodule.list"');
    });
  });
});
