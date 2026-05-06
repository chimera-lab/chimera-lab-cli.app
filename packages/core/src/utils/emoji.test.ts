import { describe, expect, it } from "vitest";
import { extractEmoji, normalizeToShortcodes, stripEmoji } from "./emoji.js";

describe("emoji utils — markdown-escaped shortcodes", () => {
  // Regression: docs rendered with markdown escaping use `\_` inside shortcodes
  // (e.g. `:building\_construction:`). The extractor must treat the escaped
  // form as equivalent to the raw form so that typed-header validation does
  // not produce false positives.

  it("normalizeToShortcodes unescapes \\_ inside shortcodes", () => {
    expect(normalizeToShortcodes(":building\\_construction:")).toBe(
      ":building_construction:"
    );
    expect(normalizeToShortcodes(":hammer\\_and\\_wrench:")).toBe(
      ":hammer_and_wrench:"
    );
  });

  it("extractEmoji recognises escaped leading shortcodes", () => {
    expect(extractEmoji(":building\\_construction: Structure")).toEqual({
      text: "Structure",
      emoji: ":building_construction:",
    });
    expect(extractEmoji(":triangular\\_ruler: Technologies")).toEqual({
      text: "Technologies",
      emoji: ":triangular_ruler:",
    });
    expect(extractEmoji(":world\\_map: Guides")).toEqual({
      text: "Guides",
      emoji: ":world_map:",
    });
  });

  it("stripEmoji removes escaped shortcodes from text", () => {
    expect(stripEmoji(":control\\_knobs: Customization")).toBe("Customization");
    expect(stripEmoji(":hammer\\_and\\_wrench: Common Problems")).toBe(
      "Common Problems"
    );
  });

  it("raw shortcodes still work after unescape pass", () => {
    expect(extractEmoji(":book: Title")).toEqual({
      text: "Title",
      emoji: ":book:",
    });
    expect(stripEmoji(":telescope: Overview")).toBe("Overview");
  });
});
