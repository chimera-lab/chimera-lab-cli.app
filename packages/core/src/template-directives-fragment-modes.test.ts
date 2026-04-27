import { describe, expect, it } from "vitest";
import { parseTemplateDirectives } from "./template-directives.js";

describe("fragment mode parsing", () => {
  it("parses submodule with explicit mode attribute", () => {
    const markdown = [
      '<!-- <fragment src="submodule@template.topic/README.md#overview" mode="section"> --><!-- </fragment> -->',
      '<!-- <fragment src="submodule@template.topic/README.md#overview" mode="content"> --><!-- </fragment> -->',
      '<!-- <fragment src="submodule@template.topic/README.md#overview" mode="header"> --><!-- </fragment> -->',
    ].join("\n");

    const directives = parseTemplateDirectives(markdown).filter(
      (d) => d.type === "fragment"
    );

    expect(directives).toHaveLength(3);
    expect(directives[0]?.parsed.provider).toBe("submodule");
    expect(directives[0]?.parsed.mode).toBe("section");
    expect(directives[1]?.parsed.mode).toBe("content");
    expect(directives[2]?.parsed.mode).toBe("header");
  });

  it("parses local path with explicit mode attribute", () => {
    const markdown = [
      '<!-- <fragment src="./README.md#overview" mode="content"> --><!-- </fragment> -->',
      '<!-- <fragment src="./README.md#overview" mode="header"> --><!-- </fragment> -->',
      '<!-- <fragment src="./README.md#overview"> --><!-- </fragment> -->',
    ].join("\n");

    const directives = parseTemplateDirectives(markdown).filter(
      (d) => d.type === "fragment"
    );

    expect(directives).toHaveLength(3);
    expect(directives[0]?.parsed.provider).toBe("local");
    expect(directives[0]?.parsed.mode).toBe("content");
    expect(directives[1]?.parsed.mode).toBe("header");
    expect(directives[2]?.parsed.mode).toBe("section");
  });
});
