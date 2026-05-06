/**
 * JSON I/O Module
 *
 * Centralized JSON file operations with schema validation.
 * Provides type-safe reading and writing of JSON files using Zod schemas.
 */
import type { ZodTypeAny, z } from "zod";
/**
 * JSON read result
 */
export interface JsonReadResult<T> {
    success: boolean;
    data: T | null;
    error?: string;
    path: string;
}
/**
 * JSON write result
 */
export interface JsonWriteResult {
    success: boolean;
    error?: string;
    path: string;
}
/**
 * JSON read options
 */
export interface JsonReadOptions {
    /** Create default if file doesn't exist */
    createDefault?: boolean;
    /** Default value if file doesn't exist */
    defaultValue?: unknown;
}
/**
 * JSON write options
 */
export interface JsonWriteOptions {
    /** Indentation spaces (default: 2) */
    indent?: number;
    /** Create parent directories if needed */
    createDirs?: boolean;
    /** Add trailing newline */
    trailingNewline?: boolean;
}
/**
 * Read a JSON file
 *
 * @param path - File path to read
 * @param options - Read options
 * @returns Parsed JSON data or null
 */
export declare function readJsonFile<T = unknown>(path: string, options?: JsonReadOptions): JsonReadResult<T>;
/**
 * Read a JSON file with Zod schema validation
 *
 * @param path - File path to read
 * @param schema - Zod schema for validation
 * @param options - Read options
 * @returns Validated data or null with error details
 */
export declare function readJsonFileValidated<T extends ZodTypeAny>(path: string, schema: T, options?: JsonReadOptions): JsonReadResult<z.infer<T>>;
/**
 * Write JSON to a file
 *
 * @param path - File path to write
 * @param data - Data to write
 * @param options - Write options
 * @returns Write result
 */
export declare function writeJsonFile<T>(path: string, data: T, options?: JsonWriteOptions): JsonWriteResult;
/**
 * Write JSON with schema validation before writing
 *
 * @param path - File path to write
 * @param data - Data to write
 * @param schema - Zod schema to validate against
 * @param options - Write options
 * @returns Write result
 */
export declare function writeJsonFileValidated<T extends ZodTypeAny>(path: string, data: unknown, schema: T, options?: JsonWriteOptions): JsonWriteResult;
/**
 * Read or create a JSON file with default value
 *
 * @param path - File path
 * @param defaultValue - Default value if file doesn't exist
 * @returns File contents or default
 */
export declare function readOrCreateJsonFile<T>(path: string, defaultValue: T): JsonReadResult<T>;
/**
 * Update a JSON file by applying a transform function
 *
 * @param path - File path
 * @param transform - Transform function
 * @param defaultValue - Default value if file doesn't exist
 * @returns Updated data or error
 */
export declare function updateJsonFile<T>(path: string, transform: (current: T) => T, defaultValue?: T): JsonReadResult<T>;
/**
 * Check if a JSON file exists and is valid
 *
 * @param path - File path
 * @param schema - Optional Zod schema for validation
 * @returns Whether file exists and is valid
 */
export declare function isValidJsonFile<T extends ZodTypeAny>(path: string, schema?: T): boolean;
/**
 * Get JSON file stats
 */
export declare function getJsonFileInfo(path: string): {
    exists: boolean;
    valid: boolean;
    size?: number;
    keys?: string[];
};
//# sourceMappingURL=json-io.d.ts.map