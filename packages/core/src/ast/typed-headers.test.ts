import { describe, expect, it } from "vitest";
import {
  getExpectedEmoji,
  getTypedHeader,
  isTypedHeader,
  matchVariableHeader,
} from "./typed-headers.js";

describe("typed headers registry parity", () => {
  it("resolves fixed headers case-insensitively", () => {
    expect(isTypedHeader("Technologies")).toBe(true);
    expect(isTypedHeader(":triangular_ruler: technologies")).toBe(true);
    expect(getTypedHeader("technologies")?.name).toBe("Technologies");
  });

  it("supports aliases for table of contents", () => {
    expect(isTypedHeader("Table of Contents")).toBe(true);
    expect(getTypedHeader("TOC")?.name).toBe("Table Of Contents");
    expect(getExpectedEmoji("Table of Contents")).toBe(":book:");
  });

  it("supports plural alias for submodule", () => {
    expect(isTypedHeader("Submodules")).toBe(true);
    expect(getTypedHeader("Submodules")?.name).toBe("Submodule");
    expect(getExpectedEmoji("Submodules")).toBe(":card_file_box:");
  });

  it("matches variable headers with prefixes", () => {
    expect(matchVariableHeader("Step: Configure environment")?.name).toBe("Step");
    expect(matchVariableHeader(":book: Chapter: Intro")?.name).toBe("Chapter");
    expect(matchVariableHeader("Guide: Setup")).toBeUndefined();
  });
});
