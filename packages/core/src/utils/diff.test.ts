import { describe, expect, it } from "vitest";
import { unifiedDiff } from "./diff.js";

const text = (s: string): Buffer => Buffer.from(s, "utf-8");

describe("unifiedDiff", () => {
  it("returns an empty string for identical contents", () => {
    expect(unifiedDiff("a.md", text("x\n"), text("x\n"))).toBe("");
  });

  it("renders a changed line with context in git style", () => {
    const diff = unifiedDiff("a.md", text("a\nb\nc\nd\ne\n"), text("a\nb\nX\nd\ne\n"));
    expect(diff).toBe(
      ["--- a/a.md", "+++ b/a.md", "@@ -1,5 +1,5 @@", " a", " b", "-c", "+X", " d", " e", ""].join(
        "\n"
      )
    );
  });

  it("splits distant changes into separate hunks", () => {
    const lines = Array.from({ length: 12 }, (_, i) => `line ${i + 1}`);
    const changed = [...lines];
    changed[0] = "first";
    changed[11] = "last";
    const hunks = unifiedDiff("a.md", text(lines.join("\n")), text(changed.join("\n"))).split("\n");
    expect(hunks.filter((l) => l.startsWith("@@"))).toHaveLength(2);
  });

  it("shows a new file as all additions from /dev/null", () => {
    expect(unifiedDiff("new.md", null, text("x\ny\n"))).toBe(
      ["--- /dev/null", "+++ b/new.md", "@@ -0,0 +1,2 @@", "+x", "+y", ""].join("\n")
    );
  });

  it("shows a removed file as all deletions to /dev/null", () => {
    expect(unifiedDiff("old.md", text("x\n"), null)).toBe(
      ["--- a/old.md", "+++ /dev/null", "@@ -1 +0,0 @@", "-x", ""].join("\n")
    );
  });

  it("reports binary contents without rendering lines", () => {
    expect(unifiedDiff("logo.png", text("\0a"), text("\0b"))).toBe(
      "Binary files a/logo.png and b/logo.png differ\n"
    );
  });
});
