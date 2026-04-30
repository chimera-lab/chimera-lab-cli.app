/**
 * Shared utility helpers used across packages.
 */

/**
 * Cast an unknown value to a plain-object record.
 * Returns an empty record when the value is null, an array, or a primitive.
 */
export function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

/**
 * Collapse all whitespace runs to a single space and trim.
 */
export function singleLine(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

/**
 * Return true when a field value should be treated as absent / empty.
 */
export function isMissingValue(v: unknown): boolean {
  return (
    v === undefined ||
    v === null ||
    (Array.isArray(v) && v.length === 0) ||
    (typeof v === "string" && v.trim() === "")
  );
}
