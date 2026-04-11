/**
 * GitHub API Backend
 *
 * Uses REST API with token for GitHub operations.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { IssueModel, Milestone, Label } from "@chimera-lab/core";
import type {
  GitHubBackend,
  IssueListOptions,
  IssueCreateOptions,
  IssueUpdateOptions,
} from "./backend.js";
import { GitHubBackendError } from "./backend.js";

/**
 * GitHub API Backend
 */
export class GitHubAPIBackend implements GitHubBackend {
  readonly name = "api";

  private readonly token: string;
  private readonly owner: string;
  private readonly repo: string;
  private readonly baseUrl = "https://api.github.com";

  constructor(token: string, owner: string, repo: string) {
    this.token = token;
    this.owner = owner;
    this.repo = repo;
  }

  async isAvailable(): Promise<boolean> {
    try {
      const response = await this.request("GET", "/user");
      return response.ok;
    } catch {
      return false;
    }
  }

  async listIssues(options?: IssueListOptions): Promise<IssueModel[]> {
    const params = new URLSearchParams();
    params.set("per_page", "100");

    if (options?.state) {
      params.set("state", options.state);
    }
    if (options?.labels?.length) {
      params.set("labels", options.labels.join(","));
    }
    if (options?.milestone) {
      params.set("milestone", options.milestone);
    }

    const response = await this.request(
      "GET",
      `/repos/${this.owner}/${this.repo}/issues?${params.toString()}`
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to list issues: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Array<Record<string, unknown>>;

    // Filter out pull requests (GitHub API returns PRs in issues endpoint)
    const issues = data.filter((item) => !item["pull_request"]);

    return issues.map((issue) => this.parseIssue(issue));
  }

  async getIssue(number: number): Promise<IssueModel | null> {
    try {
      const response = await this.request(
        "GET",
        `/repos/${this.owner}/${this.repo}/issues/${number}`
      );

      if (response.status === 404) {
        return null;
      }

      if (!response.ok) {
        throw new GitHubBackendError(
          `Failed to get issue: ${response.statusText}`,
          this.name,
          response.status
        );
      }

      const data = (await response.json()) as Record<string, unknown>;
      return this.parseIssue(data);
    } catch {
      return null;
    }
  }

  async createIssue(options: IssueCreateOptions): Promise<IssueModel> {
    const body = {
      title: options.title,
      body: options.body,
      labels: options.labels,
      milestone: options.milestone,
      assignees: options.assignees,
    };

    const response = await this.request(
      "POST",
      `/repos/${this.owner}/${this.repo}/issues`,
      body
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to create issue: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Record<string, unknown>;
    return this.parseIssue(data);
  }

  async updateIssue(
    number: number,
    updates: IssueUpdateOptions
  ): Promise<IssueModel> {
    const response = await this.request(
      "PATCH",
      `/repos/${this.owner}/${this.repo}/issues/${number}`,
      updates
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to update issue: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Record<string, unknown>;
    return this.parseIssue(data);
  }

  async closeIssue(number: number): Promise<void> {
    const response = await this.request(
      "PATCH",
      `/repos/${this.owner}/${this.repo}/issues/${number}`,
      { state: "closed" }
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to close issue: ${response.statusText}`,
        this.name,
        response.status
      );
    }
  }

  async listLabels(): Promise<Label[]> {
    const response = await this.request(
      "GET",
      `/repos/${this.owner}/${this.repo}/labels?per_page=100`
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to list labels: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Array<Record<string, unknown>>;

    return data.map((label) => ({
      name: label["name"] as string,
      color: label["color"] as string | undefined,
      description: label["description"] as string | undefined,
    }));
  }

  async createLabel(label: Label): Promise<Label> {
    const response = await this.request(
      "POST",
      `/repos/${this.owner}/${this.repo}/labels`,
      {
        name: label.name,
        color: label.color,
        description: label.description,
      }
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to create label: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Record<string, unknown>;
    return {
      name: data["name"] as string,
      color: data["color"] as string | undefined,
      description: data["description"] as string | undefined,
    };
  }

  async deleteLabel(name: string): Promise<void> {
    const response = await this.request(
      "DELETE",
      `/repos/${this.owner}/${this.repo}/labels/${encodeURIComponent(name)}`
    );

    if (!response.ok && response.status !== 404) {
      throw new GitHubBackendError(
        `Failed to delete label: ${response.statusText}`,
        this.name,
        response.status
      );
    }
  }

  async listMilestones(state?: "open" | "closed"): Promise<Milestone[]> {
    const params = new URLSearchParams();
    params.set("per_page", "100");
    if (state) {
      params.set("state", state);
    }

    const response = await this.request(
      "GET",
      `/repos/${this.owner}/${this.repo}/milestones?${params.toString()}`
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to list milestones: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Array<Record<string, unknown>>;

    return data.map((m) => ({
      number: m["number"] as number,
      title: m["title"] as string,
      description: m["description"] as string | undefined,
      state: m["state"] as "open" | "closed",
      dueOn: m["due_on"] as string | undefined,
    }));
  }

  async createMilestone(milestone: Milestone): Promise<Milestone> {
    const response = await this.request(
      "POST",
      `/repos/${this.owner}/${this.repo}/milestones`,
      {
        title: milestone.title,
        description: milestone.description,
        due_on: milestone.dueOn,
      }
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to create milestone: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const data = (await response.json()) as Record<string, unknown>;
    return {
      number: data["number"] as number,
      title: data["title"] as string,
      description: data["description"] as string | undefined,
      state: data["state"] as "open" | "closed",
      dueOn: data["due_on"] as string | undefined,
    };
  }

  async closeMilestone(number: number): Promise<void> {
    const response = await this.request(
      "PATCH",
      `/repos/${this.owner}/${this.repo}/milestones/${number}`,
      { state: "closed" }
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to close milestone: ${response.statusText}`,
        this.name,
        response.status
      );
    }
  }

  /**
   * Make authenticated request
   */
  private async request(
    method: string,
    path: string,
    body?: unknown
  ): Promise<Response> {
    const url = path.startsWith("http") ? path : `${this.baseUrl}${path}`;

    const headers: Record<string, string> = {
      Authorization: `Bearer ${this.token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    };

    if (body) {
      headers["Content-Type"] = "application/json";
    }

    return fetch(url, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  /**
   * Parse issue from API response
   */
  private parseIssue(data: Record<string, unknown>): IssueModel {
    const labels = data["labels"] as Array<{ name: string }> | undefined;
    const milestone = data["milestone"] as { title: string } | undefined;
    const assignees = data["assignees"] as Array<{ login: string }> | undefined;

    return {
      number: data["number"] as number,
      title: data["title"] as string,
      body: data["body"] as string | undefined,
      state: data["state"] as "open" | "closed",
      labels: labels?.map((l) => l.name) ?? [],
      milestone: milestone?.title,
      assignees: assignees?.map((a) => a.login),
    };
  }
}
