/**
 * Configuration types for CLI, validation rules, and settings schemas.
 *
 * This is the single source of truth for .chimera-lab/config.json at both
 * org and repo levels. Both levels share the same ConfigSchema; org provides
 * defaults and repo overrides specific fields.
 */
import { z } from "zod";
/**
 * A single template variable with optional metadata.
 * Use varsToRecord() to convert to a key→value map for template rendering.
 */
export declare const VarDefinitionSchema: z.ZodObject<{
    /** Variable key (e.g. "org.author.name") */
    key: z.ZodString;
    /** Variable value */
    value: z.ZodUnknown;
    /** Human-readable description */
    description: z.ZodOptional<z.ZodString>;
    /** Expected value type hint (e.g. "string", "email", "url") */
    type: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    key: string;
    value?: unknown;
    type?: string | undefined;
    description?: string | undefined;
}, {
    key: string;
    value?: unknown;
    type?: string | undefined;
    description?: string | undefined;
}>;
export type VarDefinition = z.infer<typeof VarDefinitionSchema>;
/**
 * A single badge definition for the <badges> directive.
 * provider="shields.io" → renders as a shields.io img.shields.io URL.
 */
export declare const BadgeDefinitionSchema: z.ZodObject<{
    /** Key used in the directive name="…" attribute */
    name: z.ZodString;
    /** Badge provider — currently only shields.io is supported */
    provider: z.ZodEnum<["shields.io"]>;
    /** Left-side label text (empty string for label-less badges) */
    label: z.ZodOptional<z.ZodString>;
    /**
     * Right-side message text.
     * Required when `src` is omitted (static badge path computation).
     * Optional when `src` is provided (full URL template used instead).
     */
    message: z.ZodOptional<z.ZodString>;
    /** Badge color — hex (without #) or shields.io named color */
    color: z.ZodOptional<z.ZodString>;
    /** Badge style */
    style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
    /** Optional hyperlink wrapping the badge image (fixed URL) */
    link: z.ZodOptional<z.ZodString>;
    /**
     * Full image URL template for non-badge-path shields.io endpoints.
     * Supports `{repo.owner}` and `{repo.name}` placeholders.
     * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
     * When set, `label`/`message`/`color` are ignored for URL construction.
     */
    src: z.ZodOptional<z.ZodString>;
    /**
     * Link URL template (used alongside `src` for dynamic links).
     * Supports `{repo.owner}` and `{repo.name}` placeholders.
     * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
     */
    href: z.ZodOptional<z.ZodString>;
    /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
    alt: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    name: string;
    provider: "shields.io";
    message?: string | undefined;
    href?: string | undefined;
    link?: string | undefined;
    color?: string | undefined;
    label?: string | undefined;
    style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
    src?: string | undefined;
    alt?: string | undefined;
}, {
    name: string;
    provider: "shields.io";
    message?: string | undefined;
    href?: string | undefined;
    link?: string | undefined;
    color?: string | undefined;
    label?: string | undefined;
    style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
    src?: string | undefined;
    alt?: string | undefined;
}>;
export type BadgeDefinition = z.infer<typeof BadgeDefinitionSchema>;
/**
 * Convert a vars array to a key→value record for template rendering.
 */
export declare function varsToRecord(vars: VarDefinition[]): Record<string, unknown>;
/**
 * Convert a key→value record to a vars array (migration helper).
 */
export declare function recordToVars(record: Record<string, unknown>): VarDefinition[];
/**
 * Full settings shape. Used as the canonical schema for .chimera-lab/config.json
 * at both org and repo levels.
 *
 * Rules:
 * - Unknown keys are rejected (.strict()).
 * - All fields are optional at both levels (OrgSettingsSchema / RepoSettingsSchema
 *   are ConfigSchema.partial()).
 * - Org values are defaults; repo values override field-by-field.
 */
export declare const ConfigSchema: z.ZodObject<{
    /** Schema version for migration checks */
    version: z.ZodOptional<z.ZodNumber>;
    /** Org/repo display name (usually only set in org) */
    name: z.ZodOptional<z.ZodString>;
    /**
     * Organization identity fields.
     * Set at org level; repos may override individual fields.
     * Values are exposed as {org.name} and {org.slogan} in badge/var templates.
     */
    org: z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>;
    /** Default template for this level */
    template: z.ZodOptional<z.ZodString>;
    /** List of available template names (usually only set in org) */
    templates: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Validation rules configuration */
    validation: z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>;
    /** Template variables as structured objects */
    vars: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>;
    /** Badge definitions referenced by the <badges> directive */
    badges: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>;
    /**
     * Label definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    labels: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>;
    /**
     * Milestone definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    milestones: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>;
    /** LLM prompt settings */
    llm: z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>;
    /** Terminal display customization */
    display: z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>;
}, "passthrough", z.ZodTypeAny, z.objectOutputType<{
    /** Schema version for migration checks */
    version: z.ZodOptional<z.ZodNumber>;
    /** Org/repo display name (usually only set in org) */
    name: z.ZodOptional<z.ZodString>;
    /**
     * Organization identity fields.
     * Set at org level; repos may override individual fields.
     * Values are exposed as {org.name} and {org.slogan} in badge/var templates.
     */
    org: z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>;
    /** Default template for this level */
    template: z.ZodOptional<z.ZodString>;
    /** List of available template names (usually only set in org) */
    templates: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Validation rules configuration */
    validation: z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>;
    /** Template variables as structured objects */
    vars: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>;
    /** Badge definitions referenced by the <badges> directive */
    badges: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>;
    /**
     * Label definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    labels: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>;
    /**
     * Milestone definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    milestones: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>;
    /** LLM prompt settings */
    llm: z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>;
    /** Terminal display customization */
    display: z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>;
}, z.ZodTypeAny, "passthrough">, z.objectInputType<{
    /** Schema version for migration checks */
    version: z.ZodOptional<z.ZodNumber>;
    /** Org/repo display name (usually only set in org) */
    name: z.ZodOptional<z.ZodString>;
    /**
     * Organization identity fields.
     * Set at org level; repos may override individual fields.
     * Values are exposed as {org.name} and {org.slogan} in badge/var templates.
     */
    org: z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>;
    /** Default template for this level */
    template: z.ZodOptional<z.ZodString>;
    /** List of available template names (usually only set in org) */
    templates: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Validation rules configuration */
    validation: z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>;
    /** Template variables as structured objects */
    vars: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>;
    /** Badge definitions referenced by the <badges> directive */
    badges: z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>;
    /**
     * Label definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    labels: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>;
    /**
     * Milestone definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    milestones: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>;
    /** LLM prompt settings */
    llm: z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>;
    /** Terminal display customization */
    display: z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>;
}, z.ZodTypeAny, "passthrough">>;
export type Config = z.infer<typeof ConfigSchema>;
/**
 * Org-level settings (.chimera-lab/config.json at the org root).
 * Any subset of ConfigSchema fields.
 */
export declare const OrgSettingsSchema: z.ZodObject<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, "passthrough", z.ZodTypeAny, z.objectOutputType<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, z.ZodTypeAny, "passthrough">, z.objectInputType<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, z.ZodTypeAny, "passthrough">>;
export type OrgSettings = z.infer<typeof OrgSettingsSchema>;
/**
 * Repo-level settings (.chimera-lab/config.json inside a repository).
 * Any subset of ConfigSchema fields; values override org defaults.
 */
export declare const RepoSettingsSchema: z.ZodObject<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, "passthrough", z.ZodTypeAny, z.objectOutputType<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, z.ZodTypeAny, "passthrough">, z.objectInputType<{
    version: z.ZodOptional<z.ZodOptional<z.ZodNumber>>;
    name: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    org: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.ZodOptional<z.ZodString>;
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name?: string | undefined;
        slogan?: string | undefined;
    }, {
        name?: string | undefined;
        slogan?: string | undefined;
    }>>>;
    template: z.ZodOptional<z.ZodOptional<z.ZodString>>;
    templates: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodString, "many">>>;
    validation: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        ruleConfig: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }, {
        disabledRules?: string[] | undefined;
        ruleConfig?: Record<string, unknown> | undefined;
    }>>>;
    vars: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Variable key (e.g. "org.author.name") */
        key: z.ZodString;
        /** Variable value */
        value: z.ZodUnknown;
        /** Human-readable description */
        description: z.ZodOptional<z.ZodString>;
        /** Expected value type hint (e.g. "string", "email", "url") */
        type: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }, {
        key: string;
        value?: unknown;
        type?: string | undefined;
        description?: string | undefined;
    }>, "many">>>;
    badges: z.ZodOptional<z.ZodOptional<z.ZodArray<z.ZodObject<{
        /** Key used in the directive name="…" attribute */
        name: z.ZodString;
        /** Badge provider — currently only shields.io is supported */
        provider: z.ZodEnum<["shields.io"]>;
        /** Left-side label text (empty string for label-less badges) */
        label: z.ZodOptional<z.ZodString>;
        /**
         * Right-side message text.
         * Required when `src` is omitted (static badge path computation).
         * Optional when `src` is provided (full URL template used instead).
         */
        message: z.ZodOptional<z.ZodString>;
        /** Badge color — hex (without #) or shields.io named color */
        color: z.ZodOptional<z.ZodString>;
        /** Badge style */
        style: z.ZodOptional<z.ZodEnum<["flat", "flat-square", "plastic", "for-the-badge", "social"]>>;
        /** Optional hyperlink wrapping the badge image (fixed URL) */
        link: z.ZodOptional<z.ZodString>;
        /**
         * Full image URL template for non-badge-path shields.io endpoints.
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
         * When set, `label`/`message`/`color` are ignored for URL construction.
         */
        src: z.ZodOptional<z.ZodString>;
        /**
         * Link URL template (used alongside `src` for dynamic links).
         * Supports `{repo.owner}` and `{repo.name}` placeholders.
         * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
         */
        href: z.ZodOptional<z.ZodString>;
        /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
        alt: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }, {
        name: string;
        provider: "shields.io";
        message?: string | undefined;
        href?: string | undefined;
        link?: string | undefined;
        color?: string | undefined;
        label?: string | undefined;
        style?: "flat" | "flat-square" | "plastic" | "for-the-badge" | "social" | undefined;
        src?: string | undefined;
        alt?: string | undefined;
    }>, "many">>>;
    labels: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        name: z.ZodString;
        color: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        name: string;
        color: string;
        description?: string | undefined;
    }, {
        name: string;
        color: string;
        description?: string | undefined;
    }>, "many">>>>;
    milestones: z.ZodOptional<z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodArray<z.ZodObject<{
        title: z.ZodString;
        description: z.ZodOptional<z.ZodString>;
        dueOn: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }, {
        title: string;
        description?: string | undefined;
        dueOn?: string | undefined;
    }>, "many">>>>;
    llm: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        headerPrompts?: Record<string, string> | undefined;
    }, {
        headerPrompts?: Record<string, string> | undefined;
    }>>>;
    display: z.ZodOptional<z.ZodOptional<z.ZodObject<{
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        colors?: Record<string, string> | undefined;
    }, {
        colors?: Record<string, string> | undefined;
    }>>>;
}, z.ZodTypeAny, "passthrough">>;
export type RepoSettings = z.infer<typeof RepoSettingsSchema>;
/**
 * Header rule configuration
 */
export declare const HeaderRulesConfigSchema: z.ZodObject<{
    /** Require emoji prefix on H2 headers */
    requireEmojiPrefix: z.ZodDefault<z.ZodBoolean>;
    /** Enforce typed header names */
    enforceTypedHeaders: z.ZodDefault<z.ZodBoolean>;
    /** Custom headers to allow */
    allowCustomHeaders: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Files to ignore */
    ignoredFiles: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    requireEmojiPrefix: boolean;
    enforceTypedHeaders: boolean;
    allowCustomHeaders?: string[] | undefined;
    ignoredFiles?: string[] | undefined;
}, {
    requireEmojiPrefix?: boolean | undefined;
    enforceTypedHeaders?: boolean | undefined;
    allowCustomHeaders?: string[] | undefined;
    ignoredFiles?: string[] | undefined;
}>;
export type HeaderRulesConfig = z.infer<typeof HeaderRulesConfigSchema>;
/**
 * Link rule configuration
 */
export declare const LinkRulesConfigSchema: z.ZodObject<{
    /** Check local links exist */
    checkLocalLinks: z.ZodDefault<z.ZodBoolean>;
    /** Check external links reachable */
    checkExternalLinks: z.ZodDefault<z.ZodBoolean>;
    /** Patterns to ignore */
    ignoredPatterns: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    checkLocalLinks: boolean;
    checkExternalLinks: boolean;
    ignoredPatterns?: string[] | undefined;
}, {
    checkLocalLinks?: boolean | undefined;
    checkExternalLinks?: boolean | undefined;
    ignoredPatterns?: string[] | undefined;
}>;
export type LinkRulesConfig = z.infer<typeof LinkRulesConfigSchema>;
/**
 * TOC (Table of Contents) rule configuration
 */
export declare const TocRulesConfigSchema: z.ZodObject<{
    /** Require TOC in documents */
    required: z.ZodDefault<z.ZodBoolean>;
    /** Max heading depth to include */
    maxDepth: z.ZodDefault<z.ZodNumber>;
}, "strip", z.ZodTypeAny, {
    required: boolean;
    maxDepth: number;
}, {
    required?: boolean | undefined;
    maxDepth?: number | undefined;
}>;
export type TocRulesConfig = z.infer<typeof TocRulesConfigSchema>;
/**
 * Code block rule configuration
 */
export declare const CodeBlockRulesConfigSchema: z.ZodObject<{
    /** Require language specification */
    requireLanguage: z.ZodDefault<z.ZodBoolean>;
    /** Default language for unlabeled blocks */
    defaultLanguage: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    requireLanguage: boolean;
    defaultLanguage?: string | undefined;
}, {
    requireLanguage?: boolean | undefined;
    defaultLanguage?: string | undefined;
}>;
export type CodeBlockRulesConfig = z.infer<typeof CodeBlockRulesConfigSchema>;
/**
 * Full validation rules configuration
 */
export declare const ValidationRulesConfigSchema: z.ZodObject<{
    /** Header rules */
    headers: z.ZodOptional<z.ZodObject<{
        /** Require emoji prefix on H2 headers */
        requireEmojiPrefix: z.ZodDefault<z.ZodBoolean>;
        /** Enforce typed header names */
        enforceTypedHeaders: z.ZodDefault<z.ZodBoolean>;
        /** Custom headers to allow */
        allowCustomHeaders: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        /** Files to ignore */
        ignoredFiles: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    }, "strip", z.ZodTypeAny, {
        requireEmojiPrefix: boolean;
        enforceTypedHeaders: boolean;
        allowCustomHeaders?: string[] | undefined;
        ignoredFiles?: string[] | undefined;
    }, {
        requireEmojiPrefix?: boolean | undefined;
        enforceTypedHeaders?: boolean | undefined;
        allowCustomHeaders?: string[] | undefined;
        ignoredFiles?: string[] | undefined;
    }>>;
    /** Link rules */
    links: z.ZodOptional<z.ZodObject<{
        /** Check local links exist */
        checkLocalLinks: z.ZodDefault<z.ZodBoolean>;
        /** Check external links reachable */
        checkExternalLinks: z.ZodDefault<z.ZodBoolean>;
        /** Patterns to ignore */
        ignoredPatterns: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    }, "strip", z.ZodTypeAny, {
        checkLocalLinks: boolean;
        checkExternalLinks: boolean;
        ignoredPatterns?: string[] | undefined;
    }, {
        checkLocalLinks?: boolean | undefined;
        checkExternalLinks?: boolean | undefined;
        ignoredPatterns?: string[] | undefined;
    }>>;
    /** TOC rules */
    toc: z.ZodOptional<z.ZodObject<{
        /** Require TOC in documents */
        required: z.ZodDefault<z.ZodBoolean>;
        /** Max heading depth to include */
        maxDepth: z.ZodDefault<z.ZodNumber>;
    }, "strip", z.ZodTypeAny, {
        required: boolean;
        maxDepth: number;
    }, {
        required?: boolean | undefined;
        maxDepth?: number | undefined;
    }>>;
    /** Code block rules */
    codeBlocks: z.ZodOptional<z.ZodObject<{
        /** Require language specification */
        requireLanguage: z.ZodDefault<z.ZodBoolean>;
        /** Default language for unlabeled blocks */
        defaultLanguage: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        requireLanguage: boolean;
        defaultLanguage?: string | undefined;
    }, {
        requireLanguage?: boolean | undefined;
        defaultLanguage?: string | undefined;
    }>>;
    /** Disabled rule names */
    disabledRules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    headers?: {
        requireEmojiPrefix: boolean;
        enforceTypedHeaders: boolean;
        allowCustomHeaders?: string[] | undefined;
        ignoredFiles?: string[] | undefined;
    } | undefined;
    codeBlocks?: {
        requireLanguage: boolean;
        defaultLanguage?: string | undefined;
    } | undefined;
    links?: {
        checkLocalLinks: boolean;
        checkExternalLinks: boolean;
        ignoredPatterns?: string[] | undefined;
    } | undefined;
    toc?: {
        required: boolean;
        maxDepth: number;
    } | undefined;
    disabledRules?: string[] | undefined;
}, {
    headers?: {
        requireEmojiPrefix?: boolean | undefined;
        enforceTypedHeaders?: boolean | undefined;
        allowCustomHeaders?: string[] | undefined;
        ignoredFiles?: string[] | undefined;
    } | undefined;
    codeBlocks?: {
        requireLanguage?: boolean | undefined;
        defaultLanguage?: string | undefined;
    } | undefined;
    links?: {
        checkLocalLinks?: boolean | undefined;
        checkExternalLinks?: boolean | undefined;
        ignoredPatterns?: string[] | undefined;
    } | undefined;
    toc?: {
        required?: boolean | undefined;
        maxDepth?: number | undefined;
    } | undefined;
    disabledRules?: string[] | undefined;
}>;
export type ValidationRulesConfig = z.infer<typeof ValidationRulesConfigSchema>;
/**
 * CLI configuration
 */
export declare const CliConfigSchema: z.ZodObject<{
    /** Organization root path */
    orgPath: z.ZodOptional<z.ZodString>;
    /** GitHub API token */
    githubToken: z.ZodOptional<z.ZodString>;
    /** Preferred GitHub backend */
    githubBackend: z.ZodOptional<z.ZodEnum<["cli", "api"]>>;
    /** Default output format */
    outputFormat: z.ZodDefault<z.ZodEnum<["table", "json", "tree"]>>;
    /** Color output enabled */
    colorOutput: z.ZodDefault<z.ZodBoolean>;
}, "strip", z.ZodTypeAny, {
    outputFormat: "table" | "json" | "tree";
    colorOutput: boolean;
    orgPath?: string | undefined;
    githubToken?: string | undefined;
    githubBackend?: "cli" | "api" | undefined;
}, {
    orgPath?: string | undefined;
    githubToken?: string | undefined;
    githubBackend?: "cli" | "api" | undefined;
    outputFormat?: "table" | "json" | "tree" | undefined;
    colorOutput?: boolean | undefined;
}>;
export type CliConfig = z.infer<typeof CliConfigSchema>;
//# sourceMappingURL=config.d.ts.map