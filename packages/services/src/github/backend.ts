/**
 * GitHub Backend Interface
 *
 * Abstract interface for GitHub operations.
 */

import type { IssueModel, Milestone, Label, IssueState } from "@chimera-lab/core";

/**
 * Issue list options
 */
export interface IssueListOptions {
  state?: IssueState;
  labels?: string[];
  milestone?: string;
  limit?: number;
}

/**
 * Issue create options
 */
export interface IssueCreateOptions {
  title: string;
  body?: string;
  labels?: string[];
  milestone?: string;
  assignees?: string[];
}

/**
 * Issue update options
 */
export interface IssueUpdateOptions {
  title?: string;
  body?: string;
  state?: "open" | "closed";
  labels?: string[];
  milestone?: string;
  assignees?: string[];
}

/**
 * GitHub Backend Interface
 */
export interface GitHubBackend {
  /** Backend name */
  readonly name: string;

  /** Check if backend is available */
  isAvailable(): Promise<boolean>;

  // Issues
  listIssues(options?: IssueListOptions): Promise<IssueModel[]>;
  getIssue(number: number): Promise<IssueModel | null>;
  createIssue(options: IssueCreateOptions): Promise<IssueModel>;
  updateIssue(number: number, updates: IssueUpdateOptions): Promise<IssueModel>;
  closeIssue(number: number): Promise<void>;

  // Labels
  listLabels(): Promise<Label[]>;
  createLabel(label: Label): Promise<Label>;
  deleteLabel(name: string): Promise<void>;

  // Milestones
  listMilestones(state?: IssueState): Promise<Milestone[]>;
  createMilestone(milestone: Milestone): Promise<Milestone>;
  closeMilestone(number: number): Promise<void>;
}

/**
 * GitHub backend error
 */
export class GitHubBackendError extends Error {
  constructor(
    message: string,
    public readonly backend: string,
    public readonly statusCode?: number
  ) {
    super(message);
    this.name = "GitHubBackendError";
  }
}
