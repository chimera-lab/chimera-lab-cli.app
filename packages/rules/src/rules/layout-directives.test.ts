import { describe, expect, it } from "vitest";
import { LayoutDirectivesRule } from "./layout-directives.js";
import type { DocumentContext } from "../base.js";

// ─── Helpers ──────────────────────────────────────────────────────────────────

function makeContext(content: string): DocumentContext {
  return {
    document: {
      headers: [],
      codeBlocks: [],
      links: [],
      listItems: [],
      tables: [],
      content,
    },
    filePath: "/tmp/test.md",
    repoRoot: "/tmp",
    config: {},
  };
}

// ─── Tests ─────────────────────────────────────────────────────────────────────

describe("LayoutDirectivesRule", () => {
  const rule = new LayoutDirectivesRule();

  it("returns no issues for a clean applied list directive", () => {
    const content = [
      '<!-- <list text="items.*.name" applied> -->',
      "",
      "- alpha",
      "- beta",
      "",
      "<!-- </list> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues).toHaveLength(0);
  });

  it("warns on a pending (unapplied) list directive", () => {
    const content = [
      '<!-- <list text="items.*.name"> -->',
      "<!-- </list> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues.some((i) => i.severity === "warning" && i.message.includes("Pending <list>"))).toBe(true);
  });

  it("errors on a list missing the required text attribute", () => {
    const content = [
      "<!-- <list applied> -->",
      "<!-- </list> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues.some((i) => i.severity === "error" && i.message.includes('"text"'))).toBe(true);
  });

  it("warns on a pending table directive", () => {
    const content = [
      '<!-- <table name="repos.*.name"> -->',
      "<!-- </table> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues.some((i) => i.severity === "warning" && i.message.includes("Pending <table>"))).toBe(true);
  });

  it("returns no issues for an applied table directive", () => {
    const content = [
      '<!-- <table name="repos.*.name" applied> -->',
      "",
      "| name |",
      "| --- |",
      "| chimera |",
      "",
      "<!-- </table> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues).toHaveLength(0);
  });

  it("errors on a table with no column attributes", () => {
    const content = [
      "<!-- <table applied> -->",
      "<!-- </table> -->",
    ].join("\n");
    const issues = rule.check(makeContext(content));
    expect(issues.some((i) => i.severity === "error" && i.message.includes("no column"))).toBe(true);
  });

  it("returns a parse error for an unclosed list tag", () => {
    const content = '<!-- <list text="items.*.name"> -->';
    const issues = rule.check(makeContext(content));
    expect(issues.some((i) => i.severity === "error" && i.message.includes("parse error"))).toBe(true);
  });

  it("returns no issues for content with no layout directives", () => {
    const content = "# Hello\n\nSome text with `<!-- <var name=\"x\"> -->` vars.\n";
    const issues = rule.check(makeContext(content));
    expect(issues).toHaveLength(0);
  });
});
