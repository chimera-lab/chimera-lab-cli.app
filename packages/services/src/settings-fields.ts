/**
 * Settings Fields Registry
 *
 * Counterpart of `metadata-fields.ts` for `.chimera-lab/settings.json`.
 * Models the well-known *interactive* settings fields:
 *
 *   - Org-level contact metadata (security email, author name/email) that
 *     templates reference via `<!-- <var key="org.contacts.email.security"> -->`
 *     and similar.
 *   - Repository-level template override.
 *   - Validation knobs that benefit from explicit listing.
 *
 * Each field knows its *scope* (org / repo / both), where it lives inside
 * the settings document, and how to validate a user-supplied value.
 *
 * The registry is pure: no I/O, no inquirer.
 */

import type { RepoSettings, VarDefinition } from "@chimera-lab/core";
import { varsToRecord, recordToVars } from "@chimera-lab/core";

export interface SettingsFieldDefinition<T = unknown> {
  /** Stable identifier used as `<var key="…">` and on the CLI. */
  key: string;
  /** Human label shown in prompts. */
  label: string;
  /** One-line description (used in prompts and `cmr config missing`). */
  description: string;
  /** When true, missing values trigger warn-once notices during render. */
  important?: boolean;
  /** Whether the value is a list (comma-separated input). */
  isList?: boolean;
  /** Read the value from a settings document; `undefined` if absent/empty. */
  get: (settings: RepoSettings) => T | undefined;
  /** Return a new settings document with the value applied. */
  set: (settings: RepoSettings, value: T) => RepoSettings;
  /** Validate a candidate value. Returns `null` if valid, error string otherwise. */
  validate?: (value: T) => string | null;
}

/**
 * Read a `settings.vars[<key>]` entry. Returns undefined when absent or empty.
 * Supports both the legacy record format and the new VarDefinition array.
 */
function getMetadataKey(settings: RepoSettings, metaKey: string): string | undefined {
  const raw = (settings as Record<string, unknown>)["vars"];
  if (Array.isArray(raw)) {
    const entry = varsToRecord(raw as Parameters<typeof varsToRecord>[0]);
    const v = entry[metaKey];
    return typeof v === "string" && v.trim().length > 0 ? v : undefined;
  }
  // Legacy record fallback
  const meta = typeof raw === "object" && raw !== null ? (raw as Record<string, unknown>) : {};
  const v = meta[metaKey];
  return typeof v === "string" && v.trim().length > 0 ? v : undefined;
}

/**
 * Set a `settings.vars[<key>]` entry, returning a new document.
 * Always writes the array format (VarDefinition[]).
 */
function setMetadataKey(settings: RepoSettings, metaKey: string, value: string): RepoSettings {
  const rawVars = (settings as Record<string, unknown>)["vars"];
  const currentVars: VarDefinition[] = Array.isArray(rawVars)
    ? (rawVars as VarDefinition[])
    : recordToVars(typeof rawVars === "object" && rawVars !== null ? (rawVars as Record<string, string>) : {});

  const exists = currentVars.findIndex(v => v.key === metaKey);
  const next: VarDefinition[] = exists >= 0
    ? currentVars.map((v, i) => (i === exists ? { ...v, value } : v))
    : [...currentVars, { key: metaKey, value }];

  return { ...settings, vars: next } as RepoSettings;
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validateEmail(value: string): string | null {
  if (!value || !value.trim()) return "Required";
  return EMAIL_RE.test(value.trim()) ? null : "Must be a valid email address";
}

function singleLine(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

export const SETTINGS_FIELDS: ReadonlyArray<SettingsFieldDefinition<any>> = [
  {
    key: "org.contacts.email.security",
    label: "Security contact email",
    description:
      "Address shown in SECURITY.md / CODE_OF_CONDUCT.md for private escalation.",
    important: true,
    get: s => getMetadataKey(s, "org.contacts.email.security"),
    set: (s, v) => setMetadataKey(s, "org.contacts.email.security", v as string),
    validate: validateEmail,
  } as SettingsFieldDefinition<string>,
  {
    key: "org.author.name",
    label: "Responsible author name",
    description: "Name of the maintainer / responsible author for the organization.",
    important: true,
    get: s => getMetadataKey(s, "org.author.name"),
    set: (s, v) => setMetadataKey(s, "org.author.name", v as string),
    validate: v => (String(v ?? "").trim().length > 0 ? null : "Required"),
  } as SettingsFieldDefinition<string>,
  {
    key: "org.author.email",
    label: "Responsible author email",
    description: "Contact email for the responsible author.",
    important: true,
    get: s => getMetadataKey(s, "org.author.email"),
    set: (s, v) => setMetadataKey(s, "org.author.email", v as string),
    validate: validateEmail,
  } as SettingsFieldDefinition<string>,
  {
    key: "template",
    label: "Template override",
    description: "Repository-specific template name (overrides org default).",
    get: s => {
      const v = (s as Record<string, unknown>)["template"];
      return typeof v === "string" && v.length > 0 ? v : undefined;
    },
    set: (s, v) => ({ ...s, template: v as string }) as RepoSettings,
  } as SettingsFieldDefinition<string>,
  {
    key: "validation.disabledRules",
    label: "Disabled validation rules",
    description: "Comma-separated list of validation rule IDs to disable.",
    isList: true,
    get: s => {
      const validation = (s as Record<string, unknown>)["validation"];
      const v = typeof validation === "object" && validation !== null
        ? (validation as Record<string, unknown>)["disabledRules"]
        : undefined;
      return Array.isArray(v) && v.length > 0 ? (v as string[]) : undefined;
    },
    set: (s, v) => {
      const validation = typeof (s as Record<string, unknown>)["validation"] === "object"
        ? ((s as Record<string, unknown>)["validation"] as Record<string, unknown>)
        : {};
      return { ...s, validation: { ...validation, disabledRules: v as string[] } } as RepoSettings;
    },
  } as SettingsFieldDefinition<string[]>,
];

export const SETTINGS_FIELD_BY_KEY: Map<string, SettingsFieldDefinition<any>> = new Map(
  SETTINGS_FIELDS.map(f => [f.key, f])
);

/** True when this key is registered as an important settings field. */
export function isImportantSettingsKey(key: string): boolean {
  return Boolean(SETTINGS_FIELD_BY_KEY.get(key)?.important);
}

export interface ListMissingSettingsOptions {
  onlyImportant?: boolean;
}

/**
 * Compute which settings fields are missing in a settings document.
 */
export function listMissingSettings(
  settings: RepoSettings | null | undefined,
  options: ListMissingSettingsOptions = {}
): SettingsFieldDefinition<any>[] {
  const s = (settings ?? {}) as RepoSettings;
  return SETTINGS_FIELDS.filter(f => {
    if (options.onlyImportant && !f.important) return false;
    const v = f.get(s);
    if (v === undefined || v === null) return true;
    if (Array.isArray(v) && v.length === 0) return true;
    if (typeof v === "string" && v.trim().length === 0) return true;
    return false;
  });
}

/**
 * Apply a textual answer to a settings field, parsing list types and validating.
 */
export function applySettingsFieldAnswer(
  field: SettingsFieldDefinition<any>,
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
