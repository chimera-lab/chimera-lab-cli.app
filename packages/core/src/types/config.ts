/**
 * Configuration types for CLI, validation rules, and settings schemas.
 *
 * This is the single source of truth for .chimera-lab/config.json at both
 * org and repo levels. Both levels share the same ConfigSchema; org provides
 * defaults and repo overrides specific fields.
 */

import { z } from "zod";
import { LabelDefinitionSchema, MilestoneDefinitionSchema } from "./repository.js";
import { ClassificationConfigSchema } from "../classification/schema.js";

// ─── Var definition ──────────────────────────────────────────────────────────

/**
 * A single template variable with optional metadata.
 * Use varsToRecord() to convert to a key→value map for template rendering.
 */
export const VarDefinitionSchema = z.object({
  /** Variable key (e.g. "org.author.name") */
  key: z.string().min(1),
  /** Variable value */
  value: z.unknown(),
  /** Human-readable description */
  description: z.string().optional(),
  /** Expected value type hint (e.g. "string", "email", "url") */
  type: z.string().optional(),
});

export type VarDefinition = z.infer<typeof VarDefinitionSchema>;

// ─── Badge definition ──────────────────────────────────────────────────────────

/**
 * A single badge definition for the <badges> directive.
 * provider="shields.io" → renders as a shields.io img.shields.io URL.
 */
export const BadgeDefinitionSchema = z.object({
  /** Key used in the directive name="…" attribute */
  name: z.string().min(1),
  /** Badge provider — currently only shields.io is supported */
  provider: z.enum(["shields.io"]),
  /** Left-side label text (empty string for label-less badges) */
  label: z.string().optional(),
  /**
   * Right-side message text.
   * Required when `src` is omitted (static badge path computation).
   * Optional when `src` is provided (full URL template used instead).
   */
  message: z.string().optional(),
  /** Badge color — hex (without #) or shields.io named color */
  color: z.string().optional(),
  /** Badge style */
  style: z.enum(["flat", "flat-square", "plastic", "for-the-badge", "social"]).optional(),
  /** Optional hyperlink wrapping the badge image (fixed URL) */
  link: z.string().url().optional(),
  /**
   * Full image URL template for non-badge-path shields.io endpoints.
   * Supports `{repo.owner}` and `{repo.name}` placeholders.
   * Example: "https://img.shields.io/github/license/{repo.owner}/{repo.name}"
   * When set, `label`/`message`/`color` are ignored for URL construction.
   */
  src: z.string().optional(),
  /**
   * Link URL template (used alongside `src` for dynamic links).
   * Supports `{repo.owner}` and `{repo.name}` placeholders.
   * Example: "https://github.com/{repo.owner}/{repo.name}/issues"
   */
  href: z.string().optional(),
  /** Alt text for the img element (defaults to "{label} {message}" if omitted) */
  alt: z.string().optional(),
});

export type BadgeDefinition = z.infer<typeof BadgeDefinitionSchema>;

/**
 * Convert a vars array to a key→value record for template rendering.
 */
export function varsToRecord(vars: VarDefinition[]): Record<string, unknown> {
  return Object.fromEntries(vars.map((v) => [v.key, v.value]));
}

/**
 * Convert a key→value record to a vars array (migration helper).
 */
export function recordToVars(record: Record<string, unknown>): VarDefinition[] {
  return Object.entries(record).map(([key, value]) => ({ key, value }));
}

/**
 * Full settings shape. Used as the canonical schema for .chimera-lab/config.json
 * at both org and repo levels.
 *
 * Rules:
 * - Unknown keys are rejected (.strict()).
 * - All fields are optional at both levels (OrgConfigSchema / RepoConfigSchema
 *   are ConfigSchema.partial()).
 * - Org values are defaults; repo values override field-by-field.
 */
export const ConfigSchema = z
  .object({
    /** Schema version for migration checks */
    version: z.number().int().min(1).optional(),
    /** Org/repo display name (usually only set in org) */
    name: z.string().optional(),
    /**
     * Organization identity fields.
     * Set at org level; repos may override individual fields.
     * Values are exposed as {org.name} and {org.slogan} in badge/var templates.
     */
    org: z
      .object({
        /** Organization display name (e.g. "chimera-lab"). Exposed as {org.name}. */
        name: z.string().optional(),
        /** Organization tagline / slogan. Exposed as {org.slogan}. */
        slogan: z.string().optional(),
      })
      .optional(),
    /** Default template for this level */
    template: z.string().optional(),
    /** List of available template names (usually only set in org) */
    templates: z.array(z.string()).optional(),
    /** Validation rules configuration */
    validation: z
      .object({
        disabledRules: z.array(z.string()).optional(),
        ruleConfig: z.record(z.unknown()).optional(),
      })
      .optional(),
    /** Template variables as structured objects */
    vars: z.array(VarDefinitionSchema).optional(),
    /** Badge definitions referenced by the <badges> directive */
    badges: z.array(BadgeDefinitionSchema).optional(),
    /**
     * Label definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    labels: z.record(z.array(LabelDefinitionSchema)).optional(),
    /**
     * Milestone definitions grouped by name.
     * Org groups are inherited by repos; repos may override entries or add groups.
     */
    milestones: z.record(z.array(MilestoneDefinitionSchema)).optional(),
    /** LLM prompt settings */
    llm: z
      .object({
        /** Default prompts keyed by typed header name (e.g. "Overview") */
        headerPrompts: z.record(z.string()).optional(),
      })
      .optional(),
    /** Terminal display customization */
    display: z
      .object({
        /** Chalk method chains keyed by element name (e.g. "h1", "code") */
        colors: z.record(z.string()).optional(),
      })
      .optional(),
    /**
     * File-pattern groups keyed by name (e.g. "doc_patterns", "agent_patterns").
     * Values are glob arrays; a single string is also accepted for one-pattern groups.
     * Consumed by template/file-selection helpers; cascade is repo-deep-merge over org.
     */
    patterns: z.record(z.union([z.array(z.string()), z.string()])).optional(),
    /**
     * Classification configuration stored directly in config.json.
     * No separate pattern file is used; cascade is nearest-level-wins field-by-field.
     */
    classification: ClassificationConfigSchema.optional(),
  })
  .passthrough();

export type Config = z.infer<typeof ConfigSchema>;

/**
 * Org-level settings (.chimera-lab/config.json at the org root).
 * Any subset of ConfigSchema fields.
 */
export const OrgConfigSchema = ConfigSchema.partial();
export type OrgConfig = z.infer<typeof OrgConfigSchema>;

/**
 * Repo-level settings (.chimera-lab/config.json inside a repository).
 * Any subset of ConfigSchema fields; values override org defaults.
 */
export const RepoConfigSchema = ConfigSchema.partial();
export type RepoConfig = z.infer<typeof RepoConfigSchema>;

/**
 * Header rule configuration
 */
export const HeaderRulesConfigSchema = z.object({
  /** Require emoji prefix on H2 headers */
  requireEmojiPrefix: z.boolean().default(true),
  /** Enforce typed header names */
  enforceTypedHeaders: z.boolean().default(true),
  /** Custom headers to allow */
  allowCustomHeaders: z.array(z.string()).optional(),
  /** Files to ignore */
  ignoredFiles: z.array(z.string()).optional(),
});

export type HeaderRulesConfig = z.infer<typeof HeaderRulesConfigSchema>;

/**
 * Link rule configuration
 */
export const LinkRulesConfigSchema = z.object({
  /** Check local links exist */
  checkLocalLinks: z.boolean().default(true),
  /** Check external links reachable */
  checkExternalLinks: z.boolean().default(false),
  /** Patterns to ignore */
  ignoredPatterns: z.array(z.string()).optional(),
});

export type LinkRulesConfig = z.infer<typeof LinkRulesConfigSchema>;

/**
 * TOC (Table of Contents) rule configuration
 */
export const TocRulesConfigSchema = z.object({
  /** Require TOC in documents */
  required: z.boolean().default(false),
  /** Max heading depth to include */
  maxDepth: z.number().int().min(1).max(6).default(3),
});

export type TocRulesConfig = z.infer<typeof TocRulesConfigSchema>;

/**
 * Code block rule configuration
 */
export const CodeBlockRulesConfigSchema = z.object({
  /** Require language specification */
  requireLanguage: z.boolean().default(true),
  /** Default language for unlabeled blocks */
  defaultLanguage: z.string().optional(),
});

export type CodeBlockRulesConfig = z.infer<typeof CodeBlockRulesConfigSchema>;

/**
 * Full validation rules configuration
 */
export const ValidationRulesConfigSchema = z.object({
  /** Header rules */
  headers: HeaderRulesConfigSchema.optional(),
  /** Link rules */
  links: LinkRulesConfigSchema.optional(),
  /** TOC rules */
  toc: TocRulesConfigSchema.optional(),
  /** Code block rules */
  codeBlocks: CodeBlockRulesConfigSchema.optional(),
  /** Disabled rule names */
  disabledRules: z.array(z.string()).optional(),
});

export type ValidationRulesConfig = z.infer<typeof ValidationRulesConfigSchema>;

/**
 * CLI configuration
 */
export const CliConfigSchema = z.object({
  /** Organization root path */
  orgPath: z.string().optional(),
  /** GitHub API token */
  githubToken: z.string().optional(),
  /** Preferred GitHub backend */
  githubBackend: z.enum(["cli", "api"]).optional(),
  /** Default output format */
  outputFormat: z.enum(["table", "json", "tree"]).default("table"),
  /** Color output enabled */
  colorOutput: z.boolean().default(true),
});

export type CliConfig = z.infer<typeof CliConfigSchema>;
