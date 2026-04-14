import { describe, expect, it } from "vitest";
import { parseTemplateDirectives } from "./template-directives.js";

describe("fragment mode parsing", () => {
  it("parses submodule.section/content/header formats", () => {
    const markdown = [
      "<!-- fragment<submodule.section@template.topic/README.md#overview> -->",
      "<!-- fragment<submodule.content@template.topic/README.md#overview> -->",
      "<!-- fragment<submodule.header@template.topic/README.md#overview> -->",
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

  it("parses file/local mode formats", () => {
    const markdown = [
      "<!-- fragment<file.content@./README.md#overview> -->",
      "<!-- fragment<local.header@./README.md#overview> -->",
      "<!-- fragment<./README.md#overview> -->",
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
