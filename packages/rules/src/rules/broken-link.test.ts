import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { BrokenLinkRule } from "./broken-link.js";
import type { DocumentContext } from "../base.js";

// ─── Helpers ──────────────────────────────────────────────────────────────────

let repoRoot: string;

function writeRepoFile(relPath: string): void {
  const absPath = join(repoRoot, relPath);
  mkdirSync(dirname(absPath), { recursive: true });
  writeFileSync(absPath, "# file\n");
}

function makeContext(
  content: string,
  links: DocumentContext["document"]["links"]
): DocumentContext {
  return {
    document: {
      headers: [],
      codeBlocks: [],
      links,
      listItems: [],
      tables: [],
      content,
    },
    filePath: join(repoRoot, "docs/sub/a.md"),
    repoRoot,
    config: {},
  };
}

function link(
  href: string,
  text: string,
  line: number
): DocumentContext["document"]["links"][number] {
  return { href, text, line, isExternal: false };
}

// ─── Tests ─────────────────────────────────────────────────────────────────────

describe("BrokenLinkRule.fix", () => {
  const rule = new BrokenLinkRule();

  beforeEach(() => {
    repoRoot = mkdtempSync(join(tmpdir(), "broken-link-"));
    writeRepoFile("docs/guide/intro.md");
    writeRepoFile("docs/sub/a.md");
  });

  afterEach(() => {
    rmSync(repoRoot, { recursive: true, force: true });
  });

  it("rewrites only the destination when the link text equals the broken path", () => {
    const content = "- [docs/guide/intro.md](docs/guide/intro.md)";
    const ctx = makeContext(content, [link("docs/guide/intro.md", "docs/guide/intro.md", 1)]);

    expect(rule.fix(ctx)).toBe("- [docs/guide/intro.md](../guide/intro.md)");
  });

  it("fixes each broken destination when the same href appears twice on one line", () => {
    const content = "[docs/guide/intro.md](docs/guide/intro.md) and [x](docs/guide/intro.md)";
    const ctx = makeContext(content, [
      link("docs/guide/intro.md", "docs/guide/intro.md", 1),
      link("docs/guide/intro.md", "x", 1),
    ]);

    expect(rule.fix(ctx)).toBe(
      "[docs/guide/intro.md](../guide/intro.md) and [x](../guide/intro.md)"
    );
  });

  it("keeps the anchor when correcting a path", () => {
    const content = "- [Start](docs/guide/intro.md#start)";
    const ctx = makeContext(content, [link("docs/guide/intro.md#start", "Start", 1)]);

    expect(rule.fix(ctx)).toBe("- [Start](../guide/intro.md#start)");
  });
});
