/**
 * GitHub API types for issues, milestones, and labels
 */
import { z } from "zod";
/**
 * Issue state
 */
export const IssueStateSchema = z.enum(["open", "closed"]);
/**
 * GitHub label
 */
export const LabelSchema = z.object({
    /** Label name */
    name: z.string(),
    /** Hex color (without #) */
    color: z.string().optional(),
    /** Label description */
    description: z.string().optional(),
});
/**
 * GitHub milestone
 */
export const MilestoneSchema = z.object({
    /** Milestone number */
    number: z.number().int().min(1).optional(),
    /** Milestone title */
    title: z.string(),
    /** Description */
    description: z.string().optional(),
    /** State */
    state: IssueStateSchema.optional(),
    /** Due date (ISO 8601) */
    dueOn: z.string().optional(),
});
/**
 * GitHub issue
 */
export const IssueModelSchema = z.object({
    /** Issue number */
    number: z.number().int().min(1).optional(),
    /** Issue title */
    title: z.string(),
    /** Issue body/description */
    body: z.string().optional(),
    /** Issue state */
    state: IssueStateSchema.optional(),
    /** Labels */
    labels: z.array(z.string()).default([]),
    /** Milestone title */
    milestone: z.string().optional(),
    /** Assignees */
    assignees: z.array(z.string()).optional(),
    /** Estimated hours (from local definition) */
    estimateHours: z.number().optional(),
});
/**
 * Local issue definition (from .chimera-lab/meta.json repo.issues)
 */
export const LocalIssueSchema = z.object({
    /** Local issue ID */
    id: z.string(),
    /** Issue title */
    title: z.string(),
    /** Issue body */
    body: z.string().optional(),
    /** Labels */
    labels: z.array(z.string()).default([]),
    /** Milestone reference */
    milestone: z.string().optional(),
    /** Estimated hours */
    estimateHours: z.number().optional(),
    /** GitHub issue number (if synced) */
    githubNumber: z.number().int().min(1).optional(),
});
/**
 * Collection of local issues
 */
export const IssueCollectionSchema = z.object({
    /** Issues array */
    issues: z.array(LocalIssueSchema),
    /** Last sync timestamp */
    lastSync: z.string().optional(),
});
//# sourceMappingURL=github.js.map