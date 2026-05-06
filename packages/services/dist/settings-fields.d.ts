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
import type { RepoSettings } from "@chimera-lab/core";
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
export declare const SETTINGS_FIELDS: SettingsFieldDefinition<unknown>[];
export declare const SETTINGS_FIELD_BY_KEY: Map<string, SettingsFieldDefinition<unknown>>;
/** True when this key is registered as an important settings field. */
export declare function isImportantSettingsKey(key: string): boolean;
export interface ListMissingSettingsOptions {
    onlyImportant?: boolean;
}
/**
 * Compute which settings fields are missing in a settings document.
 */
export declare function listMissingSettings(settings: RepoSettings | null | undefined, options?: ListMissingSettingsOptions): SettingsFieldDefinition<unknown>[];
/**
 * Apply a textual answer to a settings field, parsing list types and validating.
 */
export declare function applySettingsFieldAnswer(field: SettingsFieldDefinition<unknown>, raw: string): {
    value: unknown;
} | {
    error: string;
};
//# sourceMappingURL=settings-fields.d.ts.map