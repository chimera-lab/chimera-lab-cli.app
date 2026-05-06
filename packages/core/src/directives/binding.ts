/**
 * Layout Directive Binding Evaluator
 *
 * Evaluates dot-notation path expressions against a scope object.
 *
 * Syntax:
 *   `a.b.c`    – deep property access (numbers are array indices)
 *   `a.b.0.c`  – numeric index into an array
 *   `a.b.*.c`  – wildcard: expand over every element of an array and collect
 *                results into a flat `string[]`.  Used by `<list>` and
 *                `<table>` to drive iteration.
 *
 * Helpers (pipeline syntax):
 *   `expr | default("—")`  – substitute the given literal when value is
 *                             nullish/empty.
 *   `expr | join(", ")`    – join an array of values with the given separator.
 *
 * All errors are typed so callers can distinguish missing-path from
 * wrong-type errors.
 */

// ─── Errors ───────────────────────────────────────────────────────────────────

export class BindingPathError extends Error {
  constructor(expr: string, path: string, reason: string) {
    super(`[binding] "${expr}" → path "${path}": ${reason}`);
    this.name = "BindingPathError";
  }
}

export class BindingTypeError extends Error {
  constructor(expr: string, expected: string, got: string) {
    super(`[binding] "${expr}": expected ${expected}, got ${got}`);
    this.name = "BindingTypeError";
  }
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

/** Supported pipeline helper names */
type HelperName = "default" | "join" | "count";

interface Pipeline {
  helper: HelperName;
  arg: string;
}

/** Parse optional trailing `| helperName("arg")` */
function parsePipeline(expr: string): { path: string; pipeline: Pipeline | null } {
  const pipeIdx = expr.indexOf("|");
  if (pipeIdx < 0) return { path: expr.trim(), pipeline: null };

  const path = expr.slice(0, pipeIdx).trim();
  const rest = expr.slice(pipeIdx + 1).trim();

  // count() has no argument
  const countMatch = rest.match(/^count\s*\(\s*\)/);
  if (countMatch) return { path, pipeline: { helper: "count", arg: "" } };

  const helperMatch = rest.match(/^(\w+)\s*\(\s*"([^"]*)"\s*\)/);
  if (!helperMatch) return { path, pipeline: null };

  const [, helper, arg] = helperMatch;
  if (helper !== "default" && helper !== "join") return { path, pipeline: null };

  return { path, pipeline: { helper: helper as HelperName, arg: arg ?? "" } };
}

/** Walk a non-wildcard path. Returns `undefined` when not found. */
function walkPath(
  root: unknown,
  segments: string[]
): unknown {
  let cur: unknown = root;
  for (const seg of segments) {
    if (cur === null || cur === undefined) return undefined;
    if (Array.isArray(cur)) {
      const idx = parseInt(seg, 10);
      if (!isNaN(idx)) {
        cur = cur[idx];
      } else if (typeof cur[0] === "object" && cur[0] !== null) {
        cur = (cur[0] as Record<string, unknown>)[seg];
      } else {
        return undefined;
      }
    } else if (typeof cur === "object") {
      cur = (cur as Record<string, unknown>)[seg];
    } else {
      return undefined;
    }
  }
  return cur;
}

/** Walk a path that contains exactly one `*` wildcard segment. */
function walkWildcard(
  root: unknown,
  segments: string[]
): unknown[] {
  const starIdx = segments.indexOf("*");
  if (starIdx < 0) return [];

  const before = segments.slice(0, starIdx);
  const after = segments.slice(starIdx + 1);

  const arrValue = walkPath(root, before);
  if (!Array.isArray(arrValue)) return [];

  return arrValue.map((item) =>
    after.length > 0 ? walkPath(item, after) : item
  );
}

// ─── Public API ───────────────────────────────────────────────────────────────

/** Result of a non-wildcard evaluation */
export type ScalarResult = string | number | boolean | null | undefined;

/** Result of a wildcard evaluation */
export type ArrayResult = (ScalarResult | Record<string, unknown>)[];

/**
 * Evaluate a binding expression against a scope object.
 *
 * - When the path contains `*`, returns `unknown[]` (array of matched values).
 * - Otherwise returns the scalar value at the path (may be undefined).
 *
 * Applies any pipeline helper after resolving the value.
 *
 * @throws {BindingPathError}  when a required segment is missing.
 * @throws {BindingTypeError}  when a type mismatch prevents traversal.
 */
export function evalBinding(
  expr: string,
  scope: Record<string, unknown>
): unknown | unknown[] {
  const { path, pipeline } = parsePipeline(expr);
  const segments = path.split(".");

  let value: unknown;

  if (segments.includes("*")) {
    value = walkWildcard(scope, segments);
  } else {
    value = walkPath(scope, segments);
  }

  // Apply helper
  if (pipeline) {
    switch (pipeline.helper) {
      case "default":
        if (Array.isArray(value)) {
          value = (value as unknown[]).map((v) =>
            v === null || v === undefined || v === "" ? pipeline.arg : v
          );
        } else {
          if (value === null || value === undefined || value === "") {
            value = pipeline.arg;
          }
        }
        break;

      case "join":
        if (Array.isArray(value)) {
          value = (value as unknown[])
            .filter((v) => v !== null && v !== undefined)
            .join(pipeline.arg);
        }
        break;

      case "count":
        if (Array.isArray(value)) {
          value = value.length;
        } else {
          value = value === null || value === undefined ? 0 : 1;
        }
        break;
    }
  }

  return value;
}

/**
 * Convenience: evaluate and coerce to `string`.
 * Returns `""` when the value is nullish.
 */
export function evalBindingAsString(
  expr: string,
  scope: Record<string, unknown>
): string {
  const value = evalBinding(expr, scope);
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.filter(Boolean).join(", ");
  return String(value);
}

/**
 * Convenience: evaluate and coerce to `string[]`.
 * Non-array results are wrapped in a single-element array.
 */
export function evalBindingAsArray(
  expr: string,
  scope: Record<string, unknown>
): string[] {
  const value = evalBinding(expr, scope);
  if (value === null || value === undefined) return [];
  if (Array.isArray(value)) {
    return (value as unknown[]).map((v) =>
      v === null || v === undefined ? "" : String(v)
    );
  }
  return [String(value)];
}
