/**
 * Metadata Fields Registry
 *
 * Central registry of metadata fields the CLI knows about. Each entry
 * declares how to read/write the field on a `RepoMetadata` object, how to
 * (best-effort) infer it from repository context, and a human prompt to
 * use when the value is missing and the user is interactive.
 *
 * This module is pure: no I/O, no inquirer. The CLI layer wraps it with
 * an interactive prompter (see `packages/cli/src/utils/metadata-prompt.ts`).
 */
import type { RepoMetadata } from "@chimera-lab/core";
export interface MetadataFieldContext {
    repoPath: string;
    orgName?: string;
    /** Best-effort GitHub `{ owner, repo }` parsed from the git remote, if any. */
    remote?: {
        owner: string;
        repo: string;
    } | null;
    /** Optional explicit project name (e.g. inferred from path `…/foo.project/`). */
    projectName?: string | null;
}
export interface MetadataFieldDefinition<T = unknown> {
    /** Stable identifier (also used in CLI flags / `cmr meta set <key>`). */
    key: string;
    /** Human label. */
    label: string;
    /** One-line description shown in prompts and warnings. */
    description: string;
    /** Read the current value from a metadata object. Returns `undefined` if absent. */
    get: (meta: RepoMetadata) => T | undefined;
    /** Return a new metadata object with the value applied. */
    set: (meta: RepoMetadata, value: T) => RepoMetadata;
    /** Best-effort inference from repo context. Returns `undefined` if not inferable. */
    infer?: (ctx: MetadataFieldContext) => T | undefined;
    /** Validate a candidate value. Return `null` if valid, error string otherwise. */
    validate?: (value: T) => string | null;
    /** When true, missing values trigger warnings during render/check. */
    important?: boolean;
    /** Inquirer-style prompt kind. */
    prompt?: "input" | "list" | "checkbox";
    /** Whether the value is a list (e.g. tags, authors). */
    isList?: boolean;
}
export declare const METADATA_FIELDS: MetadataFieldDefinition<unknown>[];
export declare const METADATA_FIELD_BY_KEY: Map<string, MetadataFieldDefinition<unknown>>;
/**
 * Compute which fields are missing from a metadata object. Returns the
 * subset of the registry whose `get()` is `undefined` (or empty for lists).
 */
export declare function listMissingFields(meta: RepoMetadata | null | undefined, options?: {
    onlyImportant?: boolean;
}): MetadataFieldDefinition<unknown>[];
/**
 * Apply a textual answer to a field, parsing list types and validating.
 * Returns `{ value }` on success or `{ error }` on validation failure.
 */
export declare function applyFieldAnswer(field: MetadataFieldDefinition<unknown>, raw: string): {
    value: unknown;
} | {
    error: string;
};
//# sourceMappingURL=metadata-fields.d.ts.map