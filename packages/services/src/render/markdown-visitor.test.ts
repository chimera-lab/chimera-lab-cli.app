import { describe, expect, it } from "vitest";
import { MarkdownVisitor } from "../render/markdown-visitor.js";
import type { ListNode, TableNode, CardNode } from "@chimera-lab/core";

// ─── MarkdownVisitor.visitList ─────────────────────────────────────────────────

describe("MarkdownVisitor.visitList", () => {
  const visitor = new MarkdownVisitor();

  function makeList(attrs: Record<string, string>, innerContent = ""): ListNode {
    return {
      type: "list",
      attrs,
      rawOpen: `<!-- <list ${Object.entries(attrs)
        .map(([k, v]) => `${k}="${v}"`)
        .join(" ")}> -->`,
      rawClose: "<!-- </list> -->",
      range: { start: 0, end: 0 },
      applied: false,
      dataChildren: [],
      innerContent,
    };
  }

  it("renders an unordered list with text only", () => {
    const node = makeList({ text: "items.*.name" });
    const scope = { items: [{ name: "alpha" }, { name: "beta" }] };
    const result = visitor.visitList(node, scope);
    expect(result).toBe("- alpha\n- beta");
  });

  it("renders an ordered list", () => {
    const node = makeList({ order: "ordered", text: "items.*.name" });
    const scope = { items: [{ name: "first" }, { name: "second" }] };
    const result = visitor.visitList(node, scope);
    expect(result).toBe("1. first\n2. second");
  });

  it("renders items with links", () => {
    const node = makeList({ text: "items.*.name", link: "items.*.url" });
    const scope = {
      items: [
        { name: "chimera-lab", url: "https://github.com/chimera-lab" },
        { name: "chimera-cli", url: "https://github.com/chimera-lab/cli" },
      ],
    };
    const result = visitor.visitList(node, scope);
    expect(result).toContain("[chimera-lab](https://github.com/chimera-lab)");
    expect(result).toContain("[chimera-cli](https://github.com/chimera-lab/cli)");
  });

  it("falls back gracefully when text attribute is missing", () => {
    const node = makeList({});
    const result = visitor.visitList(node, {});
    expect(result).toContain("missing required");
  });

  it("renders placeholder for empty data", () => {
    const node = makeList({ text: "items.*.name" });
    const result = visitor.visitList(node, { items: [] });
    expect(result).toBe("_No items._");
  });
});

// ─── MarkdownVisitor.visitTable ────────────────────────────────────────────────

describe("MarkdownVisitor.visitTable", () => {
  const visitor = new MarkdownVisitor();

  function makeTable(attrs: Record<string, string>): TableNode {
    return {
      type: "table",
      attrs,
      rawOpen: "<!-- <table> -->",
      rawClose: "<!-- </table> -->",
      range: { start: 0, end: 0 },
      applied: false,
      dataChildren: [],
      innerContent: "",
    };
  }

  it("renders a GFM pipe table", () => {
    const node = makeTable({
      name: "repos.*.name",
      suffix: "repos.*.suffix",
    });
    const scope = {
      repos: [
        { name: "chimera-cli", suffix: ".app" },
        { name: "chimera-core", suffix: ".package" },
      ],
    };
    const result = visitor.visitTable(node, scope);
    expect(result).toMatch(/\| name \| suffix \|/);
    expect(result).toMatch(/\| chimera-cli \| \.app \|/);
    expect(result).toMatch(/\| chimera-core \| \.package \|/);
  });

  it("renders placeholder for empty data", () => {
    const node = makeTable({ name: "items.*.name" });
    const result = visitor.visitTable(node, { items: [] });
    expect(result).toBe("_No items._");
  });

  it("returns error message when no columns defined", () => {
    const node = makeTable({});
    const result = visitor.visitTable(node, {});
    expect(result).toContain("no column attributes");
  });

  it("renders table with multiple data sources in scope", () => {
    const node = makeTable({
      topic: "topics.*.name",
      count: "counts.*.total",
    });
    // Simulate two sibling <data> nodes having been resolved into scope
    const scope = {
      topics: [{ name: "computer-science" }, { name: "arts" }],
      counts: [{ total: "42" }, { total: "7" }],
    };
    const result = visitor.visitTable(node, scope);
    expect(result).toMatch(/\| topic \| count \|/);
    expect(result).toMatch(/\| computer-science \| 42 \|/);
    expect(result).toMatch(/\| arts \| 7 \|/);
  });
});

// ─── MarkdownVisitor.visitCard ─────────────────────────────────────────────────

describe("MarkdownVisitor.visitCard", () => {
  const visitor = new MarkdownVisitor();

  function makeCard(attrs: Record<string, string>): CardNode {
    return {
      type: "card",
      attrs,
      rawOpen: `<!-- <card> -->`,
      rawClose: `<!-- </card> -->`,
      range: { start: 0, end: 0 },
      applied: false,
      dataChildren: [],
      innerContent: "",
    };
  }

  it("renders items with default layout (header, context, link)", () => {
    const node = makeCard({
      header: "repos.*.name",
      context: "repos.*.desc",
      link: "repos.*.url",
      level: "3",
    });
    const scope = {
      repos: [
        {
          name: "chimera-cli",
          desc: "CLI tool",
          url: "https://github.com/chimera-lab/chimera-cli",
        },
      ],
    };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("### chimera-cli");
    expect(result).toContain("CLI tool");
    expect(result).toContain("[chimera-cli](https://github.com/chimera-lab/chimera-cli)");
  });

  it("renders heading linked when layout is header|link", () => {
    const node = makeCard({
      header: "repos.*.name",
      context: "repos.*.desc",
      link: "repos.*.url",
      layout: "header|link,context",
      level: "3",
    });
    const scope = {
      repos: [{ name: "my-repo", desc: "A description", url: "https://example.com" }],
    };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("### [my-repo](https://example.com)");
    expect(result).toContain("A description");
  });

  it("renders plain heading when link is absent in item", () => {
    const node = makeCard({
      header: "repos.*.name",
      context: "repos.*.desc",
      link: "repos.*.url",
      layout: "header|link,context",
      level: "3",
    });
    const scope = {
      repos: [{ name: "no-link-repo", desc: "No link here", url: "" }],
    };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("### no-link-repo");
    expect(result).not.toContain("](");
  });

  it("uses level attr to control heading depth", () => {
    const node = makeCard({
      header: "items.*.title",
      context: "items.*.body",
      layout: "header,context",
      level: "2",
    });
    const scope = { items: [{ title: "Big Header", body: "Content" }] };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("## Big Header");
  });

  it("returns _No items._ for empty data", () => {
    const node = makeCard({ header: "items.*.name", context: "items.*.body", level: "3" });
    const result = visitor.visitCard(node, { items: [] });
    expect(result).toBe("_No items._");
  });

  it("renders multiple items separated by double newline", () => {
    const node = makeCard({
      header: "items.*.name",
      context: "items.*.desc",
      layout: "header,context",
      level: "3",
    });
    const scope = {
      items: [
        { name: "Alpha", desc: "First" },
        { name: "Beta", desc: "Second" },
      ],
    };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("### Alpha");
    expect(result).toContain("### Beta");
    expect(result).toMatch(/First\n\n### Beta/);
  });

  it("returns error message when header attribute is missing", () => {
    const node = makeCard({ context: "items.*.desc" });
    const result = visitor.visitCard(node, { items: [{ desc: "x" }] });
    expect(result).toContain("missing required `header` attribute");
  });

  it("renders link row as standalone link when link is a solo field", () => {
    const node = makeCard({
      header: "items.*.name",
      link: "items.*.url",
      context: "items.*.desc",
      layout: "header,context,link",
      level: "3",
    });
    const scope = {
      items: [{ name: "Repo", desc: "Desc", url: "https://example.com" }],
    };
    const result = visitor.visitCard(node, scope);
    expect(result).toContain("### Repo");
    expect(result).toContain("Desc");
    expect(result).toContain("[Repo](https://example.com)");
  });
});
