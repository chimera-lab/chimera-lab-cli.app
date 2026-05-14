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
      "<!-- </data> -->",
      "<!-- </card> -->",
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

  describe(".org repo-type-contract", () => {
    // All six required directives for .org using standard cmr syntax
    const ORG_REQUIRED = [
      "org.topic",
      "project.list",
      "org.tools",
      "org.stats",
      "org.types",
      "org.inheritance",
    ];
    function fullOrgContent(syntax: (d: string) => string): string {
      return ORG_REQUIRED.map(syntax).join("\n");
    }

    it("no violations when .org README uses standard <!-- <cmr cmd> --> syntax", () => {
      const content = fullOrgContent((d) => `<!-- <cmr cmd="${d}"> -->`);
      const ctx = makeContext(content, "/repos/my-repo.org");
      expect(rule.check(ctx)).toHaveLength(0);
    });

    it("no violations when .org README uses flat-cmr <!-- <cmr:directive> --> syntax", () => {
      const content = fullOrgContent((d) => `<!-- <cmr:${d}> -->`);
      const ctx = makeContext(content, "/repos/my-repo.org");
      expect(rule.check(ctx)).toHaveLength(0);
    });

    it("no violations when .org README uses standard <!-- <cmr cmd> --> syntax for all directives", () => {
      const content = fullOrgContent((d) => `<!-- <cmr cmd="${d}" applied> --><!-- </cmr> -->`);
      const ctx = makeContext(content, "/repos/my-repo.org");
      expect(rule.check(ctx)).toHaveLength(0);
    });

    it("no violations when .org README mixes syntaxes", () => {
      const content = [
        "<!-- <cmr:org.stats> -->",
        "<!-- <cmr:org.types> -->",
        "<!-- <cmr:org.inheritance> -->",
        "<!-- <cmr:org.tools> -->",
        '<!-- <cmr cmd="org.topic" applied> --><!-- </cmr> -->',
        '<!-- <cmr cmd="project.list" applied> --><!-- </cmr> -->',
      ].join("\n");
      const ctx = makeContext(content, "/repos/my-repo.org");
      expect(rule.check(ctx)).toHaveLength(0);
    });

    it("reports errors for each missing .org directive", () => {
      const content = "# My Org\n\nNo directives.\n";
      const ctx = makeContext(content, "/repos/my-repo.org");
      const issues = rule.check(ctx);
      expect(issues).toHaveLength(ORG_REQUIRED.length);
      for (const directive of ORG_REQUIRED) {
        expect(issues.some((i) => i.message.includes(directive))).toBe(true);
      }
    });
  });
});
