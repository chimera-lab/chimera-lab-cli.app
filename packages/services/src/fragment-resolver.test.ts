import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { describe, expect, it } from "vitest";
import { FragmentResolver } from "./fragment-resolver.js";

describe("FragmentResolver section modes", () => {
  it("renders section, content, and header views", async () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-fragment-"));

    try {
      writeFileSync(
        join(root, "README.md"),
        [
          "# Top",
          "",
          "## Overview",
          "Line A",
          "Line B",
          "",
          "## Next",
          "Line C",
          "",
        ].join("\n")
      );

      const resolver = new FragmentResolver(root);

      const sectionDirective = {
        type: "fragment" as const,
        source: "file.section@./README.md#overview",
        parsed: {
          provider: "local" as const,
          path: "./README.md",
          fragment: "overview",
          mode: "section" as const,
        },
        applied: false,
        line: 1,
        rawOpen: "<!-- fragment<file.section@./README.md#overview> -->",
        rawClose: "<!-- </fragment> -->",
        innerContent: "",
      };
      const contentDirective = {
        type: "fragment" as const,
        source: "file.content@./README.md#overview",
        parsed: {
          provider: "local" as const,
          path: "./README.md",
          fragment: "overview",
          mode: "content" as const,
        },
        applied: false,
        line: 1,
        rawOpen: "<!-- fragment<file.content@./README.md#overview> -->",
        rawClose: "<!-- </fragment> -->",
        innerContent: "",
      };
      const headerDirective = {
        type: "fragment" as const,
        source: "file.header@./README.md#overview",
        parsed: {
          provider: "local" as const,
          path: "./README.md",
          fragment: "overview",
          mode: "header" as const,
        },
        applied: false,
        line: 1,
        rawOpen: "<!-- fragment<file.header@./README.md#overview> -->",
        rawClose: "<!-- </fragment> -->",
        innerContent: "",
      };

      const section = await resolver.resolve(sectionDirective);
      const content = await resolver.resolve(contentDirective);
      const header = await resolver.resolve(headerDirective);

      expect(section.success).toBe(true);
      expect(section.content).toBe("## Overview\nLine A\nLine B");

      expect(content.success).toBe(true);
      expect(content.content).toBe("Line A\nLine B");

      expect(header.success).toBe(true);
      expect(header.content).toBe("## Overview");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });
});
