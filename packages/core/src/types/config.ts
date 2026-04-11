/**
 * Configuration types for CLI and validation rules
 */

import { z } from "zod";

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
