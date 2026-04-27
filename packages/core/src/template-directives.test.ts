import { describe, expect, it } from "vitest";
import {
  buildTagDirective,
  isTagDirective,
  type CmrDirective,
} from "./template-directives.js";

describe("template directives tags", () => {
  it("builds a pending submodule tag directive", () => {
    expect(buildTagDirective("arts.topic")).toBe(
      '<!-- <cmr cmd="repo.tags[name=arts.topic]"> --><!-- </cmr> -->'
    );
  });

  it("detects tag directives by cmr command", () => {
    const tagDirective: CmrDirective = {
      type: "cmr",
      command: "repo.tags[name=arts.topic]",
      parsed: { group: "repo", subcommand: "tags", params: { name: "arts.topic" } },
      applied: false,
      line: 1,
      rawOpen: '<!-- <cmr cmd="repo.tags[name=arts.topic]"> -->',
      rawClose: "<!-- </cmr> -->",
      innerContent: "",
    };

    const regularDirective: CmrDirective = {
      type: "cmr",
      command: "org.list",
      parsed: { group: "org", subcommand: "list", params: {} },
      applied: false,
      line: 2,
      rawOpen: '<!-- <cmr cmd="org.list"> -->',
      rawClose: "<!-- </cmr> -->",
      innerContent: "",
    };

    expect(isTagDirective(tagDirective)).toBe(true);
    expect(isTagDirective(regularDirective)).toBe(false);
  });
});
