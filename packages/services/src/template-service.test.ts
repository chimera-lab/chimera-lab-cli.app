import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { TemplateService } from "./template-service.js";

const GIT_ARGS = ["-c", "user.name=t", "-c", "user.email=t@t"];

function git(cwd: string, ...args: string[]): string {
  return execFileSync("git", [...GIT_ARGS, ...args], { cwd, encoding: "utf-8" }).trim();
}

function writeFiles(dir: string, files: Record<string, string>): void {
  for (const [name, content] of Object.entries(files)) {
    writeFileSync(join(dir, name), content);
  }
}

// Template at the applied commit.
const TEMPLATE_V1: Record<string, string> = {
  "README.md": "# Title\n\nIntro paragraph.\n\n## Usage\n\nRun it.\n",
  "GUIDE.md": "Shared paragraph.\n",
  "config.json": '{\n  "name": "a"\n}\n',
};

// Template after a newer commit: touches README (usage block), GUIDE (same paragraph), config (name).
const TEMPLATE_V2: Record<string, string> = {
  "README.md": "# Title\n\nIntro paragraph.\n\n## Usage\n\nRun it with flags.\n",
  "GUIDE.md": "Template paragraph.\n",
  "config.json": '{\n  "name": "b"\n}\n',
};

// Local edits on top of v1: README intro (different block), GUIDE (same paragraph), config (new key).
const LOCAL: Record<string, string> = {
  "README.md": "# Title\n\nIntro edited locally.\n\n## Usage\n\nRun it.\n",
  "GUIDE.md": "Local paragraph.\n",
  "config.json": '{\n  "name": "a",\n  "local": true\n}\n',
};

describe("TemplateService.upgrade", () => {
  let root: string;
  let templatePath: string;
  let repoPath: string;

  const read = (file: string): string => readFileSync(join(repoPath, file), "utf-8");

  beforeEach(() => {
    root = mkdtempSync(join(tmpdir(), "cl-template-upgrade-"));
    templatePath = join(root, "template");
    repoPath = join(root, "repo");
    mkdirSync(templatePath);
    mkdirSync(repoPath);

    git(templatePath, "init", "-q");
    writeFiles(templatePath, TEMPLATE_V1);
    git(templatePath, "add", "-A");
    git(templatePath, "commit", "-q", "-m", "v1");
    const appliedHash = git(templatePath, "rev-parse", "HEAD");
    writeFiles(templatePath, TEMPLATE_V2);
    git(templatePath, "commit", "-q", "-am", "v2");

    writeFiles(repoPath, LOCAL);
    mkdirSync(join(repoPath, ".chimera-lab"));
    writeFileSync(
      join(repoPath, ".chimera-lab", "meta.json"),
      JSON.stringify({ repo: { templateHash: appliedHash } })
    );
  });

  afterEach(() => {
    rmSync(root, { recursive: true, force: true });
  });

  it("merges local and template changes that touch different blocks", () => {
    const result = new TemplateService(root).upgrade(repoPath, templatePath, {});

    expect(result.updatedFiles).toHaveLength(2);
    expect(result.updatedFiles).toEqual(expect.arrayContaining(["README.md", "config.json"]));
    expect(read("README.md")).toBe(
      "# Title\n\nIntro edited locally.\n\n## Usage\n\nRun it with flags.\n"
    );
    expect(JSON.parse(read("config.json"))).toEqual({ name: "b", local: true });
  });

  it("writes conflicting content with markers and reports the file", () => {
    const result = new TemplateService(root).upgrade(repoPath, templatePath, {});

    expect(result.conflictedFiles).toEqual(["GUIDE.md"]);
    expect(read("GUIDE.md")).toBe(
      "<<<<<<< local\nLocal paragraph.\n=======\nTemplate paragraph.\n>>>>>>> template\n"
    );
  });

  it("discards local edits when overwrite is true", () => {
    const result = new TemplateService(root).upgrade(repoPath, templatePath, { overwrite: true });

    expect(result.conflictedFiles).toEqual([]);
    expect(read("README.md")).toBe(TEMPLATE_V2["README.md"]);
    expect(read("GUIDE.md")).toBe(TEMPLATE_V2["GUIDE.md"]);
    expect(read("config.json")).toBe(TEMPLATE_V2["config.json"]);
  });

  it("reports merges without writing anything in dry-run", () => {
    const result = new TemplateService(root).upgrade(repoPath, templatePath, { dryRun: true });

    expect(result.conflictedFiles).toEqual(["GUIDE.md"]);
    expect(result.updatedFiles).toHaveLength(2);
    expect(read("README.md")).toBe(LOCAL["README.md"]);
    expect(read("GUIDE.md")).toBe(LOCAL["GUIDE.md"]);
    expect(read("config.json")).toBe(LOCAL["config.json"]);
  });

  it("previews the content that upgrade writes, without touching the repo", () => {
    const service = new TemplateService(root);
    const preview = service.previewUpgrade(repoPath, templatePath, {});

    expect(read("README.md")).toBe(LOCAL["README.md"]);
    const conflict = preview.find((change) => change.file === "GUIDE.md");
    expect(conflict?.action).toBe("conflict");
    expect(conflict?.before?.toString("utf-8")).toBe(LOCAL["GUIDE.md"]);

    service.upgrade(repoPath, templatePath, {});
    for (const change of preview) {
      expect(read(change.file)).toBe(change.after?.toString("utf-8"));
    }
  });

  it("previews upstream changes without moving the local template checkout", async () => {
    const upstreamRev = git(templatePath, "rev-parse", "HEAD");
    git(templatePath, "checkout", "-q", "HEAD~1");
    const localRev = git(templatePath, "rev-parse", "HEAD");

    const preview = await new TemplateService(root).previewUpstreamUpgrade(
      repoPath,
      templatePath,
      upstreamRev
    );

    expect(preview.find((change) => change.file === "GUIDE.md")?.action).toBe("conflict");
    expect(preview.find((change) => change.file === "README.md")?.after?.toString("utf-8")).toBe(
      "# Title\n\nIntro edited locally.\n\n## Usage\n\nRun it with flags.\n"
    );
    expect(git(templatePath, "rev-parse", "HEAD")).toBe(localRev);
    expect(git(templatePath, "worktree", "list").split("\n")).toHaveLength(1);
  });
});
