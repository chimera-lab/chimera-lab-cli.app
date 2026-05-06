/**
 * GitHub CLI Backend
 *
 * Uses the `gh` CLI for GitHub operations.
 */
import { type IssueModel, type Milestone, type Label } from "@chimera-lab/core";
import type { GitHubBackend, IssueListOptions, IssueCreateOptions, IssueUpdateOptions } from "./backend.js";
/**
 * GitHub CLI Backend
 */
export declare class GitHubCLIBackend implements GitHubBackend {
    readonly name = "cli";
    private readonly repoPath;
    constructor(repoPath: string);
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
     * Run gh command and return stdout
     */
    private runGh;
    /**
     * Parse issue from gh JSON output
     */
    private parseIssue;
}
//# sourceMappingURL=cli-backend.d.ts.map