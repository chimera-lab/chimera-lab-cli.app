import { describe, expect, it } from "vitest";
import { RepoTypeContractRule } from "./repo-type-contract.js";
import type { DocumentContext } from "../base.js";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeContext(content: string, repoRoot: string): DocumentContext {
  return {
    document: {
      headers: [],
      codeBlocks: [],
      links: [],
      listItems: [],
      tables: [],
      content,
    },
    filePath: `${repoRoot}/README.md`,
    repoRoot,
    config: {},
  };
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("RepoTypeContractRule", () => {
  const rule = new RepoTypeContractRule();

  it("no violations when .topic README has the required directive", () => {
    const content = [
      "# My Topic",
      "",
      '<!-- <card header="submodules.items.*.name" link="submodules.items.*.url"> -->',
      '<!-- <data name="submodules"> -->',
      '<!-- <cmr cmd="submodule.list[output=json]" applied> --><!-- </cmr> -->',
      '<!-- </data> -->',
      '<!-- </card> -->',
    ].join("\n");
    const ctx = makeContext(content, "/repos/my-repo.topic");
    expect(rule.check(ctx)).toHaveLength(0);
  });

  it("reports an error when .topic README is missing the required directive", () => {
    const content = "# My Topic\n\nSome content without any directive.\n";
    const ctx = makeContext(content, "/repos/my-repo.topic");
    const issues = rule.check(ctx);
    expect(issues).toHaveLength(1);
    expect(issues[0]?.severity).toBe("error");
    expect(issues[0]?.message).toContain("submodule.list");
    expect(issues[0]?.message).toContain(".topic");
  });

  it("no violations when .project README has the required directive", () => {
    const content = [
      "# My Project",
      "",
      '<!-- <cmr cmd="project.tree" applied> -->',
      "```",
      ".",
      "```",
      "<!-- </cmr> -->",
    ].join("\n");
    const ctx = makeContext(content, "/repos/my-repo.project");
    expect(rule.check(ctx)).toHaveLength(0);
  });

  it("no violations when the repo type cannot be inferred", () => {
    const content = "# Unknown\n\nNo directives at all.\n";
    const ctx = makeContext(content, "/repos/my-unknown-repo");
    expect(rule.check(ctx)).toHaveLength(0);
  });

  it("no violations when .app repo has no required directives", () => {
    const content = "# My App\n\nJust a README with no special directives.\n";
    const ctx = makeContext(content, "/repos/my-repo.app");
    expect(rule.check(ctx)).toHaveLength(0);
  });
});
