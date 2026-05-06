/**
 * GitHub API types for issues, milestones, and labels
 */
import { z } from "zod";
/**
 * Issue state
 */
export declare const IssueStateSchema: z.ZodEnum<["open", "closed"]>;
export type IssueState = z.infer<typeof IssueStateSchema>;
/**
 * GitHub label
 */
export declare const LabelSchema: z.ZodObject<{
    /** Label name */
    name: z.ZodString;
    /** Hex color (without #) */
    color: z.ZodOptional<z.ZodString>;
    /** Label description */
    description: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    name: string;
    description?: string | undefined;
    color?: string | undefined;
}, {
    name: string;
    description?: string | undefined;
    color?: string | undefined;
}>;
export type Label = z.infer<typeof LabelSchema>;
/**
 * GitHub milestone
 */
export declare const MilestoneSchema: z.ZodObject<{
    /** Milestone number */
    number: z.ZodOptional<z.ZodNumber>;
    /** Milestone title */
    title: z.ZodString;
    /** Description */
    description: z.ZodOptional<z.ZodString>;
    /** State */
    state: z.ZodOptional<z.ZodEnum<["open", "closed"]>>;
    /** Due date (ISO 8601) */
    dueOn: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    title: string;
    number?: number | undefined;
    description?: string | undefined;
    dueOn?: string | undefined;
    state?: "open" | "closed" | undefined;
}, {
    title: string;
    number?: number | undefined;
    description?: string | undefined;
    dueOn?: string | undefined;
    state?: "open" | "closed" | undefined;
}>;
export type Milestone = z.infer<typeof MilestoneSchema>;
/**
 * GitHub issue
 */
export declare const IssueModelSchema: z.ZodObject<{
    /** Issue number */
    number: z.ZodOptional<z.ZodNumber>;
    /** Issue title */
    title: z.ZodString;
    /** Issue body/description */
    body: z.ZodOptional<z.ZodString>;
    /** Issue state */
    state: z.ZodOptional<z.ZodEnum<["open", "closed"]>>;
    /** Labels */
    labels: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    /** Milestone title */
    milestone: z.ZodOptional<z.ZodString>;
    /** Assignees */
    assignees: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Estimated hours (from local definition) */
    estimateHours: z.ZodOptional<z.ZodNumber>;
}, "strip", z.ZodTypeAny, {
    title: string;
    labels: string[];
    number?: number | undefined;
    state?: "open" | "closed" | undefined;
    body?: string | undefined;
    milestone?: string | undefined;
    assignees?: string[] | undefined;
    estimateHours?: number | undefined;
}, {
    title: string;
    number?: number | undefined;
    state?: "open" | "closed" | undefined;
    body?: string | undefined;
    labels?: string[] | undefined;
    milestone?: string | undefined;
    assignees?: string[] | undefined;
    estimateHours?: number | undefined;
}>;
export type IssueModel = z.infer<typeof IssueModelSchema>;
/**
 * Local issue definition (from .chimera-lab/meta.json repo.issues)
 */
export declare const LocalIssueSchema: z.ZodObject<{
    /** Local issue ID */
    id: z.ZodString;
    /** Issue title */
    title: z.ZodString;
    /** Issue body */
    body: z.ZodOptional<z.ZodString>;
    /** Labels */
    labels: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    /** Milestone reference */
    milestone: z.ZodOptional<z.ZodString>;
    /** Estimated hours */
    estimateHours: z.ZodOptional<z.ZodNumber>;
    /** GitHub issue number (if synced) */
    githubNumber: z.ZodOptional<z.ZodNumber>;
}, "strip", z.ZodTypeAny, {
    title: string;
    id: string;
    labels: string[];
    body?: string | undefined;
    milestone?: string | undefined;
    estimateHours?: number | undefined;
    githubNumber?: number | undefined;
}, {
    title: string;
    id: string;
    body?: string | undefined;
    labels?: string[] | undefined;
    milestone?: string | undefined;
    estimateHours?: number | undefined;
    githubNumber?: number | undefined;
}>;
export type LocalIssue = z.infer<typeof LocalIssueSchema>;
/**
 * Collection of local issues
 */
export declare const IssueCollectionSchema: z.ZodObject<{
    /** Issues array */
    issues: z.ZodArray<z.ZodObject<{
        /** Local issue ID */
        id: z.ZodString;
        /** Issue title */
        title: z.ZodString;
        /** Issue body */
        body: z.ZodOptional<z.ZodString>;
        /** Labels */
        labels: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
        /** Milestone reference */
        milestone: z.ZodOptional<z.ZodString>;
        /** Estimated hours */
        estimateHours: z.ZodOptional<z.ZodNumber>;
        /** GitHub issue number (if synced) */
        githubNumber: z.ZodOptional<z.ZodNumber>;
    }, "strip", z.ZodTypeAny, {
        title: string;
        id: string;
        labels: string[];
        body?: string | undefined;
        milestone?: string | undefined;
        estimateHours?: number | undefined;
        githubNumber?: number | undefined;
    }, {
        title: string;
        id: string;
        body?: string | undefined;
        labels?: string[] | undefined;
        milestone?: string | undefined;
        estimateHours?: number | undefined;
        githubNumber?: number | undefined;
    }>, "many">;
    /** Last sync timestamp */
    lastSync: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    issues: {
        title: string;
        id: string;
        labels: string[];
        body?: string | undefined;
        milestone?: string | undefined;
        estimateHours?: number | undefined;
        githubNumber?: number | undefined;
    }[];
    lastSync?: string | undefined;
}, {
    issues: {
        title: string;
        id: string;
        body?: string | undefined;
        labels?: string[] | undefined;
        milestone?: string | undefined;
        estimateHours?: number | undefined;
        githubNumber?: number | undefined;
    }[];
    lastSync?: string | undefined;
}>;
export type IssueCollection = z.infer<typeof IssueCollectionSchema>;
//# sourceMappingURL=github.d.ts.map