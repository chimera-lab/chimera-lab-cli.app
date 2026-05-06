import { describe, expect, it } from "vitest";
import {
  getIgnoreState,
  isIgnored,
} from "./directives.js";

// ---------------------------------------------------------------------------
// getIgnoreState — directive parsing (via public API)
// ---------------------------------------------------------------------------

describe("getIgnoreState — directive parsing", () => {
  it("returns empty state when no directives present", () => {
    const state = getIgnoreState("# Hello\nSome text.\n");
    expect(state.ignoredLines.size).toBe(0);
    expect(state.ranges).toHaveLength(0);
  });

  describe("ignoreRule", () => {
    it("ignores the next line for the named rule", () => {
      const state = getIgnoreState("<!-- control<ignoreRule:header-emoji> -->\n# Hello\n");
      expect(isIgnored(state, "header-emoji", 2)).toBe(true);
    });

    it("supports wildcard * for ignoreRule", () => {
      const state = getIgnoreState("<!-- control<ignoreRule:*> -->\n# Hello\n");
      expect(isIgnored(state, "any-rule", 2)).toBe(true);
    });
  });

  describe("ignoreRuleFile", () => {
    it("ignores named rule throughout entire file", () => {
      const state = getIgnoreState("<!-- control<ignoreRuleFile:header-emoji> -->\n# Hello\n");
      expect(isIgnored(state, "header-emoji", 1)).toBe(true);
      expect(isIgnored(state, "header-emoji", 999)).toBe(true);
    });

    it("supports wildcard * for ignoreRuleFile", () => {
      const state = getIgnoreState("<!-- control<ignoreRuleFile:*> -->\n");
      expect(isIgnored(state, "any-rule", 50)).toBe(true);
    });
  });

  describe("ignoreRuleStart / ignoreRuleEnd", () => {
    it("ignores rule between start and end directives", () => {
      const content = [
        "<!-- control<ignoreRuleStart:toc> -->",
        "## Table of Contents",
        "<!-- control<ignoreRuleEnd:toc> -->",
      ].join("\n");
      const state = getIgnoreState(content);
      expect(isIgnored(state, "toc", 2)).toBe(true);
      expect(isIgnored(state, "toc", 1)).toBe(true);
      expect(isIgnored(state, "toc", 3)).toBe(true);
    });

    it("lines outside the range are not ignored", () => {
      const content = [
        "# Intro",
        "<!-- control<ignoreRuleStart:toc> -->",
        "## Section",
        "<!-- control<ignoreRuleEnd:toc> -->",
        "## Epilogue",
      ].join("\n");
      const state = getIgnoreState(content);
      expect(isIgnored(state, "toc", 1)).toBe(false);
      expect(isIgnored(state, "toc", 5)).toBe(false);
    });
  });

  describe("unknown action", () => {
    it("silently skips unknown actions", () => {
      const state = getIgnoreState("<!-- control<unknownAction:header-emoji> -->\n");
      expect(state.ignoredLines.size).toBe(0);
      expect(state.ranges).toHaveLength(0);
    });
  });

  it("records correct directive line for multi-line content", () => {
    const content = [
      "# Title",
      "Some text",
      "<!-- control<ignoreRule:toc> -->",
      "## Section",
    ].join("\n");
    const state = getIgnoreState(content);
    // Directive on line 3 targets line 4
    expect(isIgnored(state, "toc", 4)).toBe(true);
    expect(isIgnored(state, "toc", 3)).toBe(false);
  });

  it("parses multiple directives", () => {
    const content = [
      "<!-- control<ignoreRule:header-emoji> -->",
      "# Hello",
      "<!-- control<ignoreRuleFile:toc> -->",
    ].join("\n");
    const state = getIgnoreState(content);
    expect(isIgnored(state, "header-emoji", 2)).toBe(true);
    expect(isIgnored(state, "toc", 10)).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// getIgnoreState — file-scope directive behaviour
// ---------------------------------------------------------------------------

describe("getIgnoreState — file directive", () => {
  it("ignores named rule on every line", () => {
    const content = "<!-- control<ignoreRuleFile:header-emoji> -->\n# Hello\n## World\n";
    const state = getIgnoreState(content);
    expect(isIgnored(state, "header-emoji", 1)).toBe(true);
    expect(isIgnored(state, "header-emoji", 2)).toBe(true);
    expect(isIgnored(state, "header-emoji", 100)).toBe(true);
  });

  it("separate file directives for different rules each apply file-wide", () => {
    const content = [
      "<!-- control<ignoreRuleFile:header-emoji> -->",
      "<!-- control<ignoreRuleFile:toc> -->",
    ].join("\n");
    const state = getIgnoreState(content);
    expect(isIgnored(state, "header-emoji", 50)).toBe(true);
    expect(isIgnored(state, "toc", 50)).toBe(true);
  });
});
