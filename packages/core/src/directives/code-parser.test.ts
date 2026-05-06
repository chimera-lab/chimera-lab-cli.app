import { describe, expect, it } from "vitest";
import { parseCodeDirectives, DirectiveParseError } from "./parser.js";

// ─── parseCodeDirectives tests ────────────────────────────────────────────────

describe("parseCodeDirectives", () => {
  it("returns empty array when there are no <code> directives", () => {
    const src = "# Hello\n\nSome text.\n";
    const nodes = parseCodeDirectives(src);
    expect(nodes).toHaveLength(0);
  });

  it("parses a pending <code> with a single <data><var> child", () => {
    const src = [
      '<!-- <code lang="bash"> -->',
      '<!-- <data name="REPO_SRC"> -->',
      '<!-- <var key="repo.remote"> --><!-- </var> -->',
      '<!-- </data> -->',
      "```bash",
      "git clone $REPO_SRC",
      "```",
      "<!-- </code> -->",
    ].join("\n");

    const nodes = parseCodeDirectives(src);
    expect(nodes).toHaveLength(1);

    const code = nodes[0]!;
    expect(code.type).toBe("code");
    expect(code.lang).toBe("bash");
    expect(code.applied).toBe(false);
    expect(code.codeBody).toBe("git clone $REPO_SRC\n");
    expect(code.dataChildren).toHaveLength(1);

    const data = code.dataChildren[0]!;
    expect(data.type).toBe("code-data");
    expect(data.name).toBe("REPO_SRC");
    expect(data.child.type).toBe("var");
    expect(data.child.key).toBe("repo.remote");
  });

  it("parses a <code> with multiple <data> children", () => {
    const src = [
      '<!-- <code lang="bash"> -->',
      '<!-- <data name="REPO_SRC"> -->',
      '<!-- <var key="repo.remote"> --><!-- </var> -->',
      '<!-- </data> -->',
      '<!-- <data name="BRANCH"> -->',
      '<!-- <var key="repo.branch"> --><!-- </var> -->',
      '<!-- </data> -->',
      "```bash",
      "git clone -b $BRANCH $REPO_SRC",
      "```",
      "<!-- </code> -->",
    ].join("\n");

    const nodes = parseCodeDirectives(src);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]!.dataChildren).toHaveLength(2);
    expect(nodes[0]!.dataChildren[0]!.name).toBe("REPO_SRC");
    expect(nodes[0]!.dataChildren[1]!.name).toBe("BRANCH");
  });

  it("throws DirectiveParseError when <code> is missing lang attribute", () => {
    const src = [
      "<!-- <code> -->",
      "```bash",
      "git clone $REPO",
      "```",
      "<!-- </code> -->",
    ].join("\n");
    expect(() => parseCodeDirectives(src)).toThrow(DirectiveParseError);
  });

  it("throws DirectiveParseError when fenced code block is missing inside <code>", () => {
    const src = [
      '<!-- <code lang="bash"> -->',
      '<!-- <data name="REPO_SRC"> -->',
      '<!-- <var key="repo.remote"> --><!-- </var> -->',
      '<!-- </data> -->',
      "<!-- </code> -->",
    ].join("\n");
    expect(() => parseCodeDirectives(src)).toThrow(DirectiveParseError);
  });

  it("records correct source range offsets", () => {
    const prefix = "# Title\n\n";
    const directive = [
      '<!-- <code lang="bash"> -->',
      "```bash",
      "echo hi",
      "```",
      "<!-- </code> -->",
    ].join("\n");
    const src = prefix + directive;

    const nodes = parseCodeDirectives(src);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]!.range.start).toBe(prefix.length);
    expect(nodes[0]!.range.end).toBe(src.length);
  });
});
