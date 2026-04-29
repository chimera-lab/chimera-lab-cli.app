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

import { basename } from "node:path";
import type { RepoMetadata } from "@chimera-lab/core";
import { inferRepoType } from "@chimera-lab/core";

export interface MetadataFieldContext {
  repoPath: string;
  orgName?: string;
  /** Best-effort GitHub `{ owner, repo }` parsed from the git remote, if any. */
  remote?: { owner: string; repo: string } | null;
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

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function setRepoField<T>(meta: RepoMetadata, field: string, value: T): RepoMetadata {
  return {
    ...meta,
    repo: { ...asRecord(meta.repo), [field]: value },
  } as RepoMetadata;
}

/**
 * Strip a one-line value (no newlines, trimmed).
 */
function singleLine(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

export const METADATA_FIELDS: ReadonlyArray<MetadataFieldDefinition<any>> = [
  {
    key: "description",
    label: "Description",
    description: "One-line summary of what this repository is for.",
    important: true,
    prompt: "input",
    get: meta => (typeof meta.description === "string" ? meta.description : undefined),
    set: (meta, value) => ({ ...meta, description: value as string }),
    validate: value => {
      const v = String(value ?? "").trim();
      if (v.length === 0) return "Description is required";
      if (v.length > 200) return "Keep description under 200 chars";
      return null;
    },
  } as MetadataFieldDefinition<string>,
  {
    key: "tags",
    label: "Tags",
    description: "Comma-separated keywords used for the tagline and topic chips.",
    important: true,
    prompt: "input",
    isList: true,
    get: meta => (Array.isArray(meta.tags) ? meta.tags : undefined),
    set: (meta, value) => ({ ...meta, tags: value as string[] }),
    validate: value => {
      const arr = value as string[];
      if (!Array.isArray(arr) || arr.length === 0) return "Provide at least one tag";
      if (arr.some(t => t.length === 0)) return "Tags cannot be empty";
      return null;
    },
  } as MetadataFieldDefinition<string[]>,
  {
    key: "authors",
    label: "Authors",
    description: "Comma-separated list of authors or maintainers.",
    prompt: "input",
    isList: true,
    get: meta => (Array.isArray(meta.authors) ? meta.authors : undefined),
    set: (meta, value) => ({ ...meta, authors: value as string[] }),
    infer: ctx => (ctx.remote?.owner ? [ctx.remote.owner] : undefined),
  } as MetadataFieldDefinition<string[]>,
  {
    key: "repo.name",
    label: "Repository name",
    description: "Short identifier for the repository (defaults to directory name).",
    prompt: "input",
    get: meta => {
      const v = asRecord(meta.repo)["name"];
      return typeof v === "string" ? v : undefined;
    },
    set: (meta, value) => setRepoField(meta, "name", value),
    infer: ctx => basename(ctx.repoPath),
    validate: value => (String(value ?? "").trim().length > 0 ? null : "Required"),
  } as MetadataFieldDefinition<string>,
  {
    key: "repo.type",
    label: "Repository type",
    description: "Suffix-based type (e.g. project, package, app, template, topic).",
    important: true,
    prompt: "input",
    get: meta => {
      const v = asRecord(meta.repo)["type"];
      return typeof v === "string" && v.length > 0 ? v : undefined;
    },
    set: (meta, value) => setRepoField(meta, "type", value),
    infer: ctx => {
      const t = inferRepoType(basename(ctx.repoPath));
      return t.length > 0 ? t : undefined;
    },
  } as MetadataFieldDefinition<string>,
  {
    key: "repo.project",
    label: "Project",
    description: "Parent project name when this repo lives under a `*.project/`.",
    prompt: "input",
    get: meta => {
      const v = asRecord(meta.repo)["project"];
      return typeof v === "string" && v.length > 0 ? v : undefined;
    },
    set: (meta, value) => setRepoField(meta, "project", value),
    infer: ctx => {
      if (ctx.projectName) return ctx.projectName;
      const m = ctx.repoPath.match(/([^/]+)\.project\//);
      return m?.[1];
    },
  } as MetadataFieldDefinition<string>,
];

export const METADATA_FIELD_BY_KEY: Map<string, MetadataFieldDefinition<any>> = new Map(
  METADATA_FIELDS.map(f => [f.key, f])
);

/**
 * Compute which fields are missing from a metadata object. Returns the
 * subset of the registry whose `get()` is `undefined` (or empty for lists).
 */
export function listMissingFields(
  meta: RepoMetadata | null | undefined,
  options: { onlyImportant?: boolean } = {}
): MetadataFieldDefinition<any>[] {
  const m = (meta ?? {}) as RepoMetadata;
  return METADATA_FIELDS.filter(f => {
    if (options.onlyImportant && !f.important) return false;
    const v = f.get(m);
    if (v === undefined || v === null) return true;
    if (Array.isArray(v) && v.length === 0) return true;
    if (typeof v === "string" && v.trim().length === 0) return true;
    return false;
  });
}

/**
 * Apply a textual answer to a field, parsing list types and validating.
 * Returns `{ value }` on success or `{ error }` on validation failure.
 */
export function applyFieldAnswer(
  field: MetadataFieldDefinition<any>,
  raw: string
): { value: unknown } | { error: string } {
  let parsed: unknown;
  if (field.isList) {
    parsed = raw
      .split(",")
      .map(s => singleLine(s))
      .filter(s => s.length > 0);
  } else {
    parsed = singleLine(raw);
  }
  if (field.validate) {
    const err = field.validate(parsed as never);
    if (err) return { error: err };
  }
  return { value: parsed };
}

export { singleLine as normalizeFieldString };
