/**
 * JSON I/O utility helpers with optional schema validation.
 */

import { existsSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import type { ZodType } from "zod";

export interface JsonValidationIssue {
  path: string;
  message: string;
}

export interface JsonIOError {
  code:
    | "not-found"
    | "read-failed"
    | "parse-failed"
    | "validation-failed"
    | "write-failed";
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
export function readJsonFile(filePath: string): JsonReadResult<unknown> {
  if (!existsSync(filePath)) {
    return {
      data: null,
      error: {
        code: "not-found",
        path: filePath,
        message: `File not found: ${filePath}`,
      },
    };
  }

  let content = "";
  try {
    content = readFileSync(filePath, "utf-8");
  } catch (error) {
    return {
      data: null,
      error: {
        code: "read-failed",
        path: filePath,
        message: `Failed to read file: ${error instanceof Error ? error.message : String(error)}`,
      },
    };
  }

  try {
    const raw = JSON.parse(content) as unknown;
    return { data: raw, raw };
  } catch (error) {
    return {
      data: null,
      error: {
        code: "parse-failed",
        path: filePath,
        message: `JSON parse error: ${error instanceof Error ? error.message : String(error)}`,
      },
    };
  }
}

/**
 * Read, parse, and validate JSON file using a Zod schema.
 */
export function readValidatedJsonFile<T>(
  filePath: string,
  schema: ZodType<T>
): JsonReadResult<T> {
  const parsed = readJsonFile(filePath);
  if (!parsed.data) {
    return {
      data: null,
      error: parsed.error,
      raw: parsed.raw,
    };
  }

  const result = schema.safeParse(parsed.data);
  if (result.success) {
    return {
      data: result.data,
      raw: parsed.data,
    };
  }

  return {
    data: null,
    raw: parsed.data,
    error: {
      code: "validation-failed",
      path: filePath,
      message: "Schema validation failed",
      issues: result.error.issues.map((issue) => ({
        path: issue.path.join("."),
        message: issue.message,
      })),
    },
  };
}

/**
 * Serialize and write JSON file.
 */
export function writeJsonFile(
  filePath: string,
  data: unknown,
  options: WriteJsonOptions = {}
): JsonWriteResult {
  const {
    pretty = true,
    trailingNewline = true,
    atomic = false,
  } = options;

  const payload = pretty ? JSON.stringify(data, null, 2) : JSON.stringify(data);
  const finalPayload = trailingNewline ? `${payload}\n` : payload;

  try {
    if (atomic) {
      const tempPath = `${filePath}.tmp-${process.pid}-${Date.now()}`;
      writeFileSync(tempPath, finalPayload, "utf-8");
      renameSync(tempPath, filePath);
    } else {
      writeFileSync(filePath, finalPayload, "utf-8");
    }

    return { success: true };
  } catch (error) {
    return {
      success: false,
      error: {
        code: "write-failed",
        path: filePath,
        message: `Failed to write file: ${error instanceof Error ? error.message : String(error)}`,
      },
    };
  }
}