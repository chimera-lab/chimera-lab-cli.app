/**
 * Document Discovery
 *
 * Discover documents by type across a repository.
 * All discovery functions exclude submodule paths by default.
 */
import { globSync } from "glob";
import { join } from "node:path";
import { loadAgent, AGENT_PATTERN, loadKnowledge, KNOWLEDGE_PATTERN, loadPrompt, PROMPT_PATTERN, loadSkill, SKILL_PATTERN, loadIssueTemplate, ISSUE_TEMPLATE_PATTERN, } from "./loaders/index.js";
/**
 * Default ignore patterns for document discovery
 */
export const DEFAULT_IGNORE_PATTERNS = [
    "node_modules/**",
    "dist/**",
    ".git/**",
    "vendor/**",
    "__pycache__/**",
];
/**
 * Discover all agent documents in a repository
 */
export function discoverAgents(repoRoot, options) {
    const pattern = join(repoRoot, AGENT_PATTERN);
    const ignore = [...DEFAULT_IGNORE_PATTERNS, ...(options?.ignore ?? [])];
    const files = globSync(pattern, { ignore });
    return files.map((file) => loadAgent(file));
}
/**
 * Discover all knowledge documents in a repository
 */
export function discoverKnowledge(repoRoot, options) {
    const pattern = join(repoRoot, KNOWLEDGE_PATTERN);
    const ignore = [...DEFAULT_IGNORE_PATTERNS, ...(options?.ignore ?? [])];
    const files = globSync(pattern, { ignore });
    return files.map((file) => loadKnowledge(file));
}
/**
 * Discover all prompt documents in a repository
 */
export function discoverPrompts(repoRoot, options) {
    const pattern = join(repoRoot, PROMPT_PATTERN);
    const ignore = [...DEFAULT_IGNORE_PATTERNS, ...(options?.ignore ?? [])];
    const files = globSync(pattern, { ignore });
    return files.map((file) => loadPrompt(file));
}
/**
 * Discover all skill documents in a repository
 */
export function discoverSkills(repoRoot, options) {
    const pattern = join(repoRoot, SKILL_PATTERN);
    const ignore = [...DEFAULT_IGNORE_PATTERNS, ...(options?.ignore ?? [])];
    const files = globSync(pattern, { ignore });
    return files.map((file) => loadSkill(file));
}
/**
 * Discover all issue templates in a repository
 */
export function discoverIssueTemplates(repoRoot, options) {
    const pattern = join(repoRoot, ISSUE_TEMPLATE_PATTERN);
    const ignore = [...DEFAULT_IGNORE_PATTERNS, ...(options?.ignore ?? [])];
    const files = globSync(pattern, { ignore });
    return files.map((file) => loadIssueTemplate(file));
}
/**
 * Discover all documents of a specific type
 */
export function discoverByType(repoRoot, type, options) {
    switch (type) {
        case "agent":
            return discoverAgents(repoRoot, options);
        case "knowledge":
            return discoverKnowledge(repoRoot, options);
        case "prompt":
            return discoverPrompts(repoRoot, options);
        case "skill":
            return discoverSkills(repoRoot, options);
        case "issue_template":
            return discoverIssueTemplates(repoRoot, options);
    }
}
/**
 * Discover all documents in a repository
 */
export function discoverAll(repoRoot, options) {
    return {
        agents: discoverAgents(repoRoot, options),
        knowledge: discoverKnowledge(repoRoot, options),
        prompts: discoverPrompts(repoRoot, options),
        skills: discoverSkills(repoRoot, options),
        issueTemplates: discoverIssueTemplates(repoRoot, options),
    };
}
/**
 * Get document counts by type
 */
export function getDocumentCounts(repoRoot, options) {
    const all = discoverAll(repoRoot, options);
    return {
        agent: all.agents.length,
        knowledge: all.knowledge.length,
        prompt: all.prompts.length,
        skill: all.skills.length,
        issue_template: all.issueTemplates.length,
    };
}
//# sourceMappingURL=discovery.js.map