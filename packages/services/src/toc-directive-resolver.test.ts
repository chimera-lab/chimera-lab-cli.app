import { describe, expect, it } from "vitest";
import type { TocDirective } from "@chimera-lab/core";
import { TocDirectiveResolver } from "./toc-directive-resolver.js";

function makeDirective(applied = false): TocDirective {
  return {
    type: "toc",
    applied,
    line: 1,
    rawOpen: applied ? "<!-- <toc applied> -->" : "<!-- <toc> -->",
    rawClose: "<!-- </toc> -->",
    innerContent: "",
  };
}

describe("TocDirectiveResolver", () => {
  it("generates TOC from document headers", () => {
    const resolver = new TocDirectiveResolver();
    const content = [
      "# :file_folder: My Project",
      "",
      "## :telescope: Overview",
      "",
      "Some content",
      "",
      "## :clipboard: Requirements",
      "",
      "More content",
      "",
      "## :scroll: License",
    ].join("\n");

    const result = resolver.resolve(makeDirective(), content);

    expect(result.success).toBe(true);
    expect(result.content).toContain("Overview");
    expect(result.content).toContain("Requirements");
    expect(result.content).toContain("License");
  });

  it("excludes Table of Contents header from TOC", () => {
    const resolver = new TocDirectiveResolver();
    const content = [
      "# :file_folder: My Project",
      "",
      "## :book: Table of Contents",
      "",
      "<!-- toc -->",
      "",
      "## :telescope: Overview",
      "",
      "## :scroll: License",
    ].join("\n");

    const result = resolver.resolve(makeDirective(), content);

    expect(result.success).toBe(true);
    expect(result.content).not.toMatch(/table of contents/i);
    expect(result.content).toContain("Overview");
    expect(result.content).toContain("License");
  });

  it("links entries with same-document fragments, without a ./ prefix", () => {
    const resolver = new TocDirectiveResolver();
    const content = ["## :telescope: Overview", "", "## Requirements"].join("\n");

    const result = resolver.resolve(makeDirective(), content);

    expect(result.content).toContain("](#telescope-overview)");
    expect(result.content).toContain("](#requirements)");
    expect(result.content).not.toContain("./#");
  });

  it("returns placeholder when no headers found", () => {
    const resolver = new TocDirectiveResolver();
    const content = "Just plain text, no headers.";

    const result = resolver.resolve(makeDirective(), content);

    expect(result.success).toBe(true);
    expect(result.content).toBe("_No headers found._");
  });

  it("generates proper indentation for nested headers", () => {
    const resolver = new TocDirectiveResolver();
    const content = [
      "# :file_folder: Project",
      "",
      "## :telescope: Overview",
      "",
      "### :star: Features",
      "",
      "## :scroll: License",
    ].join("\n");

    const result = resolver.resolve(makeDirective(), content);

    expect(result.success).toBe(true);
    const lines = result.content!.split("\n");
    // H1 at root level, H2 indented once, H3 indented twice
    expect(lines.some((l) => l.startsWith("- "))).toBe(true);
    expect(lines.some((l) => l.startsWith("  - "))).toBe(true);
    expect(lines.some((l) => l.startsWith("    - "))).toBe(true);
  });
});
