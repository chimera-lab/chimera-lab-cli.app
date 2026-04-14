import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { describe, expect, it } from "vitest";
import { SubmoduleTagGenerator } from "./tag-generator.js";

describe("SubmoduleTagGenerator", () => {
  it("generates tags from submodule name and metadata", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-tags-"));

    try {
      const submodulePath = "arts.topic";
      const submoduleDir = join(root, submodulePath);
      mkdirSync(join(submoduleDir, ".chimera-lab"), { recursive: true });
      writeFileSync(
        join(submoduleDir, ".chimera-lab", "meta.json"),
        JSON.stringify({ tags: ["culture", "topic"] })
      );

      const generator = new SubmoduleTagGenerator(root);
      const result = generator.generate(submodulePath);

      expect(result.submodule).toBe("arts.topic");
      expect(result.tags).toEqual(["topic", "arts", "culture"]);
      expect(result.content).toBe("- topic\n- arts\n- culture");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("ignores invalid meta.json and still returns derived tags", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-tags-"));

    try {
      const submodulePath = "custom-repo";
      const submoduleDir = join(root, submodulePath);
      mkdirSync(join(submoduleDir, ".chimera-lab"), { recursive: true });
      writeFileSync(join(submoduleDir, ".chimera-lab", "meta.json"), "{ invalid-json");

      const generator = new SubmoduleTagGenerator(root);
      const result = generator.generate(`${submodulePath}/`);

      expect(result.tags).toEqual(["custom", "repo"]);
      expect(result.content).toBe("- custom\n- repo");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });
});
