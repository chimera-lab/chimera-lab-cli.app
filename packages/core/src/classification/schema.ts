/**
 * Classification schemas and types.
 *
 * Pure Zod definitions shared by org/repo config.json (`classification` field),
 * built-in schemes (`chimera-lab`, `cdd`, `lcc`, `cdu`), cascade resolution,
 * alias resolution, and pivot migration.
 *
 * Aliases attach exclusively to topic/class nodes — never to scheme IDs.
 */

import { z } from "zod";

/**
 * Built-in classification scheme identifiers.
 */
export const BUILTIN_SCHEME_IDS = ["chimera-lab", "cdd", "lcc", "cdu"] as const;

export const BuiltinSchemeIdSchema = z.enum(BUILTIN_SCHEME_IDS);
export type BuiltinSchemeId = z.infer<typeof BuiltinSchemeIdSchema>;

/**
 * Scheme identifier (built-in ID or custom non-empty string).
 * Scheme IDs are matched literally and never have aliases.
 */
export const ClassificationSchemeIdSchema = z.string().min(1);
export type ClassificationSchemeId = z.infer<typeof ClassificationSchemeIdSchema>;

/**
 * A facet represents a cross-cutting view/metadata dimension.
 * Facets are views, never folders in the repository hierarchy.
 */
export const ClassificationFacetSchema = z
  .object({
    /** Stable facet identifier (e.g., "domain", "audience") */
    id: z.string().min(1),
    /** English human-readable label */
    label: z.string().min(1),
    /** Optional English description */
    description: z.string().optional(),
    /** Optional allowed values for this facet view */
    values: z.array(z.string().min(1)).optional(),
  })
  .passthrough();

export type ClassificationFacet = z.infer<typeof ClassificationFacetSchema>;

/**
 * A single topic/class node inside a classification scheme.
 * Aliases attach here (never on scheme IDs).
 */
export const ClassificationNodeSchema = z
  .object({
    /** Canonical identifier unique within the scheme */
    id: z.string().min(1),
    /** English label */
    label: z.string().min(1),
    /** Optional classification code (e.g., "7.1", "0", "QA", "510") */
    code: z.string().min(1).optional(),
    /** Folder slug (defaults to id when omitted) */
    slug: z.string().min(1).optional(),
    /** Optional parent node ID within the same scheme */
    parent: z.string().min(1).optional(),
    /** Optional description */
    description: z.string().optional(),
    /**
     * Alternative names/identifiers for this topic/class node only.
     * Scheme IDs never use aliases.
     */
    aliases: z.array(z.string().min(1)).optional(),
    /**
     * Canonical `chimera-lab` node ID(s) this node maps to during pivot conversion.
     * Used when converting from a non-canonical scheme into `chimera-lab` and out.
     */
    canonicalRef: z.union([z.string().min(1), z.array(z.string().min(1))]).optional(),
    /** Whether this node is optional (e.g., `chimera-lab` subtopics 7.1-7.5) */
    optional: z.boolean().optional(),
    /** Whether this node is a support node (code `0`, non-failing during validation) */
    isSupport: z.boolean().optional(),
  })
  .passthrough();

export type ClassificationNode = z.infer<typeof ClassificationNodeSchema>;

/**
 * Complete classification scheme definition.
 * Built-in schemes (`chimera-lab`, `cdd`, `lcc`, `cdu`) and custom schemes
 * all conform to this exact same schema.
 */
export const ClassificationSchemeSchema = z
  .object({
    /** Exact scheme identifier (no aliases allowed for scheme IDs) */
    id: ClassificationSchemeIdSchema,
    /** English human-readable name */
    label: z.string().min(1),
    /** Optional English description */
    description: z.string().optional(),
    /** Whether topic folders in this scheme must include a `{code}_` prefix */
    requireCode: z.boolean(),
    /** Optional code validation regex source string */
    codePattern: z.string().min(1).optional(),
    /** Ordered list of topic/class nodes */
    nodes: z.array(ClassificationNodeSchema),
    /** Optional facet definitions (views, never folders) */
    facets: z.array(ClassificationFacetSchema).optional(),
  })
  .passthrough();

export type ClassificationScheme = z.infer<typeof ClassificationSchemeSchema>;

/**
 * Directional mapping tables, scoped to the scheme that owns each block. Strict, so the
 * pre-release flat shape is rejected instead of being shimmed.
 *
 * - `toCanonical`: source scheme ID -> { source node ID -> chimera-lab node ID(s) }
 * - `fromCanonical`: destination scheme ID -> { chimera-lab node ID -> destination node ID(s) }
 */
const MappingTargetSchema = z.union([z.string().min(1), z.array(z.string().min(1))]);
const SchemeNodeMappingSchema = z.record(MappingTargetSchema);

export const ClassificationMappingsSchema = z
  .object({
    toCanonical: z.record(SchemeNodeMappingSchema).optional(),
    fromCanonical: z.record(SchemeNodeMappingSchema).optional(),
  })
  .strict();

export type ClassificationMappings = z.infer<typeof ClassificationMappingsSchema>;

/**
 * Classification settings stored under `classification` in `config.json`.
 * Merged by nearest-level-wins field-by-field cascade.
 */
export const ClassificationConfigSchema = z
  .object({
    /** Active scheme ID (e.g., "chimera-lab", "cdd", "lcc", "cdu", or custom) */
    scheme: ClassificationSchemeIdSchema.optional(),
    /** Override whether topic folders must include a `{code}_` prefix */
    requireCode: z.boolean().optional(),
    /** Optional facet view names enabled at this level (never folders) */
    facets: z.array(z.string().min(1)).optional(),
    /**
     * Inline custom or overriding scheme definitions keyed by exact scheme ID.
     * No separate pattern file is used.
     */
    schemes: z.record(ClassificationSchemeSchema).optional(),
    /**
     * Additional or overriding node definitions at this config level.
     * Useful for repo-level overrides or node-level aliases.
     */
    nodes: z.array(ClassificationNodeSchema).optional(),
    /**
     * Explicit topic/class alias overrides keyed by alias string -> target node ID.
     * Strictly for topics/classes, never scheme IDs.
     */
    aliases: z.record(z.string().min(1)).optional(),
    /**
     * Directional node mappings for this config level.
     * - `toCanonical`: active-scheme node ID -> chimera-lab node ID(s)
     * - `fromCanonical`: chimera-lab node ID -> active-or-destination scheme node ID(s)
     * Each direction is merged key-by-key (nearest level wins). The flat legacy shape is rejected.
     */
    mappings: ClassificationMappingsSchema.optional(),
  })
  .passthrough();

export type ClassificationConfig = z.infer<typeof ClassificationConfigSchema>;

/**
 * Verification status for a discovered topic folder.
 */
export const TopicVerificationStatusSchema = z.enum(["valid", "unverified", "invalid"]);
export type TopicVerificationStatus = z.infer<typeof TopicVerificationStatusSchema>;

/**
 * Parsed topic folder name components (`{code}_{slug}.topic` or `{slug}.topic`).
 */
export interface ParsedTopicFolderName {
  raw: string;
  isTopic: boolean;
  code?: string;
  slug: string;
}

/**
 * Issue reported during classification validation, cascade resolution, or migration.
 */
export interface ClassificationIssue {
  code:
    | "missing_code"
    | "invalid_code"
    | "invalid_code_pattern"
    | "invalid_config"
    | "invalid_org_path"
    | "ambiguous_code"
    | "ambiguous_alias"
    | "collision"
    | "unknown_scheme"
    | "unknown_topic"
    | "unmapped_source"
    | "unmapped_target"
    | "lossy_pivot"
    | "uninitialized_submodule";
  severity: "error" | "warning" | "info";
  message: string;
  path?: string;
  nodeId?: string;
  candidates?: string[];
}

/**
 * Collision detected deterministically inside a scheme or merged node set.
 */
export interface ClassificationCollision {
  kind: "id" | "code" | "slug" | "alias";
  key: string;
  nodeIds: string[];
}
