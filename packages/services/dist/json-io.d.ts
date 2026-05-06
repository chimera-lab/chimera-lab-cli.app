/**
 * JSON I/O utility helpers with optional schema validation.
 */
import type { ZodType } from "zod";
export interface JsonValidationIssue {
    path: string;
    message: string;
}
export interface JsonIOError {
    code: "not-found" | "read-failed" | "parse-failed" | "validation-failed" | "write-failed";
    path: string;
    message: string;
    issues?: JsonValidationIssue[];
}
export interface JsonReadResult<T> {
    data: T | null;
    raw?: unknown;
    error?: JsonIOError;
}
export interface WriteJsonOptions {
    pretty?: boolean;
    trailingNewline?: boolean;
    atomic?: boolean;
}
export interface JsonWriteResult {
    success: boolean;
    error?: JsonIOError;
}
/**
 * Read and parse JSON file without schema validation.
 */
export declare function readJsonFile(filePath: string): JsonReadResult<unknown>;
/**
 * Read, parse, and validate JSON file using a Zod schema.
 */
export declare function readValidatedJsonFile<T>(filePath: string, schema: ZodType<T>): JsonReadResult<T>;
/**
 * Serialize and write JSON file.
 */
export declare function writeJsonFile(filePath: string, data: unknown, options?: WriteJsonOptions): JsonWriteResult;
//# sourceMappingURL=json-io.d.ts.map