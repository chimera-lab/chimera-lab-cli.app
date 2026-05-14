import { describe, expect, it, vi } from "vitest";

vi.mock("@chimera-lab/services", () => {
  return {
    GitClient: class {
      constructor(_repoPath: string) { }

      async getSubmoduleIgnorePatterns(): Promise<string[]> {
        return ["packages/template/**", "docs/vendor/**"];
      }

      async listSubmodules(): Promise<Array<{ path: string }>> {
        return [
          { path: "packages/template" },
          { path: "docs/vendor" },
        ];
      }
    },
  };
});

import {
  DEFAULT_IGNORE,
  getIgnorePatterns,
  getSubmodulePaths,
} from "./submodules.js";

describe("submodules utils", () => {
  it("merges default and submodule ignore patterns", async () => {
    const patterns = await getIgnorePatterns("/repo");

    expect(patterns).toEqual([
      ...DEFAULT_IGNORE,
      "packages/template/**",
      "docs/vendor/**",
    ]);
  });

  it("returns submodule paths", async () => {
    const paths = await getSubmodulePaths("/repo");

    expect(paths).toEqual(["packages/template", "docs/vendor"]);
  });
});
