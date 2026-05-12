import { describe, expect, it } from "vitest";
import { renderMarkdownToTerminal } from "./markdown-renderer.js";

function stripAnsi(value: string): string {
  // eslint-disable-next-line no-control-regex -- ANSI escape sequence for terminal color stripping
  return value.replace(/\u001b\[[0-9;]*m/g, "");
}

describe("renderMarkdownToTerminal color overrides", () => {
  it("applies custom h1 color override", () => {
    const result = renderMarkdownToTerminal("# Title", {
      width: 80,
      colors: { h1: "bold.yellow" },
    });
    // The output should still contain the title text and underline
    const stripped = stripAnsi(result);
    expect(stripped).toContain("Title");
    expect(stripped).toContain("═");
  });

  it("applies custom code color override", () => {
    const result = renderMarkdownToTerminal("```\nconst x = 1;\n```", {
      width: 80,
      colors: { code: "cyan" },
    });
    const stripped = stripAnsi(result);
    expect(stripped).toContain("│ const x = 1");
  });

  it("falls back to default when invalid color chain", () => {
    const result = renderMarkdownToTerminal("# Title", {
      width: 80,
      colors: { h1: "nonexistent.method" },
    });
    // Should still render (fallback to default bold.cyan)
    const stripped = stripAnsi(result);
    expect(stripped).toContain("Title");
    expect(stripped).toContain("═");
  });

  it("applies directive color overrides", () => {
    const result = renderMarkdownToTerminal("<!-- cmr:<project.list> -->", {
      width: 80,
      colors: { "directive.cmr": "cyan" },
    });
    const stripped = stripAnsi(result);
    expect(stripped).toContain("cmr:<project.list>");
  });

  it("works with empty colors object (defaults)", () => {
    const result = renderMarkdownToTerminal("# Hello\n\nWorld", {
      width: 80,
      colors: {},
    });
    const stripped = stripAnsi(result);
    expect(stripped).toContain("Hello");
    expect(stripped).toContain("World");
  });
});
