import { describe, expect, it } from "vitest";
import {
  evalBinding,
  evalBindingAsString,
  evalBindingAsArray,
  BindingPathError,
} from "./binding.js";

// ─── evalBinding ──────────────────────────────────────────────────────────────

describe("evalBinding", () => {
  it("resolves a simple dot path", () => {
    expect(evalBinding("a.b.c", { a: { b: { c: 42 } } })).toBe(42);
  });

  it("resolves a numeric index", () => {
    expect(evalBinding("items.0.name", { items: [{ name: "alpha" }] })).toBe("alpha");
  });

  it("returns undefined for missing path segments", () => {
    expect(evalBinding("a.b.missing", { a: { b: {} } })).toBeUndefined();
  });

  it("expands wildcard * over an array", () => {
    const scope = { items: [{ name: "alpha" }, { name: "beta" }] };
    const result = evalBinding("items.*.name", scope);
    expect(result).toEqual(["alpha", "beta"]);
  });

  it("returns empty array for wildcard on non-array", () => {
    const result = evalBinding("items.*.name", { items: "not-an-array" });
    expect(result).toEqual([]);
  });

  it("applies default helper to scalar", () => {
    const result = evalBinding('a.missing | default("—")', { a: {} });
    expect(result).toBe("—");
  });

  it("applies default helper to each item in array", () => {
    const scope = { items: [{ name: "" }, { name: "beta" }] };
    const result = evalBinding('items.*.name | default("—")', scope);
    expect(result).toEqual(["—", "beta"]);
  });

  it("applies join helper to array", () => {
    const scope = { tags: ["a", "b", "c"] };
    const result = evalBinding('tags.* | join(", ")', scope);
    expect(result).toBe("a, b, c");
  });

  it("handles top-level array wildcard", () => {
    const scope = { list: ["x", "y"] };
    const result = evalBinding("list.*", scope);
    expect(result).toEqual(["x", "y"]);
  });
});

// ─── evalBindingAsString ──────────────────────────────────────────────────────

describe("evalBindingAsString", () => {
  it("coerces a number to string", () => {
    expect(evalBindingAsString("level", { level: 2 })).toBe("2");
  });

  it("returns empty string for undefined path", () => {
    expect(evalBindingAsString("a.b", { a: {} })).toBe("");
  });

  it("joins array values with comma for array result", () => {
    const scope = { items: [{ name: "a" }, { name: "b" }] };
    expect(evalBindingAsString("items.*.name", scope)).toBe("a, b");
  });
});

// ─── evalBindingAsArray ───────────────────────────────────────────────────────

describe("evalBindingAsArray", () => {
  it("returns array of strings for wildcard expression", () => {
    const scope = { items: [{ name: "alpha" }, { name: "beta" }] };
    expect(evalBindingAsArray("items.*.name", scope)).toEqual(["alpha", "beta"]);
  });

  it("wraps scalar in single-element array", () => {
    expect(evalBindingAsArray("val", { val: "hello" })).toEqual(["hello"]);
  });

  it("returns empty array for undefined path", () => {
    expect(evalBindingAsArray("missing", {})).toEqual([]);
  });

  it("coerces null array items to empty string", () => {
    const scope = { items: [{ name: null }, { name: "b" }] };
    expect(evalBindingAsArray("items.*.name", scope)).toEqual(["", "b"]);
  });
});
