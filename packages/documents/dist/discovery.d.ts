/**
 * Document Discovery
 *
 * Discover documents by type across a repository.
 * All discovery functions exclude submodule paths by default.
 */
import type { AgentDocument, KnowledgeDocument, PromptDocument, SkillDocument, IssueTemplateDocument, DocumentType, Document } from "@chimera-lab/core";
/**
 * Default ignore patterns for document discovery
 */
export declare const DEFAULT_IGNORE_PATTERNS: string[];
/**
 * Discovery options
 */
export interface DiscoveryOptions {
    /** Additional patterns to ignore (e.g., submodule paths) */
    ignore?: string[];
}
/**
 * Discover all agent documents in a repository
 */
export declare function discoverAgents(repoRoot: string, options?: DiscoveryOptions): AgentDocument[];
/**
 * Discover all knowledge documents in a repository
 */
export declare function discoverKnowledge(repoRoot: string, options?: DiscoveryOptions): KnowledgeDocument[];
/**
 * Discover all prompt documents in a repository
 */
export declare function discoverPrompts(repoRoot: string, options?: DiscoveryOptions): PromptDocument[];
/**
 * Discover all skill documents in a repository
 */
export declare function discoverSkills(repoRoot: string, options?: DiscoveryOptions): SkillDocument[];
/**
 * Discover all issue templates in a repository
 */
export declare function discoverIssueTemplates(repoRoot: string, options?: DiscoveryOptions): IssueTemplateDocument[];
/**
 * Discover all documents of a specific type
 */
export declare function discoverByType(repoRoot: string, type: DocumentType, options?: DiscoveryOptions): Document[];
/**
 * Discover all documents in a repository
 */
export declare function discoverAll(repoRoot: string, options?: DiscoveryOptions): {
    agents: AgentDocument[];
    knowledge: KnowledgeDocument[];
    prompts: PromptDocument[];
    skills: SkillDocument[];
    issueTemplates: IssueTemplateDocument[];
};
/**
 * Get document counts by type
 */
export declare function getDocumentCounts(repoRoot: string, options?: DiscoveryOptions): Record<DocumentType, number>;
//# sourceMappingURL=discovery.d.ts.map