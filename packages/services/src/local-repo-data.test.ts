import type { RepoMetadata } from "@chimera-lab/core";
import { describe, expect, it } from "vitest";
import { getLocalIssuesCount } from "./local-repo-data.js";

function metaWithRepoIssues(repo: unknown[]): RepoMetadata {
  return { repo: { issues: { org: [], repo } } } as unknown as RepoMetadata;
}

describe("getLocalIssuesCount", () => {
  it("counts only open issues that already exist on GitHub", () => {
    const meta = metaWithRepoIssues([
      { is_created: true, state: "open" },
      { is_created: true, state: "closed" },
      { is_created: false, state: "open" },
    ]);

    expect(getLocalIssuesCount(meta)).toBe(1);
  });

  it("returns null when no issue is known to exist on GitHub", () => {
    const meta = metaWithRepoIssues([{ is_created: false, state: "open" }]);

    expect(getLocalIssuesCount(meta)).toBeNull();
  });
});
