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
export declare class BindingPathError extends Error {
    constructor(expr: string, path: string, reason: string);
}
export declare class BindingTypeError extends Error {
    constructor(expr: string, expected: string, got: string);
}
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
export declare function evalBinding(expr: string, scope: Record<string, unknown>): unknown | unknown[];
/**
 * Convenience: evaluate and coerce to `string`.
 * Returns `""` when the value is nullish.
 */
export declare function evalBindingAsString(expr: string, scope: Record<string, unknown>): string;
/**
 * Convenience: evaluate and coerce to `string[]`.
 * Non-array results are wrapped in a single-element array.
 */
export declare function evalBindingAsArray(expr: string, scope: Record<string, unknown>): string[];
//# sourceMappingURL=binding.d.ts.map