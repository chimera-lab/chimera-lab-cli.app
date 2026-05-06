/**
 * Document types for agents, knowledge, prompts, skills, and issue templates
 */
import { z } from "zod";
/**
 * Document types supported by the system
 */
export declare const DocumentTypeSchema: z.ZodEnum<["agent", "knowledge", "prompt", "skill", "issue_template"]>;
export type DocumentType = z.infer<typeof DocumentTypeSchema>;
/**
 * Base document structure with frontmatter
 */
export declare const BaseDocumentSchema: z.ZodObject<{
    /** Document type */
    type: z.ZodEnum<["agent", "knowledge", "prompt", "skill", "issue_template"]>;
    /** File path (relative to repo root) */
    path: z.ZodString;
    /** Frontmatter metadata */
    frontmatter: z.ZodObject<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>;
    /** Document content (after frontmatter) */
    content: z.ZodString;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "agent" | "knowledge" | "prompt" | "skill" | "issue_template";
    content: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
}, {
    path: string;
    type: "agent" | "knowledge" | "prompt" | "skill" | "issue_template";
    content: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
}>;
export type BaseDocument = z.infer<typeof BaseDocumentSchema>;
/**
 * Agent document (.github/agents/*.agent.md)
 */
export declare const AgentDocumentSchema: z.ZodObject<{
    path: z.ZodString;
    frontmatter: z.ZodObject<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>;
    content: z.ZodString;
} & {
    type: z.ZodLiteral<"agent">;
    name: z.ZodString;
    description: z.ZodOptional<z.ZodString>;
    config: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "agent";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
    config?: Record<string, unknown> | undefined;
}, {
    path: string;
    type: "agent";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
    config?: Record<string, unknown> | undefined;
}>;
export type AgentDocument = z.infer<typeof AgentDocumentSchema>;
/**
 * Knowledge document (docs/knowledge/*.knowledge.md)
 */
export declare const KnowledgeDocumentSchema: z.ZodObject<{
    path: z.ZodString;
    frontmatter: z.ZodObject<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>;
    content: z.ZodString;
} & {
    type: z.ZodLiteral<"knowledge">;
    name: z.ZodString;
    description: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "knowledge";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
}, {
    path: string;
    type: "knowledge";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
}>;
export type KnowledgeDocument = z.infer<typeof KnowledgeDocumentSchema>;
/**
 * Prompt document (.github/prompts/*.prompt.md)
 */
export declare const PromptDocumentSchema: z.ZodObject<{
    path: z.ZodString;
    frontmatter: z.ZodObject<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>;
    content: z.ZodString;
} & {
    type: z.ZodLiteral<"prompt">;
    name: z.ZodString;
    description: z.ZodOptional<z.ZodString>;
    agent: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "prompt";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
    agent?: string | undefined;
}, {
    path: string;
    type: "prompt";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    description?: string | undefined;
    agent?: string | undefined;
}>;
export type PromptDocument = z.infer<typeof PromptDocumentSchema>;
/**
 * Skill document (.github/skills/{name}/SKILL.md)
 */
export declare const SkillDocumentSchema: z.ZodObject<{
    path: z.ZodString;
    frontmatter: z.ZodObject<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        name: z.ZodOptional<z.ZodString>;
        description: z.ZodOptional<z.ZodString>;
        agent: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>;
    content: z.ZodString;
} & {
    type: z.ZodLiteral<"skill">;
    name: z.ZodString;
    description: z.ZodOptional<z.ZodString>;
    folderPath: z.ZodString;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "skill";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    folderPath: string;
    description?: string | undefined;
}, {
    path: string;
    type: "skill";
    content: string;
    name: string;
    frontmatter: {
        name?: string | undefined;
        description?: string | undefined;
        agent?: string | undefined;
    } & {
        [k: string]: unknown;
    };
    folderPath: string;
    description?: string | undefined;
}>;
export type SkillDocument = z.infer<typeof SkillDocumentSchema>;
/**
 * Issue template choice (for config.yml)
 */
export declare const IssueTemplateChoiceSchema: z.ZodObject<{
    /** Template name */
    name: z.ZodString;
    /** Description */
    description: z.ZodOptional<z.ZodString>;
    /** Form body elements */
    body: z.ZodOptional<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    /** Labels to apply */
    labels: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    name: string;
    description?: string | undefined;
    body?: Record<string, unknown>[] | undefined;
    labels?: string[] | undefined;
}, {
    name: string;
    description?: string | undefined;
    body?: Record<string, unknown>[] | undefined;
    labels?: string[] | undefined;
}>;
export type IssueTemplateChoice = z.infer<typeof IssueTemplateChoiceSchema>;
/**
 * Issue template document (.github/ISSUE_TEMPLATE/*.yml)
 */
export declare const IssueTemplateDocumentSchema: z.ZodObject<{
    type: z.ZodLiteral<"issue_template">;
    /** Template path */
    path: z.ZodString;
    /** Template name */
    name: z.ZodString;
    /** Template description */
    description: z.ZodOptional<z.ZodString>;
    /** Labels to apply */
    labels: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Form body */
    body: z.ZodOptional<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
}, "strip", z.ZodTypeAny, {
    path: string;
    type: "issue_template";
    name: string;
    description?: string | undefined;
    body?: Record<string, unknown>[] | undefined;
    labels?: string[] | undefined;
}, {
    path: string;
    type: "issue_template";
    name: string;
    description?: string | undefined;
    body?: Record<string, unknown>[] | undefined;
    labels?: string[] | undefined;
}>;
export type IssueTemplateDocument = z.infer<typeof IssueTemplateDocumentSchema>;
/**
 * Union of all document types
 */
export type Document = AgentDocument | KnowledgeDocument | PromptDocument | SkillDocument | IssueTemplateDocument;
//# sourceMappingURL=documents.d.ts.map