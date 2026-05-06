/**
 * JSON I/O Module
 *
 * Centralized JSON file operations with schema validation.
 * Provides type-safe reading and writing of JSON files using Zod schemas.
 */
import { existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
/**
 * Read a JSON file
 *
 * @param path - File path to read
 * @param options - Read options
 * @returns Parsed JSON data or null
 */
export function readJsonFile(path, options = {}) {
    if (!existsSync(path)) {
        if (options.createDefault && options.defaultValue !== undefined) {
            return {
                success: true,
                data: options.defaultValue,
                path,
            };
        }
        return {
            success: false,
            data: null,
            error: `File not found: ${path}`,
            path,
        };
    }
    try {
        const content = readFileSync(path, "utf-8");
        const data = JSON.parse(content);
        return {
            success: true,
            data,
            path,
        };
    }
    catch (e) {
        const error = e instanceof Error ? e.message : "Unknown parse error";
        return {
            success: false,
            data: null,
            error: `Failed to parse JSON: ${error}`,
            path,
        };
    }
}
/**
 * Read a JSON file with Zod schema validation
 *
 * @param path - File path to read
 * @param schema - Zod schema for validation
 * @param options - Read options
 * @returns Validated data or null with error details
 */
export function readJsonFileValidated(path, schema, options = {}) {
    const result = readJsonFile(path, options);
    if (!result.success) {
        return result;
    }
    const parsed = schema.safeParse(result.data);
    if (!parsed.success) {
        const errors = parsed.error.issues
            .map((i) => `${i.path.join(".")}: ${i.message}`)
            .join("; ");
        return {
            success: false,
            data: null,
            error: `Validation failed: ${errors}`,
            path,
        };
    }
    return {
        success: true,
        data: parsed.data,
        path,
    };
}
/**
 * Write JSON to a file
 *
 * @param path - File path to write
 * @param data - Data to write
 * @param options - Write options
 * @returns Write result
 */
export function writeJsonFile(path, data, options = {}) {
    const { indent = 2, createDirs = true, trailingNewline = true } = options;
    try {
        if (createDirs) {
            const dir = dirname(path);
            if (!existsSync(dir)) {
                mkdirSync(dir, { recursive: true });
            }
        }
        let content = JSON.stringify(data, null, indent);
        if (trailingNewline) {
            content += "\n";
        }
        writeFileSync(path, content);
        return {
            success: true,
            path,
        };
    }
    catch (e) {
        const error = e instanceof Error ? e.message : "Unknown write error";
        return {
            success: false,
            error: `Failed to write JSON: ${error}`,
            path,
        };
    }
}
/**
 * Write JSON with schema validation before writing
 *
 * @param path - File path to write
 * @param data - Data to write
 * @param schema - Zod schema to validate against
 * @param options - Write options
 * @returns Write result
 */
export function writeJsonFileValidated(path, data, schema, options = {}) {
    const parsed = schema.safeParse(data);
    if (!parsed.success) {
        const errors = parsed.error.issues
            .map((i) => `${i.path.join(".")}: ${i.message}`)
            .join("; ");
        return {
            success: false,
            error: `Validation failed: ${errors}`,
            path,
        };
    }
    return writeJsonFile(path, parsed.data, options);
}
/**
 * Read or create a JSON file with default value
 *
 * @param path - File path
 * @param defaultValue - Default value if file doesn't exist
 * @returns File contents or default
 */
export function readOrCreateJsonFile(path, defaultValue) {
    if (!existsSync(path)) {
        const writeResult = writeJsonFile(path, defaultValue);
        if (!writeResult.success) {
            return {
                success: false,
                data: null,
                error: writeResult.error,
                path,
            };
        }
        return {
            success: true,
            data: defaultValue,
            path,
        };
    }
    return readJsonFile(path);
}
/**
 * Update a JSON file by applying a transform function
 *
 * @param path - File path
 * @param transform - Transform function
 * @param defaultValue - Default value if file doesn't exist
 * @returns Updated data or error
 */
export function updateJsonFile(path, transform, defaultValue) {
    const readResult = readJsonFile(path, {
        createDefault: defaultValue !== undefined,
        defaultValue,
    });
    if (!readResult.success || readResult.data === null) {
        return readResult;
    }
    const updated = transform(readResult.data);
    const writeResult = writeJsonFile(path, updated);
    if (!writeResult.success) {
        return {
            success: false,
            data: null,
            error: writeResult.error,
            path,
        };
    }
    return {
        success: true,
        data: updated,
        path,
    };
}
/**
 * Check if a JSON file exists and is valid
 *
 * @param path - File path
 * @param schema - Optional Zod schema for validation
 * @returns Whether file exists and is valid
 */
export function isValidJsonFile(path, schema) {
    if (!existsSync(path)) {
        return false;
    }
    if (schema) {
        const result = readJsonFileValidated(path, schema);
        return result.success;
    }
    const result = readJsonFile(path);
    return result.success;
}
/**
 * Get JSON file stats
 */
export function getJsonFileInfo(path) {
    if (!existsSync(path)) {
        return { exists: false, valid: false };
    }
    try {
        const content = readFileSync(path, "utf-8");
        const data = JSON.parse(content);
        const size = content.length;
        const keys = typeof data === "object" && data !== null ? Object.keys(data) : [];
        return {
            exists: true,
            valid: true,
            size,
            keys,
        };
    }
    catch {
        return { exists: true, valid: false };
    }
}
//# sourceMappingURL=json-io.js.map