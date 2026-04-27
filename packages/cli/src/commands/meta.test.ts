import { describe, expect, it } from "vitest";
import { inferRepoType } from "./meta.js";

describe("inferRepoType", () => {
  it("returns known suffix types", () => {
    expect(inferRepoType("chimera-lab-cli.app")).toBe("app");
    expect(inferRepoType("template.topic")).toBe("topic");
    expect(inferRepoType("repository.template")).toBe("template");
  });

  it("returns empty string for unknown suffixes", () => {
    expect(inferRepoType("chimera-lab.xyz")).toBe("");
    expect(inferRepoType("chimera-lab")).toBe("");
  });
});
