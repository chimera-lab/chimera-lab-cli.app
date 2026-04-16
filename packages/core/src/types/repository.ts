/**
 * Repository and organization types
 */

import { z } from "zod";

/**
 * Repository suffix types (naming convention)
 */
export const RepoSuffixSchema = z.enum([
  ".topic",
  ".project",
  ".app",
  ".package",
  ".scaffold",
  ".template",
  ".overview",
  ".diy",
]);

export type RepoSuffix = z.infer<typeof RepoSuffixSchema>;

/**
 * Suffix descriptions for documentation
 */
export const SUFFIX_DESCRIPTIONS: Record<RepoSuffix, string> = {
  ".topic": "Knowledge organization",
  ".project": "Dedicated projects",
  ".app": "Applications and tools",
  ".package": "Libraries and packages",
  ".scaffold": "Boilerplates and generators",
  ".template": "Repository templates",
  ".overview": "Learning material and guides",
  ".diy": "DIY and hardware projects",
};

/**
 * Repository model
 */
export const RepoModelSchema = z.object({
  /** Repository name (e.g., "chimera-lab-cli.app") */
  name: z.string(),
  /** Full path on filesystem */
  path: z.string(),
  /** Repository suffix type */
  suffix: RepoSuffixSchema.optional(),
  /** Template type this repo uses */
  template: z.string().optional(),
  /** Hierarchy level (0 = root) */
  level: z.number().int().min(0).default(0),
  /** Whether this is a planned/placeholder repo */
  isPlanned: z.boolean().default(false),
  /** Whether this is a template repository */
  isTemplate: z.boolean().default(false),
  /** Remote URL */
  remoteUrl: z.string().optional(),
  /** Default branch */
  defaultBranch: z.string().default("main"),
});

export type RepoModel = z.infer<typeof RepoModelSchema>;

/**
 * Organization configuration
 */
export const OrgConfigSchema = z.object({
  /** Organization name */
  name: z.string(),
  /** Organization root path */
  rootPath: z.string(),
  /** GitHub organization owner */
  githubOwner: z.string().optional(),
});

export type OrgConfig = z.infer<typeof OrgConfigSchema>;

/**
 * Label definition (stored in settings.json under `labels`)
 */
export const LabelDefinitionSchema = z.object({
  /** Label name */
  name: z.string(),
  /** Hex color without # (e.g. "ededed") */
  color: z.string().regex(/^[0-9a-fA-F]{6}$/, "Must be 6 hex digits"),
  /** Optional description */
  description: z.string().optional(),
});

export type LabelDefinition = z.infer<typeof LabelDefinitionSchema>;

/**
 * Milestone definition (stored in settings.json under `milestones`)
 */
export const MilestoneDefinitionSchema = z.object({
  /** Milestone title */
  title: z.string(),
  /** Optional description */
  description: z.string().optional(),
  /** Optional due date (ISO date string, e.g. "2026-06-01") */
  dueOn: z.string().optional(),
});

export type MilestoneDefinition = z.infer<typeof MilestoneDefinitionSchema>;

/**
 * Repository settings (from .chimera-lab/settings.json)
 */
export const RepoSettingsSchema = z.object({
  /** Settings schema version */
  version: z.number().int().min(1).optional(),
  /** Template manifest reference */
  template: z.string().optional(),
  /** Validation rules overrides */
  validation: z
    .object({
      /** Rules to disable */
      disabledRules: z.array(z.string()).optional(),
      /** Custom rule configurations */
      ruleConfig: z.record(z.unknown()).optional(),
    })
    .optional(),
  /** Repository-specific metadata */
  metadata: z.record(z.unknown()).optional(),
  /**
   * Label definitions grouped by name (e.g. "default", "app", "infra").
   * Org-level groups are inherited by repos; repos may override entries or add groups.
   */
  labels: z.record(z.array(LabelDefinitionSchema)).optional(),
  /**
   * Milestone definitions grouped by name (e.g. "default").
   * Org-level groups are inherited by repos; repos may override entries or add groups.
   */
  milestones: z.record(z.array(MilestoneDefinitionSchema)).optional(),
  /**
   * LLM settings.
   * headerPrompts maps typed header names to default prompts for `<!-- llm<HeaderName> -->`.
   */
  llm: z
    .object({
      /** Default prompts keyed by typed header name (e.g. "Overview", "Technologies") */
      headerPrompts: z.record(z.string()).optional(),
    })
    .optional(),
  /**
   * Display settings for terminal output customization.
   * colors maps element names to chalk method chains (e.g. "bold.cyan").
   */
  display: z
    .object({
      /** Color overrides keyed by element name (h1, h2, code, directive.cmr, etc.) */
      colors: z.record(z.string()).optional(),
    })
    .optional(),
});

export type RepoSettings = z.infer<typeof RepoSettingsSchema>;

/**
 * Repository metadata (from .chimera-lab/meta.json)
 */
export const RepoMetadataSchema = z.object({
  /** Metadata schema version */
  version: z
    .union([
      z.number().int().min(1),
      z.string().regex(/^\d+\.\d+\.\d+$/, "Must be semantic version (e.g. 1.0.0)"),
    ])
    .optional(),
  /** Repository description */
  description: z.string().optional(),
  /** Tags/keywords */
  tags: z.array(z.string()).optional(),
  /** Authors/maintainers */
  authors: z.array(z.string()).optional(),
  /** Creation timestamp */
  createdAt: z.string().optional(),
  /** Last update timestamp */
  updatedAt: z.string().optional(),
  /** Repository configuration — source of truth for template (Python baseline) */
  repo: z
    .object({
      template: z.string().nullable().optional(),
      templateHash: z.string().nullable().optional(),
      name: z.string().optional(),
      type: z.string().optional(),
      /** Project this repo belongs to */
      project: z.string().optional(),
    })
    .passthrough()
    .optional(),
  /** Remote template URL */
  remote_template: z.string().optional(),
}).passthrough();

export type RepoMetadata = z.infer<typeof RepoMetadataSchema>;

/**
 * Template file entry in manifest
 */
export const TemplateFileEntrySchema = z.object({
  /** Source file path relative to template root */
  source: z.string(),
  /** Target file path relative to destination root */
  target: z.string(),
  /** Whether to overwrite existing files */
  overwrite: z.boolean().optional().default(false),
  /** Processing mode: 'copy' (binary) or 'render' (template) */
  mode: z.enum(["copy", "render"]).optional().default("render"),
});

export type TemplateFileEntry = z.infer<typeof TemplateFileEntrySchema>;

/**
 * Template variable definition
 */
export const TemplateVariableSchema = z.object({
  /** Variable name */
  name: z.string(),
  /** Variable description */
  description: z.string().optional(),
  /** Default value */
  default: z.string().optional(),
  /** Whether variable is required */
  required: z.boolean().optional().default(false),
});

export type TemplateVariable = z.infer<typeof TemplateVariableSchema>;

/**
 * Template manifest structure
 */
export const TemplateManifestSchema = z.object({
  /** Template name */
  name: z.string(),
  /** Template version */
  version: z.string(),
  /** Description */
  description: z.string().optional(),
  /** Files included in template (simple paths or file entries) */
  files: z.array(z.union([z.string(), TemplateFileEntrySchema])).optional(),
  /** Template variables */
  variables: z.array(TemplateVariableSchema).optional(),
  /** Validation rules configuration */
  validation: z.record(z.unknown()).optional(),
  /** Submodule configuration */
  submodules: z.array(z.string()).optional(),
});

export type TemplateManifest = z.infer<typeof TemplateManifestSchema>;

/**
 * Result of a single repair-origin checkpoint
 */
export const RepairOriginCheckpointSchema = z.object({
  /** Unique checkpoint identifier */
  id: z.string(),
  /** Human-readable label */
  label: z.string(),
  /** Execution status */
  status: z.enum(["pending", "running", "done", "failed", "skipped"]),
  /** Error message if status is 'failed' */
  error: z.string().optional(),
});

export type RepairOriginCheckpoint = z.infer<typeof RepairOriginCheckpointSchema>;

/**
 * Result of the repair-origin preflight checks
 */
export const RepairOriginPreflightResultSchema = z.object({
  /** Whether the working tree is clean (no uncommitted changes) */
  workingTreeClean: z.boolean(),
  /** Whether the GitHub remote is reachable */
  remoteReachable: z.boolean(),
  /** Whether the GitHub repo currently lacks a template_repository link */
  githubTemplateMissing: z.boolean(),
  /** Detected owner from remote URL */
  owner: z.string().nullable(),
  /** Canonical repository name (from remote) */
  repoName: z.string().nullable(),
  /** Resolved template name (from .chimera-lab settings or suffix) */
  templateName: z.string().nullable(),
  /** List of human-readable issues that would block execution */
  issues: z.array(z.string()),
  /** Whether all checks passed and execution can proceed */
  canProceed: z.boolean(),
});

export type RepairOriginPreflightResult = z.infer<typeof RepairOriginPreflightResultSchema>;

/**
 * Overall result of the repair-origin operation
 */
export const RepairOriginResultSchema = z.object({
  /** Whether the full operation succeeded */
  success: z.boolean(),
  /** Executed checkpoints with their statuses */
  checkpoints: z.array(RepairOriginCheckpointSchema),
  /** Path to the local mirror backup */
  backupMirrorPath: z.string().nullable(),
  /** Path to the git bundle backup */
  backupBundlePath: z.string().nullable(),
  /** Name the old remote repo was archived as */
  archivedRepoName: z.string().nullable(),
  /** Name of the newly created repo */
  newRepoName: z.string().nullable(),
  /** New remote URL to use */
  newRemoteUrl: z.string().nullable(),
  /** Error message if success is false */
  error: z.string().optional(),
});

export type RepairOriginResult = z.infer<typeof RepairOriginResultSchema>;
