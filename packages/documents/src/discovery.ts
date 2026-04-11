/**
 * Document Discovery
 *
 * Discover documents by type across a repository.
 */

import { globSync } from "glob";
import { join } from "node:path";
import type {
  AgentDocument,
  KnowledgeDocument,
  PromptDocument,
  SkillDocument,
  IssueTemplateDocument,
  DocumentType,
  Document,
} from "@chimera-lab/core";
import {
  loadAgent,
  AGENT_PATTERN,
  loadKnowledge,
  KNOWLEDGE_PATTERN,
  loadPrompt,
  PROMPT_PATTERN,
  loadSkill,
  SKILL_PATTERN,
  loadIssueTemplate,
  ISSUE_TEMPLATE_PATTERN,
} from "./loaders/index.js";

/**
 * Discover all agent documents in a repository
 */
export function discoverAgents(repoRoot: string): AgentDocument[] {
  const pattern = join(repoRoot, AGENT_PATTERN);
  const files = globSync(pattern);
  return files.map((file) => loadAgent(file));
}

/**
 * Discover all knowledge documents in a repository
 */
export function discoverKnowledge(repoRoot: string): KnowledgeDocument[] {
  const pattern = join(repoRoot, KNOWLEDGE_PATTERN);
  const files = globSync(pattern);
  return files.map((file) => loadKnowledge(file));
}

/**
 * Discover all prompt documents in a repository
 */
export function discoverPrompts(repoRoot: string): PromptDocument[] {
  const pattern = join(repoRoot, PROMPT_PATTERN);
  const files = globSync(pattern);
  return files.map((file) => loadPrompt(file));
}

/**
 * Discover all skill documents in a repository
 */
export function discoverSkills(repoRoot: string): SkillDocument[] {
  const pattern = join(repoRoot, SKILL_PATTERN);
  const files = globSync(pattern);
  return files.map((file) => loadSkill(file));
}

/**
 * Discover all issue templates in a repository
 */
export function discoverIssueTemplates(
  repoRoot: string
): IssueTemplateDocument[] {
  const pattern = join(repoRoot, ISSUE_TEMPLATE_PATTERN);
  const files = globSync(pattern);
  return files.map((file) => loadIssueTemplate(file));
}

/**
 * Discover all documents of a specific type
 */
export function discoverByType(
  repoRoot: string,
  type: DocumentType
): Document[] {
  switch (type) {
    case "agent":
      return discoverAgents(repoRoot);
    case "knowledge":
      return discoverKnowledge(repoRoot);
    case "prompt":
      return discoverPrompts(repoRoot);
    case "skill":
      return discoverSkills(repoRoot);
    case "issue_template":
      return discoverIssueTemplates(repoRoot);
  }
}

/**
 * Discover all documents in a repository
 */
export function discoverAll(repoRoot: string): {
  agents: AgentDocument[];
  knowledge: KnowledgeDocument[];
  prompts: PromptDocument[];
  skills: SkillDocument[];
  issueTemplates: IssueTemplateDocument[];
} {
  return {
    agents: discoverAgents(repoRoot),
    knowledge: discoverKnowledge(repoRoot),
    prompts: discoverPrompts(repoRoot),
    skills: discoverSkills(repoRoot),
    issueTemplates: discoverIssueTemplates(repoRoot),
  };
}

/**
 * Get document counts by type
 */
export function getDocumentCounts(repoRoot: string): Record<DocumentType, number> {
  const all = discoverAll(repoRoot);
  return {
    agent: all.agents.length,
    knowledge: all.knowledge.length,
    prompt: all.prompts.length,
    skill: all.skills.length,
    issue_template: all.issueTemplates.length,
  };
}
