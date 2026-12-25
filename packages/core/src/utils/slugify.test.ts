import { describe, expect, it } from "vitest";
import { slugify } from "./slugify.js";

describe("slugify (GitHub heading anchors)", () => {
  it("leaves one hyphen per removed character", () => {
    expect(slugify("Commands & Subcommands")).toBe("commands--subcommands");
  });

  it("keeps underscores", () => {
    expect(slugify("Snake_case Title")).toBe("snake_case-title");
  });

  it("keeps emoji shortcode names as text", () => {
    expect(slugify(":page_facing_up: Files")).toBe("page_facing_up-files");
  });

  it("removes unicode emoji without collapsing the surrounding spaces", () => {
    expect(slugify(":loudspeaker: 📖 Introduction")).toBe("loudspeaker--introduction");
  });

  it("ignores HTML comments and tags", () => {
    expect(slugify('v0.1.0 – <!-- <var key="org.name"> -->chimera-lab<!-- </var> -->')).toBe(
      "v010--chimera-lab"
    );
  });
});
