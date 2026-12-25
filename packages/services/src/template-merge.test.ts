import { describe, expect, it } from "vitest";
import { mergeTemplateFile } from "./template-merge.js";

const buf = (text: string): Buffer => Buffer.from(text, "utf-8");
const text = (result: { content: Buffer | null }): string =>
  result.content?.toString("utf-8") ?? "";

describe("mergeTemplateFile", () => {
  it("merges markdown edits made in different blocks without conflicts", () => {
    const base = "# Title\n\nIntro paragraph.\n\n## Usage\n\nRun it.\n";
    const ours = "# Title\n\nIntro paragraph edited locally.\n\n## Usage\n\nRun it.\n";
    const theirs = "# Title\n\nIntro paragraph.\n\n## Usage\n\nRun it with flags.\n";

    const result = mergeTemplateFile({
      file: "DEVELOPMENT.md",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(0);
    expect(text(result)).toBe(
      "# Title\n\nIntro paragraph edited locally.\n\n## Usage\n\nRun it with flags.\n"
    );
  });

  it("writes git-style markers when the same markdown block changed on both sides", () => {
    const base = "# Title\n\nShared paragraph.\n";
    const ours = "# Title\n\nLocal paragraph.\n";
    const theirs = "# Title\n\nTemplate paragraph.\n";

    const result = mergeTemplateFile({
      file: "README.md",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(1);
    expect(text(result)).toContain(
      "<<<<<<< local\nLocal paragraph.\n=======\nTemplate paragraph.\n>>>>>>> template"
    );
  });

  it("keeps a local JSON key and applies a template change to another key", () => {
    const base = '{\n  "name": "a",\n  "version": "1"\n}\n';
    const ours = '{\n  "name": "a",\n  "version": "1",\n  "local": true\n}\n';
    const theirs = '{\n  "name": "b",\n  "version": "1"\n}\n';

    const result = mergeTemplateFile({
      file: "config.json",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(0);
    expect(JSON.parse(text(result))).toEqual({ name: "b", version: "1", local: true });
  });

  it("writes JSON conflicts as markers when the same key changed on both sides", () => {
    const base = '{\n  "name": "a"\n}\n';
    const ours = '{\n  "name": "local"\n}\n';
    const theirs = '{\n  "name": "template"\n}\n';

    const result = mergeTemplateFile({
      file: "config.json",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(1);
    expect(text(result)).toBe(
      '{\n  <<<<<<< local\n  "name": "local"\n  =======\n  "name": "template"\n  >>>>>>> template\n}\n'
    );
  });

  it("merges YAML keys and indents nested conflicts to the conflicting key", () => {
    const base = "service:\n  port: 80\n  host: a\n";
    const ours = "service:\n  port: 8080\n  host: a\n";
    const theirs = "service:\n  port: 9090\n  host: a\n";

    const result = mergeTemplateFile({
      file: "app.yaml",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(1);
    expect(text(result)).toBe(
      [
        "service:",
        "  <<<<<<< local",
        "  port: 8080",
        "  =======",
        "  port: 9090",
        "  >>>>>>> template",
        "  host: a",
        "",
      ].join("\n")
    );
  });

  it("merges plain text line by line", () => {
    const base = "alpha\nbeta\ngamma\n";
    const ours = "alpha local\nbeta\ngamma\n";
    const theirs = "alpha\nbeta\ngamma template\n";

    const result = mergeTemplateFile({
      file: ".gitignore",
      base: buf(base),
      ours: buf(ours),
      theirs: buf(theirs),
    });

    expect(result.conflicts).toBe(0);
    expect(text(result)).toBe("alpha local\nbeta\ngamma template\n");
  });

  it("reports a binary conflict without content", () => {
    const result = mergeTemplateFile({
      file: "logo.png",
      base: Buffer.from([0, 1, 2]),
      ours: Buffer.from([0, 3, 4]),
      theirs: Buffer.from([0, 5, 6]),
    });

    expect(result).toEqual({ content: null, conflicts: 1 });
  });

  it("treats an empty base as unrelated histories and reports conflicts", () => {
    const result = mergeTemplateFile({
      file: "notes.txt",
      base: buf(""),
      ours: buf("local\n"),
      theirs: buf("template\n"),
    });

    expect(result.conflicts).toBe(1);
  });
});
