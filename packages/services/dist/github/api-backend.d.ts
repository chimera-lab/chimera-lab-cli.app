/**
 * GitHub API Backend
 *
 * Uses REST API with token for GitHub operations.
 */
import { type IssueModel, type Milestone, type Label } from "@chimera-lab/core";
import type { GitHubBackend, IssueListOptions, IssueCreateOptions, IssueUpdateOptions } from "./backend.js";
/**
 * GitHub API Backend
 */
export declare class GitHubAPIBackend implements GitHubBackend {
    readonly name = "api";
    private readonly token;
    private readonly owner;
    private readonly repo;
    private readonly baseUrl;
    constructor(token: string, owner: string, repo: string);
    isAvailable(): Promise<boolean>;
    listIssues(options?: IssueListOptions): Promise<IssueModel[]>;
    getIssue(number: number): Promise<IssueModel | null>;
    createIssue(options: IssueCreateOptions): Promise<IssueModel>;
    updateIssue(number: number, updates: IssueUpdateOptions): Promise<IssueModel>;
    closeIssue(number: number): Promise<void>;
    listLabels(): Promise<Label[]>;
    createLabel(label: Label): Promise<Label>;
    deleteLabel(name: string): Promise<void>;
    updateLabel(name: string, updates: {
        name?: string;
        color?: string;
        description?: string;
    }): Promise<Label>;
    listMilestones(state?: "open" | "closed"): Promise<Milestone[]>;
    createMilestone(milestone: Milestone): Promise<Milestone>;
    closeMilestone(number: number): Promise<void>;
    updateMilestone(id: number, updates: {
        title?: string;
        description?: string;
        dueOn?: string | null;
        state?: "open" | "closed";
    }): Promise<Milestone>;
    /**
     * Make authenticated request
     */
    private request;
    /**
     * Parse issue from API response
     */
    private parseIssue;
}
//# sourceMappingURL=api-backend.d.ts.map