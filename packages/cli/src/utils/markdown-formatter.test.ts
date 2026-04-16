import { describe, expect, it } from "vitest";
import {
  renderMarkdownCard,
  renderMarkdownList,
  renderMarkdownStats,
  renderMarkdownTable,
  renderMarkdownTree,
} from "./markdown-formatter.js";

describe("renderMarkdownTable", () => {
  it("produces pipe-separated header row", () => {
    const result = renderMarkdownTable(["Name", "Value"], [["a", "1"]]);
    expect(result).toContain("| Name | Value |");
  });

  it("includes separator row with dashes", () => {
    const result = renderMarkdownTable(["A", "B"], []);
    expect(result).toContain("| --- | --- |");
  });

  it("renders correct number of rows", () => {
    const result = renderMarkdownTable(
      ["H"],
      [["r1"], ["r2"], ["r3"]],
    );
    const lines = result.split("\n");
    // header + separator + 3 data rows
    expect(lines).toHaveLength(5);
  });

  it("renders data rows with pipes", () => {
    const result = renderMarkdownTable(["X"], [["hello"]]);
    expect(result).toContain("| hello |");
  });
});

describe("renderMarkdownTree", () => {
  it("indents nodes according to level", () => {
    const result = renderMarkdownTree([
      { name: "root", level: 0 },
      { name: "child", level: 1 },
      { name: "grandchild", level: 2 },
    ]);
    const lines = result.split("\n");
    expect(lines[0]).toMatch(/^📁/);
    expect(lines[1]).toMatch(/^ {2}📁/);
    expect(lines[2]).toMatch(/^ {4}📁/);
  });

  it("uses 📚 icon for .topic suffix", () => {
    const result = renderMarkdownTree([
      { name: "science", level: 0, suffix: ".topic" },
    ]);
    expect(result).toContain("📚");
    expect(result).toContain("(.topic)");
  });

  it("uses custom icon when provided", () => {
    const result = renderMarkdownTree([
      { name: "item", level: 0, suffix: ".topic", icon: "star" },
    ]);
    // custom icon overrides the default 📚
    expect(result).not.toContain("📚");
  });

  it("omits suffix text when suffix is not provided", () => {
    const result = renderMarkdownTree([{ name: "plain", level: 0 }]);
    expect(result).not.toContain("(");
    expect(result).toContain("**plain**");
  });
});

describe("renderMarkdownList", () => {
  it("uses dash prefix for unordered list", () => {
    const result = renderMarkdownList(["alpha", "beta"]);
    const lines = result.split("\n");
    expect(lines[0]).toBe("- alpha");
    expect(lines[1]).toBe("- beta");
  });

  it("uses numbered prefix for ordered list", () => {
    const result = renderMarkdownList(["first", "second", "third"], true);
    const lines = result.split("\n");
    expect(lines[0]).toBe("1. first");
    expect(lines[1]).toBe("2. second");
    expect(lines[2]).toBe("3. third");
  });
});

describe("renderMarkdownStats", () => {
  it("renders key-value pairs with bold keys", () => {
    const result = renderMarkdownStats({ Total: 42, Status: "ok" });
    expect(result).toContain("- **Total**: 42");
    expect(result).toContain("- **Status**: ok");
  });

  it("produces one line per entry", () => {
    const result = renderMarkdownStats({ a: "1", b: "2", c: "3" });
    expect(result.split("\n")).toHaveLength(3);
  });
});

describe("renderMarkdownCard", () => {
  it("returns empty string for empty fields", () => {
    expect(renderMarkdownCard([])).toBe("");
  });

  it("returns heading only for a single field", () => {
    const result = renderMarkdownCard([{ label: "Title", value: "Hello" }]);
    expect(result).toBe("### Title\nHello");
  });

  it("returns heading plus table for multiple fields", () => {
    const result = renderMarkdownCard([
      { label: "Title", value: "Hello" },
      { label: "Author", value: "Alice" },
      { label: "Year", value: "2026" },
    ]);
    expect(result).toContain("### Title\nHello");
    expect(result).toContain("| Field | Value |");
    expect(result).toContain("| Author | Alice |");
    expect(result).toContain("| Year | 2026 |");
  });
});
