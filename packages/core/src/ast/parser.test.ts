import { describe, expect, it } from "vitest";
import { MarkdownASTParser } from "./parser.js";

describe("MarkdownASTParser", () => {
  const parser = new MarkdownASTParser();

  it("extracts core document structures", () => {
    const markdown = [
      "# :book: Title",
      "",
      "See [Guide](./guide.md#section) and [Site](https://example.com).",
      "",
      "- first item",
      "- second item",
      "",
      "| Name | Value |",
      "| --- | --- |",
      "| foo | bar |",
      "",
      "```ts",
      "console.log('ok');",
      "```",
      "",
    ].join("\n");

    const doc = parser.parseDocument(markdown, "README.md");

    expect(doc.filePath).toBe("README.md");
    expect(doc.headers).toHaveLength(1);
    expect(doc.headers[0]?.text).toBe("Title");
    expect(doc.headers[0]?.emoji).toBe(":book:");

    expect(doc.codeBlocks).toHaveLength(1);
    expect(doc.codeBlocks[0]?.language).toBe("ts");
    expect(doc.codeBlocks[0]?.content).toContain("console.log");

    expect(doc.links).toHaveLength(2);
    expect(doc.links[0]?.href).toBe("./guide.md#section");
    expect(doc.links[0]?.isExternal).toBe(false);
    expect(doc.links[0]?.anchor).toBe("section");
    expect(doc.links[1]?.isExternal).toBe(true);

    expect(doc.listItems).toHaveLength(2);
    expect(doc.listItems[0]?.ordered).toBe(false);

    expect(doc.tables).toHaveLength(1);
    expect(doc.tables[0]?.rows).toHaveLength(2);
    expect(doc.tables[0]?.rows[0]?.isHeader).toBe(true);
  });

  it("returns empty arrays for empty content", () => {
    const doc = parser.parseDocument("");

    expect(doc.headers).toHaveLength(0);
    expect(doc.codeBlocks).toHaveLength(0);
    expect(doc.links).toHaveLength(0);
    expect(doc.listItems).toHaveLength(0);
    expect(doc.tables).toHaveLength(0);
  });

  it("ignores YAML frontmatter when extracting headings", () => {
    const markdown = [
      "---",
      "name: automation",
      "description: Example",
      "---",
      "",
      "# :file_folder: Automation Knowledge",
      "",
      "## :book: Table of Contents",
    ].join("\n");

    const doc = parser.parseDocument(markdown, "docs/knowledge/automation.knowledge.md");

    expect(doc.headers).toHaveLength(2);
    expect(doc.headers[0]?.text).toBe("Automation Knowledge");
    expect(doc.headers[0]?.line).toBe(6);
    expect(doc.headers[1]?.text).toBe("Table of Contents");
    expect(doc.headers[1]?.line).toBe(8);
  });
});
