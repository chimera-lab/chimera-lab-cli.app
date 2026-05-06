/**
 * GitHub API Backend
 *
 * Uses REST API with token for GitHub operations.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";
import {
  type IssueModel,
  type Milestone,
  type Label,
  IssueModelSchema,
  MilestoneSchema,
  LabelSchema,
} from "@chimera-lab/core";
import { z } from "zod";
import type {
  GitHubBackend,
  IssueListOptions,
  IssueCreateOptions,
  IssueUpdateOptions,
} from "./backend.js";
import { GitHubBackendError } from "./backend.js";

const IssueApiSchema = z
  .object({
    number: z.number().int().optional(),
    title: z.string(),
    body: z.string().nullable().optional(),
    state: z.enum(["open", "closed"]).optional(),
    labels: z.array(z.object({ name: z.string() })).optional(),
    milestone: z.object({ title: z.string() }).nullable().optional(),
    assignees: z.array(z.object({ login: z.string() })).optional(),
    pull_request: z.unknown().optional(),
  })
  .passthrough();

const LabelApiSchema = z.object({
  name: z.string(),
  color: z.string().optional(),
  description: z.string().nullable().optional(),
});

const MilestoneApiSchema = z.object({
  number: z.number().int().optional(),
  title: z.string(),
  description: z.string().nullable().optional(),
  state: z.enum(["open", "closed"]).optional(),
  due_on: z.string().nullable().optional(),
});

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

    const raw: unknown = await response.json();
    const parsed = z.array(IssueApiSchema).safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid issue list payload from GitHub API", this.name);
    }

    // Filter out pull requests (GitHub API returns PRs in issues endpoint)
    const issues = parsed.data.filter((item) => !item.pull_request);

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

      const raw: unknown = await response.json();
      const parsed = IssueApiSchema.safeParse(raw);
      if (!parsed.success) {
        throw new GitHubBackendError("Invalid issue payload from GitHub API", this.name);
      }
      return this.parseIssue(parsed.data);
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

    const raw: unknown = await response.json();
    const parsed = IssueApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid created issue payload from GitHub API", this.name);
    }
    return this.parseIssue(parsed.data);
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

    const raw: unknown = await response.json();
    const parsed = IssueApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid updated issue payload from GitHub API", this.name);
    }
    return this.parseIssue(parsed.data);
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

    const raw: unknown = await response.json();
    const parsed = z.array(LabelApiSchema).safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid label list payload from GitHub API", this.name);
    }

    return parsed.data.map((label) =>
      LabelSchema.parse({
        name: label.name,
        color: label.color,
        description: label.description ?? undefined,
      })
    );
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

    const raw: unknown = await response.json();
    const parsed = LabelApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid created label payload from GitHub API", this.name);
    }

    return LabelSchema.parse({
      name: parsed.data.name,
      color: parsed.data.color,
      description: parsed.data.description ?? undefined,
    });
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

  async updateLabel(name: string, updates: { name?: string; color?: string; description?: string }): Promise<Label> {
    const response = await this.request(
      "PATCH",
      `/repos/${this.owner}/${this.repo}/labels/${encodeURIComponent(name)}`,
      updates
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to update label: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const raw: unknown = await response.json();
    const parsed = LabelApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid updated label payload from GitHub API", this.name);
    }

    return LabelSchema.parse({
      name: parsed.data.name,
      color: parsed.data.color,
      description: parsed.data.description ?? undefined,
    });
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

    const raw: unknown = await response.json();
    const parsed = z.array(MilestoneApiSchema).safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid milestone list payload from GitHub API", this.name);
    }

    return parsed.data.map((m) =>
      MilestoneSchema.parse({
        number: m.number,
        title: m.title,
        description: m.description ?? undefined,
        state: m.state,
        dueOn: m.due_on ?? undefined,
      })
    );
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

    const raw: unknown = await response.json();
    const parsed = MilestoneApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid created milestone payload from GitHub API", this.name);
    }

    return MilestoneSchema.parse({
      number: parsed.data.number,
      title: parsed.data.title,
      description: parsed.data.description ?? undefined,
      state: parsed.data.state,
      dueOn: parsed.data.due_on ?? undefined,
    });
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

  async updateMilestone(id: number, updates: { title?: string; description?: string; dueOn?: string | null; state?: "open" | "closed" }): Promise<Milestone> {
    const body: Record<string, unknown> = {};
    if (updates.title !== undefined) body["title"] = updates.title;
    if (updates.description !== undefined) body["description"] = updates.description;
    if (updates.dueOn !== undefined) body["due_on"] = updates.dueOn;
    if (updates.state !== undefined) body["state"] = updates.state;

    const response = await this.request(
      "PATCH",
      `/repos/${this.owner}/${this.repo}/milestones/${id}`,
      body
    );

    if (!response.ok) {
      throw new GitHubBackendError(
        `Failed to update milestone: ${response.statusText}`,
        this.name,
        response.status
      );
    }

    const raw: unknown = await response.json();
    const parsed = MilestoneApiSchema.safeParse(raw);
    if (!parsed.success) {
      throw new GitHubBackendError("Invalid updated milestone payload from GitHub API", this.name);
    }

    return MilestoneSchema.parse({
      number: parsed.data.number,
      title: parsed.data.title,
      description: parsed.data.description ?? undefined,
      state: parsed.data.state,
      dueOn: parsed.data.due_on ?? undefined,
    });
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
  private parseIssue(data: z.infer<typeof IssueApiSchema>): IssueModel {
    return IssueModelSchema.parse({
      number: data.number,
      title: data.title,
      body: data.body ?? undefined,
      state: data.state,
      labels: data.labels?.map((l) => l.name) ?? [],
      milestone: data.milestone?.title,
      assignees: data.assignees?.map((a) => a.login),
    });
  }
}
