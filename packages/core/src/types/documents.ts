/**
 * Document types for agents, knowledge, prompts, skills, and issue templates
 */

import { z } from "zod";
import { FrontmatterSchema } from "./markdown.js";

/**
 * Document types supported by the system
 */
export const DocumentTypeSchema = z.enum([
  "agent",
  "knowledge",
  "prompt",
  "skill",
  "issue_template",
]);

export type DocumentType = z.infer<typeof DocumentTypeSchema>;

/**
 * Base document structure with frontmatter
 */
export const BaseDocumentSchema = z.object({
  /** Document type */
  type: DocumentTypeSchema,
  /** File path (relative to repo root) */
  path: z.string(),
  /** Frontmatter metadata */
  frontmatter: FrontmatterSchema,
  /** Document content (after frontmatter) */
  content: z.string(),
});

export type BaseDocument = z.infer<typeof BaseDocumentSchema>;

/**
 * Agent document (.github/agents/*.agent.md)
 */
export const AgentDocumentSchema = BaseDocumentSchema.extend({
  type: z.literal("agent"),
  /** Agent name (from frontmatter or filename) */
  name: z.string(),
  /** Agent description */
  description: z.string().optional(),
  /** Agent configuration (embedded JSON) */
  config: z.record(z.unknown()).optional(),
});

export type AgentDocument = z.infer<typeof AgentDocumentSchema>;

/**
 * Knowledge document (docs/knowledge/*.knowledge.md)
 */
export const KnowledgeDocumentSchema = BaseDocumentSchema.extend({
  type: z.literal("knowledge"),
  /** Knowledge topic name */
  name: z.string(),
  /** Description */
  description: z.string().optional(),
});

export type KnowledgeDocument = z.infer<typeof KnowledgeDocumentSchema>;

/**
 * Prompt document (.github/prompts/*.prompt.md)
 */
export const PromptDocumentSchema = BaseDocumentSchema.extend({
  type: z.literal("prompt"),
  /** Prompt name */
  name: z.string(),
  /** Description */
  description: z.string().optional(),
  /** Associated agent */
  agent: z.string().optional(),
});

export type PromptDocument = z.infer<typeof PromptDocumentSchema>;

/**
 * Skill document (.github/skills/{name}/SKILL.md)
 */
export const SkillDocumentSchema = BaseDocumentSchema.extend({
  type: z.literal("skill"),
  /** Skill name (from folder name) */
  name: z.string(),
  /** Description */
  description: z.string().optional(),
  /** Skill folder path */
  folderPath: z.string(),
});

export type SkillDocument = z.infer<typeof SkillDocumentSchema>;

/**
 * Issue template choice (for config.yml)
 */
export const IssueTemplateChoiceSchema = z.object({
  /** Template name */
  name: z.string(),
  /** Description */
  description: z.string().optional(),
  /** Form body elements */
  body: z.array(z.record(z.unknown())).optional(),
  /** Labels to apply */
  labels: z.array(z.string()).optional(),
});

export type IssueTemplateChoice = z.infer<typeof IssueTemplateChoiceSchema>;

/**
 * Issue template document (.github/ISSUE_TEMPLATE/*.yml)
 */
export const IssueTemplateDocumentSchema = z.object({
  type: z.literal("issue_template"),
  /** Template path */
  path: z.string(),
  /** Template name */
  name: z.string(),
  /** Template description */
  description: z.string().optional(),
  /** Labels to apply */
  labels: z.array(z.string()).optional(),
  /** Form body */
  body: z.array(z.record(z.unknown())).optional(),
});

export type IssueTemplateDocument = z.infer<typeof IssueTemplateDocumentSchema>;

/**
 * Union of all document types
 */
export type Document =
  | AgentDocument
  | KnowledgeDocument
  | PromptDocument
  | SkillDocument
  | IssueTemplateDocument;
