import { describe, expect, it } from "vitest";
import { parseReferences } from "./references-parser.js";

describe("parseReferences", () => {
  it("returns [] for empty content", () => {
    expect(parseReferences("")).toEqual([]);
  });

  it("returns [] when there is no References section", () => {
    const content = [
      "## Overview",
      "",
      "Some text with [a link](https://example.com) here.",
      "",
    ].join("\n");

    expect(parseReferences(content)).toEqual([]);
  });

  it("extracts links from ## References section", () => {
    const content = [
      "## Overview",
      "",
      "Some intro text.",
      "",
      "## References",
      "",
      "- [Doc A](./docs/a.md)",
      "- [Doc B](./docs/b.md)",
      "",
    ].join("\n");

    expect(parseReferences(content)).toEqual(["./docs/a.md", "./docs/b.md"]);
  });

  it("stops collecting at the next ## header", () => {
    const content = [
      "## References",
      "",
      "- [First](./first.md)",
      "",
      "## Other Section",
      "",
      "- [Second](./second.md)",
      "",
    ].join("\n");

    const result = parseReferences(content);
    expect(result).toContain("./first.md");
    expect(result).not.toContain("./second.md");
  });

  it("handles emoji shortcode prefix on section header", () => {
    const content = [
      "## :books: References",
      "",
      "- [Skill A](./skills/a.md)",
      "",
    ].join("\n");

    expect(parseReferences(content)).toEqual(["./skills/a.md"]);
  });

  it("returns hrefs only, not display text", () => {
    const content = [
      "## References",
      "",
      "- [My Display Text](https://example.org/page)",
      "",
    ].join("\n");

    const result = parseReferences(content);
    expect(result).toEqual(["https://example.org/page"]);
    expect(result).not.toContain("My Display Text");
  });

  it("does not extract links from sections other than References", () => {
    const content = [
      "## Overview",
      "",
      "- [Should Not Appear](./overview-link.md)",
      "",
      "## References",
      "",
      "- [Should Appear](./ref-link.md)",
      "",
      "## Notes",
      "",
      "- [Also Not](./notes-link.md)",
      "",
    ].join("\n");

    const result = parseReferences(content);
    expect(result).toContain("./ref-link.md");
    expect(result).not.toContain("./overview-link.md");
    expect(result).not.toContain("./notes-link.md");
  });

  it("handles Related Topics section as an alias for References", () => {
    const content = [
      "## Related Topics",
      "",
      "- [Topic One](./topic-one.md)",
      "",
    ].join("\n");

    expect(parseReferences(content)).toEqual(["./topic-one.md"]);
  });

  it("handles multiple links on the same line", () => {
    const content = [
      "## References",
      "",
      "See [Alpha](./alpha.md) and [Beta](./beta.md) for details.",
      "",
    ].join("\n");

    expect(parseReferences(content)).toEqual(["./alpha.md", "./beta.md"]);
  });
});
