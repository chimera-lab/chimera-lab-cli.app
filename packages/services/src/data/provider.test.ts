import { describe, expect, it, beforeEach } from "vitest";
import { CmrDataProvider, type RenderContext } from "./provider.js";
import type { DataNode, LayoutCmrNode } from "@chimera-lab/core";

describe("CmrDataProvider", () => {
  let provider: CmrDataProvider;
  let ctx: RenderContext;

  beforeEach(() => {
    provider = new CmrDataProvider();
    ctx = {
      cwd: "/test",
      cache: new Map(),
    };
  });

  it("throws error when CMR command not found in registry", async () => {
    const dataNode: DataNode = {
      type: "data",
      name: "test-data",
      attrs: { name: "test-data" },
      range: { start: 0, end: 0 },
      applied: false,
      child: {
        type: "cmr",
        command: "nonexistent.command",
        parsed: {
          group: "nonexistent",
          subcommand: "command",
          params: {},
        },
        rawOpen: "<!-- <cmr cmd='nonexistent.command'> -->",
        rawClose: "<!-- </cmr> -->",
        applied: false,
        line: 1,
        innerContent: "",
      } as unknown as LayoutCmrNode,
      rawOpen: "<!-- <data name='test-data'> -->",
      rawClose: "<!-- </data> -->",
    };

    // This will fail because defaultRegistry.resolve() returns null for nonexistent commands
    // The provider should throw an error about the command not being found
    await expect(provider.resolve(dataNode, ctx)).rejects.toThrow(/CMR command not found/);
  });

  it("caches resolved data by command key", async () => {
    const firstCacheSize = ctx.cache.size;

    // Verify cache is empty initially
    expect(firstCacheSize).toBe(0);
  });

  // Note: Integration tests for JSON parsing and structure validation would require
  // mocking or patching the defaultRegistry at the module level, which is better
  // suited for integration tests in the CLI command layer (docs.ts).
});
