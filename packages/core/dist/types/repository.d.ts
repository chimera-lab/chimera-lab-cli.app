/**
 * Repository and organization types
 */
import { z } from "zod";
export declare const RepoSuffixSchema: z.ZodEnum<[string, ...string[]]>;
export type RepoSuffix = z.infer<typeof RepoSuffixSchema>;
/**
 * Suffix descriptions for documentation.
 * Derived from REPO_TYPE_REGISTRY.
 */
export declare const SUFFIX_DESCRIPTIONS: Record<string, string>;
/**
 * Repository model
 */
export declare const RepoModelSchema: z.ZodObject<{
    /** Repository name (e.g., "chimera-lab-cli.app") */
    name: z.ZodString;
    /** Full path on filesystem */
    path: z.ZodString;
    /** Repository suffix type */
    suffix: z.ZodOptional<z.ZodEnum<[string, ...string[]]>>;
    /** Template type this repo uses */
    template: z.ZodOptional<z.ZodString>;
    /** Hierarchy level (0 = root) */
    level: z.ZodDefault<z.ZodNumber>;
    /** Whether this is a planned/placeholder repo */
    isPlanned: z.ZodDefault<z.ZodBoolean>;
    /** Whether this is a template repository */
    isTemplate: z.ZodDefault<z.ZodBoolean>;
    /** Remote URL */
    remoteUrl: z.ZodOptional<z.ZodString>;
    /** Default branch */
    defaultBranch: z.ZodDefault<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    level: number;
    path: string;
    name: string;
    isPlanned: boolean;
    isTemplate: boolean;
    defaultBranch: string;
    template?: string | undefined;
    suffix?: string | undefined;
    remoteUrl?: string | undefined;
}, {
    path: string;
    name: string;
    level?: number | undefined;
    template?: string | undefined;
    suffix?: string | undefined;
    isPlanned?: boolean | undefined;
    isTemplate?: boolean | undefined;
    remoteUrl?: string | undefined;
    defaultBranch?: string | undefined;
}>;
export type RepoModel = z.infer<typeof RepoModelSchema>;
/**
 * Organization configuration
 */
export declare const OrgConfigSchema: z.ZodObject<{
    /** Organization name */
    name: z.ZodString;
    /** Organization root path */
    rootPath: z.ZodString;
    /** GitHub organization owner */
    githubOwner: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    name: string;
    rootPath: string;
    githubOwner?: string | undefined;
}, {
    name: string;
    rootPath: string;
    githubOwner?: string | undefined;
}>;
export type OrgConfig = z.infer<typeof OrgConfigSchema>;
/**
 * Label definition (stored in settings.json under `labels`)
 */
export declare const LabelDefinitionSchema: z.ZodObject<{
    /** Label name */
    name: z.ZodString;
    /** Hex color without # (e.g. "ededed") */
    color: z.ZodString;
    /** Optional description */
    description: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    name: string;
    color: string;
    description?: string | undefined;
}, {
    name: string;
    color: string;
    description?: string | undefined;
}>;
export type LabelDefinition = z.infer<typeof LabelDefinitionSchema>;
/**
 * Milestone definition (stored in settings.json under `milestones`)
 */
export declare const MilestoneDefinitionSchema: z.ZodObject<{
    /** Milestone title */
    title: z.ZodString;
    /** Optional description */
    description: z.ZodOptional<z.ZodString>;
    /** Optional due date (ISO date string, e.g. "2026-06-01") */
    dueOn: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    title: string;
    description?: string | undefined;
    dueOn?: string | undefined;
}, {
    title: string;
    description?: string | undefined;
    dueOn?: string | undefined;
}>;
export type MilestoneDefinition = z.infer<typeof MilestoneDefinitionSchema>;
/**
 * Repository metadata (from .chimera-lab/meta.json)
 */
export declare const RepoMetadataSchema: z.ZodObject<{
    /** Metadata schema version */
    version: z.ZodOptional<z.ZodUnion<[z.ZodNumber, z.ZodString]>>;
    /** Repository description */
    description: z.ZodOptional<z.ZodString>;
    /** Tags/keywords */
    tags: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Authors/maintainers */
    authors: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Creation timestamp */
    createdAt: z.ZodOptional<z.ZodString>;
    /** Last update timestamp */
    updatedAt: z.ZodOptional<z.ZodString>;
    /** Repository configuration */
    repo: z.ZodOptional<z.ZodObject<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>>;
}, "passthrough", z.ZodTypeAny, z.objectOutputType<{
    /** Metadata schema version */
    version: z.ZodOptional<z.ZodUnion<[z.ZodNumber, z.ZodString]>>;
    /** Repository description */
    description: z.ZodOptional<z.ZodString>;
    /** Tags/keywords */
    tags: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Authors/maintainers */
    authors: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Creation timestamp */
    createdAt: z.ZodOptional<z.ZodString>;
    /** Last update timestamp */
    updatedAt: z.ZodOptional<z.ZodString>;
    /** Repository configuration */
    repo: z.ZodOptional<z.ZodObject<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>>;
}, z.ZodTypeAny, "passthrough">, z.objectInputType<{
    /** Metadata schema version */
    version: z.ZodOptional<z.ZodUnion<[z.ZodNumber, z.ZodString]>>;
    /** Repository description */
    description: z.ZodOptional<z.ZodString>;
    /** Tags/keywords */
    tags: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Authors/maintainers */
    authors: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Creation timestamp */
    createdAt: z.ZodOptional<z.ZodString>;
    /** Last update timestamp */
    updatedAt: z.ZodOptional<z.ZodString>;
    /** Repository configuration */
    repo: z.ZodOptional<z.ZodObject<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, "passthrough", z.ZodTypeAny, z.objectOutputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">, z.objectInputType<{
        template: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        templateHash: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodString>;
        type: z.ZodOptional<z.ZodString>;
        /** Project this repo belongs to */
        project: z.ZodOptional<z.ZodString>;
    }, z.ZodTypeAny, "passthrough">>>;
}, z.ZodTypeAny, "passthrough">>;
export type RepoMetadata = z.infer<typeof RepoMetadataSchema>;
/**
 * Template file entry in manifest
 */
export declare const TemplateFileEntrySchema: z.ZodObject<{
    /** Source file path relative to template root */
    source: z.ZodString;
    /** Target file path relative to destination root */
    target: z.ZodString;
    /** Whether to overwrite existing files */
    overwrite: z.ZodDefault<z.ZodOptional<z.ZodBoolean>>;
    /** Processing mode: 'copy' (binary) or 'render' (template) */
    mode: z.ZodDefault<z.ZodOptional<z.ZodEnum<["copy", "render"]>>>;
}, "strip", z.ZodTypeAny, {
    source: string;
    target: string;
    overwrite: boolean;
    mode: "copy" | "render";
}, {
    source: string;
    target: string;
    overwrite?: boolean | undefined;
    mode?: "copy" | "render" | undefined;
}>;
export type TemplateFileEntry = z.infer<typeof TemplateFileEntrySchema>;
/**
 * Template manifest structure
 */
export declare const TemplateManifestSchema: z.ZodObject<{
    /** Template name */
    name: z.ZodString;
    /** Template version */
    version: z.ZodString;
    /** Description */
    description: z.ZodOptional<z.ZodString>;
    /** Files included in template (simple paths or file entries) */
    files: z.ZodOptional<z.ZodArray<z.ZodUnion<[z.ZodString, z.ZodObject<{
        /** Source file path relative to template root */
        source: z.ZodString;
        /** Target file path relative to destination root */
        target: z.ZodString;
        /** Whether to overwrite existing files */
        overwrite: z.ZodDefault<z.ZodOptional<z.ZodBoolean>>;
        /** Processing mode: 'copy' (binary) or 'render' (template) */
        mode: z.ZodDefault<z.ZodOptional<z.ZodEnum<["copy", "render"]>>>;
    }, "strip", z.ZodTypeAny, {
        source: string;
        target: string;
        overwrite: boolean;
        mode: "copy" | "render";
    }, {
        source: string;
        target: string;
        overwrite?: boolean | undefined;
        mode?: "copy" | "render" | undefined;
    }>]>, "many">>;
    /** Validation rules configuration */
    validation: z.ZodOptional<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    /** Submodule configuration */
    submodules: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    name: string;
    version: string;
    validation?: Record<string, unknown> | undefined;
    description?: string | undefined;
    submodules?: string[] | undefined;
    files?: (string | {
        source: string;
        target: string;
        overwrite: boolean;
        mode: "copy" | "render";
    })[] | undefined;
}, {
    name: string;
    version: string;
    validation?: Record<string, unknown> | undefined;
    description?: string | undefined;
    submodules?: string[] | undefined;
    files?: (string | {
        source: string;
        target: string;
        overwrite?: boolean | undefined;
        mode?: "copy" | "render" | undefined;
    })[] | undefined;
}>;
export type TemplateManifest = z.infer<typeof TemplateManifestSchema>;
/**
 * Result of a single repair-origin checkpoint
 */
export declare const RepairOriginCheckpointSchema: z.ZodObject<{
    /** Unique checkpoint identifier */
    id: z.ZodString;
    /** Human-readable label */
    label: z.ZodString;
    /** Execution status */
    status: z.ZodEnum<["pending", "running", "done", "failed", "skipped"]>;
    /** Error message if status is 'failed' */
    error: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    status: "pending" | "running" | "done" | "failed" | "skipped";
    id: string;
    label: string;
    error?: string | undefined;
}, {
    status: "pending" | "running" | "done" | "failed" | "skipped";
    id: string;
    label: string;
    error?: string | undefined;
}>;
export type RepairOriginCheckpoint = z.infer<typeof RepairOriginCheckpointSchema>;
/**
 * Result of the repair-origin preflight checks
 */
export declare const RepairOriginPreflightResultSchema: z.ZodObject<{
    /** Whether the working tree is clean (no uncommitted changes) */
    workingTreeClean: z.ZodBoolean;
    /** Whether the GitHub remote is reachable */
    remoteReachable: z.ZodBoolean;
    /** Whether the GitHub repo currently lacks a template_repository link */
    githubTemplateMissing: z.ZodBoolean;
    /** Detected owner from remote URL */
    owner: z.ZodNullable<z.ZodString>;
    /** Canonical repository name (from remote) */
    repoName: z.ZodNullable<z.ZodString>;
    /** Resolved template name (from .chimera-lab settings or suffix) */
    templateName: z.ZodNullable<z.ZodString>;
    /** List of human-readable issues that would block execution */
    issues: z.ZodArray<z.ZodString, "many">;
    /** Whether all checks passed and execution can proceed */
    canProceed: z.ZodBoolean;
}, "strip", z.ZodTypeAny, {
    issues: string[];
    workingTreeClean: boolean;
    remoteReachable: boolean;
    githubTemplateMissing: boolean;
    owner: string | null;
    repoName: string | null;
    templateName: string | null;
    canProceed: boolean;
}, {
    issues: string[];
    workingTreeClean: boolean;
    remoteReachable: boolean;
    githubTemplateMissing: boolean;
    owner: string | null;
    repoName: string | null;
    templateName: string | null;
    canProceed: boolean;
}>;
export type RepairOriginPreflightResult = z.infer<typeof RepairOriginPreflightResultSchema>;
/**
 * Overall result of the repair-origin operation
 */
export declare const RepairOriginResultSchema: z.ZodObject<{
    /** Whether the full operation succeeded */
    success: z.ZodBoolean;
    /** Executed checkpoints with their statuses */
    checkpoints: z.ZodArray<z.ZodObject<{
        /** Unique checkpoint identifier */
        id: z.ZodString;
        /** Human-readable label */
        label: z.ZodString;
        /** Execution status */
        status: z.ZodEnum<["pending", "running", "done", "failed", "skipped"]>;
        /** Error message if status is 'failed' */
        error: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        status: "pending" | "running" | "done" | "failed" | "skipped";
        id: string;
        label: string;
        error?: string | undefined;
    }, {
        status: "pending" | "running" | "done" | "failed" | "skipped";
        id: string;
        label: string;
        error?: string | undefined;
    }>, "many">;
    /** Path to the local mirror backup */
    backupMirrorPath: z.ZodNullable<z.ZodString>;
    /** Path to the git bundle backup */
    backupBundlePath: z.ZodNullable<z.ZodString>;
    /** Name the old remote repo was archived as */
    archivedRepoName: z.ZodNullable<z.ZodString>;
    /** Name of the newly created repo */
    newRepoName: z.ZodNullable<z.ZodString>;
    /** New remote URL to use */
    newRemoteUrl: z.ZodNullable<z.ZodString>;
    /** Error message if success is false */
    error: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    success: boolean;
    checkpoints: {
        status: "pending" | "running" | "done" | "failed" | "skipped";
        id: string;
        label: string;
        error?: string | undefined;
    }[];
    backupMirrorPath: string | null;
    backupBundlePath: string | null;
    archivedRepoName: string | null;
    newRepoName: string | null;
    newRemoteUrl: string | null;
    error?: string | undefined;
}, {
    success: boolean;
    checkpoints: {
        status: "pending" | "running" | "done" | "failed" | "skipped";
        id: string;
        label: string;
        error?: string | undefined;
    }[];
    backupMirrorPath: string | null;
    backupBundlePath: string | null;
    archivedRepoName: string | null;
    newRepoName: string | null;
    newRemoteUrl: string | null;
    error?: string | undefined;
}>;
export type RepairOriginResult = z.infer<typeof RepairOriginResultSchema>;
//# sourceMappingURL=repository.d.ts.map