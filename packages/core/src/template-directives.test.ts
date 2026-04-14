import { describe, expect, it } from "vitest";
import {
  buildTagDirective,
  isTagDirective,
  type LLMDirective,
} from "./template-directives.js";

describe("template directives tags", () => {
  it("builds a pending submodule tag directive", () => {
    expect(buildTagDirective("arts.topic")).toBe("<!-- llm<tags:arts.topic> -->");
  });

  it("detects tag directives by prompt prefix", () => {
    const tagDirective: LLMDirective = {
      type: "llm",
      prompt: "tags:arts.topic",
      applied: false,
      line: 1,
      raw: "<!-- llm<tags:arts.topic> -->",
    };

    const regularDirective: LLMDirective = {
      type: "llm",
      prompt: "Write introduction paragraph",
      applied: false,
      line: 2,
      raw: "<!-- llm<Write introduction paragraph> -->",
    };

    expect(isTagDirective(tagDirective)).toBe(true);
    expect(isTagDirective(regularDirective)).toBe(false);
  });
});
