import { describe, expect, it } from "vitest";
import { getVarDeclaration, hasVarDeclaration } from "./code-language-groups.js";

// ─── getVarDeclaration ────────────────────────────────────────────────────────

describe("getVarDeclaration", () => {
  it("bash — shell-style declaration", () => {
    expect(getVarDeclaration("bash", "REPO_SRC", "https://github.com/x/y")).toBe(
      "REPO_SRC=https://github.com/x/y"
    );
  });

  it("sh — shell-style declaration", () => {
    expect(getVarDeclaration("sh", "NAME", "value")).toBe("NAME=value");
  });

  it("js — const declaration", () => {
    expect(getVarDeclaration("js", "API_URL", "https://api.x.com")).toBe(
      'const API_URL = "https://api.x.com"'
    );
  });

  it("typescript — const declaration", () => {
    expect(getVarDeclaration("typescript", "TOKEN", "abc123")).toBe(
      'const TOKEN = "abc123"'
    );
  });

  it("python — assignment declaration", () => {
    expect(getVarDeclaration("python", "DB_URL", "postgres://...")).toBe(
      'DB_URL = "postgres://..."'
    );
  });

  it("html — returns null (markup language)", () => {
    expect(getVarDeclaration("html", "NAME", "value")).toBeNull();
  });

  it("md — returns null (markup language)", () => {
    expect(getVarDeclaration("md", "X", "y")).toBeNull();
  });

  it("unknown language — falls back to shell-style", () => {
    expect(getVarDeclaration("elixir", "NAME", "val")).toBe("NAME=val");
  });
});

// ─── hasVarDeclaration ────────────────────────────────────────────────────────

describe("hasVarDeclaration", () => {
  it("returns false when variable is not present", () => {
    const body = "git clone $SOME_OTHER_VAR\necho done\n";
    expect(hasVarDeclaration(body, "REPO_SRC")).toBe(false);
  });

  it("returns true for shell-style declaration (NAME=value)", () => {
    const body = "REPO_SRC=something\ngit clone $REPO_SRC\n";
    expect(hasVarDeclaration(body, "REPO_SRC")).toBe(true);
  });

  it("returns true for const declaration (JS/TS style)", () => {
    const body = 'const REPO_SRC = "x"\nconsole.log(REPO_SRC);\n';
    expect(hasVarDeclaration(body, "REPO_SRC")).toBe(true);
  });

  it("returns true for python-style assignment declaration", () => {
    const body = 'REPO_SRC = "x"\nprint(REPO_SRC)\n';
    expect(hasVarDeclaration(body, "REPO_SRC")).toBe(true);
  });
});
