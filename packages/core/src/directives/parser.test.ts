import { describe, expect, it } from "vitest";
import { parseLayoutDirectives, DirectiveParseError } from "./parser.js";

// ─── Parser tests ─────────────────────────────────────────────────────────────

describe("parseLayoutDirectives", () => {
  it("returns empty array for content with no layout directives", () => {
    const src = "# Hello\n\nSome text.\n\n<!-- <cmr cmd=\"org.stats\"> --><!-- </cmr> -->";
    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(0);
  });

  it("parses a pending <list> with a <data><cmr> child", () => {
    const src = [
      "<!-- <list order=\"unordered\" text=\"topics.*.name\"> -->",
      "  <!-- <data name=\"topics\"> -->",
      "    <!-- <cmr cmd=\"org.topic[depth=0,output=json]\"> -->",
      "    <!-- </cmr> -->",
      "  <!-- </data> -->",
      "<!-- </list> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);

    const list = nodes[0]!;
    expect(list.type).toBe("list");
    expect(list.attrs["order"]).toBe("unordered");
    expect(list.attrs["text"]).toBe("topics.*.name");
    expect(list.applied).toBe(false);

    expect(list.dataChildren).toHaveLength(1);
    const data = list.dataChildren[0]!;
    expect(data.type).toBe("data");
    expect(data.name).toBe("topics");

    const cmr = data.child;
    expect(cmr.type).toBe("cmr");
    expect(cmr.command).toBe("org.topic[depth=0,output=json]");
    expect(cmr.parsed.group).toBe("org");
    expect(cmr.parsed.subcommand).toBe("topic");
    expect(cmr.parsed.params["depth"]).toBe("0");
    expect(cmr.parsed.params["output"]).toBe("json");
  });

  it("parses a pending <table> with multiple <data> children", () => {
    const src = [
      "<!-- <table name=\"topics.*.name\" link=\"topics.*.url\"> -->",
      "  <!-- <data name=\"topics\"> -->",
      "    <!-- <cmr cmd=\"org.list[output=json]\"> -->",
      "    <!-- </cmr> -->",
      "  <!-- </data> -->",
      "<!-- </table> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);

    const table = nodes[0]!;
    expect(table.type).toBe("table");
    expect(table.attrs["name"]).toBe("topics.*.name");
    expect(table.attrs["link"]).toBe("topics.*.url");
    expect(table.dataChildren).toHaveLength(1);
  });

  it("records range offsets correctly", () => {
    const prefix = "# Title\n\n";
    const directive = "<!-- <list text=\"a.*.b\"> --><!-- <data name=\"a\"> --><!-- <cmr cmd=\"org.list[output=json]\"> --><!-- </cmr> --><!-- </data> --><!-- </list> -->";
    const src = prefix + directive;

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);

    const node = nodes[0]!;
    expect(node.range.start).toBe(prefix.length);
    expect(node.range.end).toBe(src.length);
  });

  it("marks applied directives correctly", () => {
    const src = "<!-- <list text=\"a.*.b\" applied> -->\n\nsome content\n\n<!-- </list> -->";
    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]!.applied).toBe(true);
  });

  it("preserves existing inner content for applied directives", () => {
    const src = "<!-- <list text=\"a.*.b\" applied> -->\n\n- alpha\n- beta\n\n<!-- </list> -->";
    const nodes = parseLayoutDirectives(src);
    expect(nodes[0]!.innerContent).toContain("alpha");
  });

  it("throws DirectiveParseError on unclosed <list>", () => {
    const src = "<!-- <list text=\"a.*.b\"> -->";
    expect(() => parseLayoutDirectives(src)).toThrow(DirectiveParseError);
  });

  it("throws DirectiveParseError when <data> is missing name attribute", () => {
    const src = [
      "<!-- <list text=\"a.*.b\"> -->",
      "  <!-- <data> -->",
      "    <!-- <cmr cmd=\"org.list[output=json]\"> --><!-- </cmr> -->",
      "  <!-- </data> -->",
      "<!-- </list> -->",
    ].join("\n");
    expect(() => parseLayoutDirectives(src)).toThrow(DirectiveParseError);
  });

  it("ignores legacy flat directives at top level", () => {
    const src = [
      "<!-- <var key=\"org.name\"> -->chimera-lab<!-- </var> -->",
      "<!-- <list text=\"a.*.b\"> -->",
      "  <!-- <data name=\"a\"> -->",
      "    <!-- <cmr cmd=\"org.list[output=json]\"> --><!-- </cmr> -->",
      "  <!-- </data> -->",
      "<!-- </list> -->",
    ].join("\n");
    const nodes = parseLayoutDirectives(src);
    // Only the <list> is returned; <var> is ignored
    expect(nodes).toHaveLength(1);
    expect(nodes[0]!.type).toBe("list");
  });
});

// ─── <card> directive tests ───────────────────────────────────────────────────

describe("parseLayoutDirectives — <card>", () => {
  it("parses a pending <card> with a <data><cmr> child", () => {
    const src = [
      '<!-- <card header="repos.*.name" context="repos.*.desc" link="repos.*.url"> -->',
      '  <!-- <data name="repos"> -->',
      '    <!-- <cmr cmd="submodule.list[output=json]"> -->',
      '    <!-- </cmr> -->',
      '  <!-- </data> -->',
      "<!-- </card> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);

    const card = nodes[0]!;
    expect(card.type).toBe("card");
    expect(card.attrs["header"]).toBe("repos.*.name");
    expect(card.attrs["context"]).toBe("repos.*.desc");
    expect(card.attrs["link"]).toBe("repos.*.url");
    expect(card.applied).toBe(false);

    expect(card.dataChildren).toHaveLength(1);
    const data = card.dataChildren[0]!;
    expect(data.type).toBe("data");
    expect(data.name).toBe("repos");

    const cmr = data.child;
    expect(cmr.type).toBe("cmr");
    expect(cmr.command).toBe("submodule.list[output=json]");
    expect(cmr.parsed.group).toBe("submodule");
    expect(cmr.parsed.subcommand).toBe("list");
    expect(cmr.parsed.params["output"]).toBe("json");
  });

  it("parses a <card> with layout and level attributes", () => {
    const src = [
      '<!-- <card header="items.*.title" context="items.*.body" layout="header|link,context" level="2"> -->',
      '  <!-- <data name="items"> -->',
      '    <!-- <cmr cmd="org.list[output=json]"> -->',
      '    <!-- </cmr> -->',
      '  <!-- </data> -->',
      "<!-- </card> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);

    const card = nodes[0]!;
    expect(card.type).toBe("card");
    expect(card.attrs["layout"]).toBe("header|link,context");
    expect(card.attrs["level"]).toBe("2");
  });

  it("marks applied <card> correctly", () => {
    const src = [
      '<!-- <card applied header="items.*.title" context="items.*.body"> -->',
      '  <!-- <data name="items"> -->',
      '    <!-- <cmr cmd="org.list[output=json]" applied> -->',
      '    <!-- </cmr> -->',
      '  <!-- </data> -->',
      "\n### My Item\n\nSome context.\n\n",
      "<!-- </card> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(1);
    expect(nodes[0]!.applied).toBe(true);
  });

  it("throws DirectiveParseError on unclosed <card>", () => {
    const src = [
      '<!-- <card header="items.*.title" context="items.*.body"> -->',
      '  <!-- <data name="items"> -->',
      '    <!-- <cmr cmd="org.list[output=json]"> --><!-- </cmr> -->',
      '  <!-- </data> -->',
    ].join("\n");

    expect(() => parseLayoutDirectives(src)).toThrow(DirectiveParseError);
  });

  it("parses <card> and <list> together in the same document", () => {
    const src = [
      '<!-- <list text="topics.*.name"> -->',
      '  <!-- <data name="topics"> -->',
      '    <!-- <cmr cmd="org.topic[output=json]"> --><!-- </cmr> -->',
      '  <!-- </data> -->',
      "<!-- </list> -->",
      "",
      '<!-- <card header="repos.*.name" context="repos.*.desc"> -->',
      '  <!-- <data name="repos"> -->',
      '    <!-- <cmr cmd="submodule.list[output=json]"> --><!-- </cmr> -->',
      '  <!-- </data> -->',
      "<!-- </card> -->",
    ].join("\n");

    const nodes = parseLayoutDirectives(src);
    expect(nodes).toHaveLength(2);
    expect(nodes[0]!.type).toBe("list");
    expect(nodes[1]!.type).toBe("card");
  });
});
