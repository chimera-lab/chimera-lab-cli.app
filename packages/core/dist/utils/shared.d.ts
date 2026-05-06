/**
 * Shared utility helpers used across packages.
 */
/**
 * Cast an unknown value to a plain-object record.
 * Returns an empty record when the value is null, an array, or a primitive.
 */
export declare function asRecord(value: unknown): Record<string, unknown>;
/**
 * Collapse all whitespace runs to a single space and trim.
 */
export declare function singleLine(value: string): string;
/**
 * Return true when a field value should be treated as absent / empty.
 */
export declare function isMissingValue(v: unknown): boolean;
//# sourceMappingURL=shared.d.ts.map