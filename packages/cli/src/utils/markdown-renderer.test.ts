import { describe, expect, it } from "vitest";
import { renderMarkdownToTerminal } from "./markdown-renderer.js";

function stripAnsi(value: string): string {
  // eslint-disable-next-line no-control-regex -- ANSI escape sequence for terminal color stripping
  return value.replace(/\u001b\[[0-9;]*m/g, "");
}

describe("renderMarkdownToTerminal", () => {
  it("renders h1 with double-line underline", () => {
    const out = stripAnsi(renderMarkdownToTerminal("# Title", { width: 80 }));
    expect(out).toContain("Title");
    expect(out).toContain("═");
  });

  it("renders h2 with single-line underline", () => {
    const out = stripAnsi(
      renderMarkdownToTerminal("## Subtitle", { width: 80 })
    );
    expect(out).toContain("Subtitle");
    expect(out).toContain("─");
  });

  it("renders h3 without underline", () => {
    const out = stripAnsi(
      renderMarkdownToTerminal("### Small", { width: 80 })
    );
    expect(out).toContain("Small");
    expect(out).not.toContain("═");
    expect(out).not.toContain("─");
  });

  it("renders fenced code block with prefix", () => {
    const md = "```typescript\nconst x = 1;\n```";
    const out = stripAnsi(renderMarkdownToTerminal(md, { width: 80 }));
    expect(out).toContain("│ const x = 1");
    expect(out).toContain("[typescript]");
  });

  it("renders bullet list with bullet markers", () => {
    const md = "- Alpha\n- Beta";
    const out = stripAnsi(renderMarkdownToTerminal(md, { width: 80 }));
    expect(out).toContain("• Alpha");
    expect(out).toContain("• Beta");
  });

  it("renders ordered list with numbers", () => {
    const md = "1. First\n2. Second";
    const out = stripAnsi(renderMarkdownToTerminal(md, { width: 80 }));
    expect(out).toContain("1. First");
    expect(out).toContain("2. Second");
  });

  it("renders table headers", () => {
    const md = "| Name | Value |\n|---|---|\n| foo | bar |";
    const out = stripAnsi(renderMarkdownToTerminal(md, { width: 80 }));
    expect(out).toContain("Name");
    expect(out).toContain("Value");
    expect(out).toContain("foo");
    expect(out).toContain("bar");
    expect(out).toContain("─");
  });

  it("highlights cmr directive", () => {
    const md = "<!-- cmr:<project.list> -->";
    const out = stripAnsi(renderMarkdownToTerminal(md, { width: 80 }));
    expect(out).toContain("cmr:<project.list>");
  });

  it("returns empty for empty input", () => {
    const out = renderMarkdownToTerminal("", { width: 80 });
    expect(out).toBe("");
  });
});
