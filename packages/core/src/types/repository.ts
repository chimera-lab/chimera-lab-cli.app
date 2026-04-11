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
]);

export type RepoSuffix = z.infer<typeof RepoSuffixSchema>;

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
  /** Default template for new repos */
  defaultTemplate: z.string().optional(),
});

export type OrgConfig = z.infer<typeof OrgConfigSchema>;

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
});

export type RepoSettings = z.infer<typeof RepoSettingsSchema>;

/**
 * Repository metadata (from .chimera-lab/meta.json)
 */
export const RepoMetadataSchema = z.object({
  /** Metadata schema version */
  version: z.number().int().min(1).optional(),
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
});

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
