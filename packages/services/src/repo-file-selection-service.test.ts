import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { RepoFileSelectionService } from "./repo-file-selection-service.js";

describe("RepoFileSelectionService", () => {
  let repoDir: string;
  let templateDir: string;

  beforeEach(() => {
    repoDir = join(tmpdir(), `cl-repo-selector-${Date.now()}`);
    templateDir = join(repoDir, "template");
    mkdirSync(join(templateDir, ".github", "workflows"), { recursive: true });
    mkdirSync(join(templateDir, "docs"), { recursive: true });
    writeFileSync(join(templateDir, "README.md"), "# Title\n");
    writeFileSync(join(templateDir, ".github", "workflows", "ci.yml"), "name: ci\n");
    writeFileSync(join(templateDir, "docs", "guide.md"), "guide\n");
  });

  afterEach(() => {
    rmSync(repoDir, { recursive: true, force: true });
    vi.restoreAllMocks();
  });

  it("lists managed template files from top-level files and managed directories", () => {
    const service = new RepoFileSelectionService(repoDir, {
      listFiles: vi.fn().mockResolvedValue([]),
      getSubmodulePaths: vi.fn().mockResolvedValue([]),
    });

    expect(service.listManagedTemplateFiles(templateDir)).toEqual([
      ".github/workflows/ci.yml",
      "docs/guide.md",
      "README.md",
    ]);
  });

  it("filters files inside submodule paths from git ls-files output", async () => {
    const service = new RepoFileSelectionService(repoDir, {
      listFiles: vi.fn().mockResolvedValue([
        "README.md",
        ".chimera-lab/.template",
        ".chimera-lab/.template/README.md",
        "docs/guide.md",
      ]),
      getSubmodulePaths: vi.fn().mockResolvedValue([".chimera-lab/.template"]),
    });

    await expect(service.listRepositoryFiles()).resolves.toEqual([
      "README.md",
      "docs/guide.md",
    ]);
  });
});
