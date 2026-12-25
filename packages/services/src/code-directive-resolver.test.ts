import { describe, expect, it, vi } from "vitest";
import { resolveCodeDirectives } from "./code-directive-resolver.js";
import { parseCodeDirectives } from "@chimera-lab/core";

// ─── Helpers ──────────────────────────────────────────────────────────────────

/** Build a minimal bash <code> directive source with the given code body lines. */
function buildBashSrc(codeLines: string[]): string {
  return [
    '<!-- <code lang="bash"> -->',
    '<!-- <data name="REPO_SRC"> -->',
    '<!-- <var key="repo.remote"> --><!-- </var> -->',
    "<!-- </data> -->",
    "```bash",
    ...codeLines,
    "```",
    "<!-- </code> -->",
  ].join("\n");
}

// ─── resolveCodeDirectives tests ─────────────────────────────────────────────

describe("resolveCodeDirectives", () => {
  it("prepends shell-style var for bash when REPO_SRC not in block", () => {
    const content = buildBashSrc(["git clone $REPO_SRC"]);
    const nodes = parseCodeDirectives(content);
    const result = resolveCodeDirectives(
      nodes,
      { "repo.remote": "https://github.com/x/y" },
      content
    );
    expect(result).toContain("REPO_SRC=https://github.com/x/y");
    expect(result).toContain("git clone $REPO_SRC");
  });

  it("preserves directive wrapper after resolution (idempotent structure)", () => {
    const content = buildBashSrc(["git clone $REPO_SRC"]);
    const nodes = parseCodeDirectives(content);
    const result = resolveCodeDirectives(
      nodes,
      { "repo.remote": "https://github.com/x/y" },
      content
    );
    // Directive tags must survive so the file can be re-rendered
    expect(result).toContain('<!-- <code lang="bash"> -->');
    expect(result).toContain("<!-- </code> -->");
    expect(result).toContain('<!-- <data name="REPO_SRC"> -->');
    // Re-parsing the output must produce the same number of code nodes
    const reNodes = parseCodeDirectives(result);
    expect(reNodes).toHaveLength(nodes.length);
  });

  it("does not inject duplicate when REPO_SRC already declared in block", () => {
    const content = buildBashSrc(["REPO_SRC=https://github.com/x/y", "git clone $REPO_SRC"]);
    const nodes = parseCodeDirectives(content);
    const result = resolveCodeDirectives(
      nodes,
      { "repo.remote": "https://github.com/x/y" },
      content
    );
    // REPO_SRC= appears exactly once (the original line, no duplicate prepended)
    const matches = result.match(/REPO_SRC=/g);
    expect(matches).toHaveLength(1);
  });

  it("replaces a cmr-generated declaration when the var value changes on re-render", () => {
    const first = resolveCodeDirectives(
      parseCodeDirectives(buildBashSrc(["git clone $REPO_SRC"])),
      { "repo.remote": "https://github.com/old/repo" },
      buildBashSrc(["git clone $REPO_SRC"])
    );
    const rerendered = resolveCodeDirectives(
      parseCodeDirectives(first),
      { "repo.remote": "https://github.com/new/repo" },
      first
    );
    expect(rerendered).toContain("REPO_SRC=https://github.com/new/repo # cmr");
    expect(rerendered).not.toContain("old/repo");
    expect(rerendered.match(/REPO_SRC=/g)).toHaveLength(1);
  });

  it("is idempotent when the value has not changed", () => {
    const vars = { "repo.remote": "https://github.com/x/y" };
    const first = resolveCodeDirectives(
      parseCodeDirectives(buildBashSrc(["git clone $REPO_SRC"])),
      vars,
      buildBashSrc(["git clone $REPO_SRC"])
    );
    const second = resolveCodeDirectives(parseCodeDirectives(first), vars, first);
    expect(second).toBe(first);
  });

  it("leaves a hand-written declaration untouched even when the var value differs", () => {
    const content = buildBashSrc(["REPO_SRC=manual-value", "git clone $REPO_SRC"]);
    const result = resolveCodeDirectives(
      parseCodeDirectives(content),
      { "repo.remote": "https://github.com/x/y" },
      content
    );
    expect(result).toContain("REPO_SRC=manual-value\n");
    expect(result).not.toContain("# cmr");
  });

  it("keeps values containing $ patterns intact", () => {
    const content = buildBashSrc(["git clone $REPO_SRC"]);
    const result = resolveCodeDirectives(
      parseCodeDirectives(content),
      { "repo.remote": "https://x.y/$&/$$" },
      content
    );
    expect(result).toContain("REPO_SRC=https://x.y/$&/$$ # cmr");
  });

  it("skips injection for html lang (MarkupLanguage)", () => {
    const content = [
      '<!-- <code lang="html"> -->',
      '<!-- <data name="APP_URL"> -->',
      '<!-- <var key="app.url"> --><!-- </var> -->',
      "<!-- </data> -->",
      "```html",
      '<a href="APP_URL">click</a>',
      "```",
      "<!-- </code> -->",
    ].join("\n");
    const nodes = parseCodeDirectives(content);
    const result = resolveCodeDirectives(nodes, { "app.url": "https://example.com" }, content);
    expect(result).not.toContain("const APP_URL");
    expect(result).not.toContain("APP_URL=");
    expect(result).toContain('<a href="APP_URL">click</a>');
    expect(result).toContain('<!-- <code lang="html"> -->');
    expect(result).toContain("<!-- </code> -->");
  });

  it("prepends const declaration for js lang", () => {
    const content = [
      '<!-- <code lang="js"> -->',
      '<!-- <data name="API_URL"> -->',
      '<!-- <var key="api.url"> --><!-- </var> -->',
      "<!-- </data> -->",
      "```js",
      "fetch(API_URL)",
      "```",
      "<!-- </code> -->",
    ].join("\n");
    const nodes = parseCodeDirectives(content);
    const result = resolveCodeDirectives(nodes, { "api.url": "https://api.x.com" }, content);
    expect(result).toContain('const API_URL = "https://api.x.com"');
    expect(result).toContain("fetch(API_URL)");
    expect(result).toContain('<!-- <code lang="js"> -->');
    expect(result).toContain("<!-- </code> -->");
  });

  it("warns and skips injection when var key is not found in vars dict", () => {
    const content = buildBashSrc(["git clone $REPO_SRC"]);
    const nodes = parseCodeDirectives(content);
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const result = resolveCodeDirectives(nodes, {}, content);
    expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining('"repo.remote"'));
    expect(result).not.toContain("REPO_SRC=");
    expect(result).toContain("git clone $REPO_SRC");
    // Directive must still be present even when no injection happened
    expect(result).toContain('<!-- <code lang="bash"> -->');
    expect(result).toContain("<!-- </code> -->");
    warnSpy.mockRestore();
  });

  it("returns content unchanged when no code nodes are provided", () => {
    const content = "# Hello\n\nSome text.\n";
    const result = resolveCodeDirectives([], {}, content);
    expect(result).toBe(content);
  });
});
