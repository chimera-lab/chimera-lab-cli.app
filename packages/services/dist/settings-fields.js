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
import { varsToRecord, singleLine, isMissingValue } from "@chimera-lab/core";
/**
 * Read a `settings.vars[<key>]` entry. Returns undefined when absent or empty.
 */
function getMetadataKey(settings, metaKey) {
    const raw = settings.vars ?? [];
    return varsToRecord(raw)[metaKey];
}
/**
 * Set a `settings.vars[<key>]` entry, returning a new document.
 * Always writes the array format (VarDefinition[]).
 */
function setMetadataKey(settings, metaKey, value) {
    const rawVars = settings.vars;
    const currentVars = rawVars ?? [];
    const exists = currentVars.findIndex(v => v.key === metaKey);
    const next = exists >= 0
        ? currentVars.map((v, i) => (i === exists ? { ...v, value } : v))
        : [...currentVars, { key: metaKey, value }];
    return { ...settings, vars: next };
}
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
function validateEmail(value) {
    if (!value || !value.trim())
        return "Required";
    return EMAIL_RE.test(value.trim()) ? null : "Must be a valid email address";
}
export const SETTINGS_FIELDS = [
    {
        key: "org.contacts.email.security",
        label: "Security contact email",
        description: "Address shown in SECURITY.md / CODE_OF_CONDUCT.md for private escalation.",
        important: true,
        get: s => getMetadataKey(s, "org.contacts.email.security"),
        set: (s, v) => setMetadataKey(s, "org.contacts.email.security", v),
        validate: validateEmail,
    },
    {
        key: "org.author.name",
        label: "Responsible author name",
        description: "Name of the maintainer / responsible author for the organization.",
        important: true,
        get: s => getMetadataKey(s, "org.author.name"),
        set: (s, v) => setMetadataKey(s, "org.author.name", v),
        validate: v => (String(v ?? "").trim().length > 0 ? null : "Required"),
    },
    {
        key: "org.author.email",
        label: "Responsible author email",
        description: "Contact email for the responsible author.",
        important: true,
        get: s => getMetadataKey(s, "org.author.email"),
        set: (s, v) => setMetadataKey(s, "org.author.email", v),
        validate: validateEmail,
    },
    {
        key: "template",
        label: "Template override",
        description: "Repository-specific template name (overrides org default).",
        get: s => {
            const v = s.template;
            return typeof v === "string" && v.length > 0 ? v : undefined;
        },
        set: (s, v) => ({ ...s, template: v }),
    },
    {
        key: "validation.disabledRules",
        label: "Disabled validation rules",
        description: "Comma-separated list of validation rule IDs to disable.",
        isList: true,
        get: s => {
            const v = s.validation?.disabledRules;
            return Array.isArray(v) && v.length > 0 ? v : undefined;
        },
        set: (s, v) => ({
            ...s,
            validation: { ...s.validation, disabledRules: v },
        }),
    },
];
export const SETTINGS_FIELD_BY_KEY = new Map(SETTINGS_FIELDS.map(f => [f.key, f]));
/** True when this key is registered as an important settings field. */
export function isImportantSettingsKey(key) {
    return Boolean(SETTINGS_FIELD_BY_KEY.get(key)?.important);
}
/**
 * Compute which settings fields are missing in a settings document.
 */
export function listMissingSettings(settings, options = {}) {
    const s = (settings ?? {});
    return SETTINGS_FIELDS.filter(f => {
        if (options.onlyImportant && !f.important)
            return false;
        const v = f.get(s);
        return isMissingValue(v);
    });
}
/**
 * Apply a textual answer to a settings field, parsing list types and validating.
 */
export function applySettingsFieldAnswer(field, raw) {
    let parsed;
    if (field.isList) {
        parsed = raw
            .split(",")
            .map(s => singleLine(s))
            .filter(s => s.length > 0);
    }
    else {
        parsed = singleLine(raw);
    }
    if (field.validate) {
        const err = field.validate(parsed);
        if (err)
            return { error: err };
    }
    return { value: parsed };
}
//# sourceMappingURL=settings-fields.js.map