import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { describe, expect, it } from "vitest";
import { inferTechStack } from "./tech-stack-inferrer.js";

describe("inferTechStack", () => {
  it("detects Node.js and TypeScript from package.json", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(
        join(root, "package.json"),
        JSON.stringify({
          engines: { node: ">=20" },
          devDependencies: { typescript: "^5.0.0" },
        })
      );
      const stack = inferTechStack(root);
      const names = stack.map((e) => e.name);
      expect(names).toContain("Node.js");
      expect(names).toContain("TypeScript");
      expect(stack.find((e) => e.name === "Node.js")?.version).toBe(">=20");
      expect(stack.find((e) => e.name === "TypeScript")?.category).toBe("Language");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("detects React framework from dependencies", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(
        join(root, "package.json"),
        JSON.stringify({ dependencies: { react: "^18.0.0" } })
      );
      const stack = inferTechStack(root);
      const names = stack.map((e) => e.name);
      expect(names).toContain("React");
      expect(stack.find((e) => e.name === "React")?.category).toBe("Framework");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("detects Python from pyproject.toml with FastAPI", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(
        join(root, "pyproject.toml"),
        `[tool.poetry.dependencies]\npython = "^3.11"\nfastapi = "^0.100.0"\n`
      );
      const stack = inferTechStack(root);
      const names = stack.map((e) => e.name);
      expect(names).toContain("Python");
      expect(names).toContain("FastAPI");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("detects Docker from Dockerfile", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(join(root, "Dockerfile"), "FROM node:20\n");
      const stack = inferTechStack(root);
      expect(stack.map((e) => e.name)).toContain("Docker");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("detects Laravel from composer.json", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(
        join(root, "composer.json"),
        JSON.stringify({ require: { "laravel/framework": "^10.0" } })
      );
      const stack = inferTechStack(root);
      const names = stack.map((e) => e.name);
      expect(names).toContain("PHP");
      expect(names).toContain("Laravel");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("returns empty array when no marker files exist", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      const stack = inferTechStack(root);
      expect(stack).toHaveLength(0);
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("does not throw on malformed package.json", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(join(root, "package.json"), "{ invalid json }");
      expect(() => inferTechStack(root)).not.toThrow();
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });

  it("detects Make from Makefile", () => {
    const root = mkdtempSync(join(tmpdir(), "cmr-infer-"));
    try {
      writeFileSync(join(root, "Makefile"), "build:\n\techo done\n");
      const stack = inferTechStack(root);
      expect(stack.map((e) => e.name)).toContain("Make");
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  });
});
