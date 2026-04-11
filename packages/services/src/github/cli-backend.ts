/**
 * GitHub CLI Backend
 *
 * Uses the `gh` CLI for GitHub operations.
 */

import { execSync, spawnSync } from "node:child_process";
import type { IssueModel, Milestone, Label } from "@chimera-lab/core";
import type {
  GitHubBackend,
  IssueListOptions,
  IssueCreateOptions,
  IssueUpdateOptions,
} from "./backend.js";
import { GitHubBackendError } from "./backend.js";

/**
 * GitHub CLI Backend
 */
export class GitHubCLIBackend implements GitHubBackend {
  readonly name = "cli";

  private readonly repoPath: string;

  constructor(repoPath: string) {
    this.repoPath = repoPath;
  }

  async isAvailable(): Promise<boolean> {
    try {
      const result = spawnSync("gh", ["auth", "status"], {
        cwd: this.repoPath,
        stdio: "pipe",
      });
      return result.status === 0;
    } catch {
      return false;
    }
  }

  async listIssues(options?: IssueListOptions): Promise<IssueModel[]> {
    const args = ["issue", "list", "--json", "number,title,state,labels,milestone,assignees,body"];

    if (options?.state) {
      args.push("--state", options.state);
    }
    if (options?.labels?.length) {
      args.push("--label", options.labels.join(","));
    }
    if (options?.milestone) {
      args.push("--milestone", options.milestone);
    }
    if (options?.limit) {
      args.push("--limit", String(options.limit));
    }

    const output = this.runGh(args);
    const issues = JSON.parse(output) as Array<Record<string, unknown>>;

    return issues.map((issue) => this.parseIssue(issue));
  }

  async getIssue(number: number): Promise<IssueModel | null> {
    try {
      const output = this.runGh([
        "issue",
        "view",
        String(number),
        "--json",
        "number,title,state,labels,milestone,assignees,body",
      ]);
      const issue = JSON.parse(output) as Record<string, unknown>;
      return this.parseIssue(issue);
    } catch {
      return null;
    }
  }

  async createIssue(options: IssueCreateOptions): Promise<IssueModel> {
    const args = ["issue", "create", "--title", options.title];

    if (options.body) {
      args.push("--body", options.body);
    }
    if (options.labels?.length) {
      args.push("--label", options.labels.join(","));
    }
    if (options.milestone) {
      args.push("--milestone", options.milestone);
    }
    if (options.assignees?.length) {
      args.push("--assignee", options.assignees.join(","));
    }

    const output = this.runGh(args);

    // Parse issue URL from output to get number
    const match = output.match(/\/issues\/(\d+)/);
    const number = match ? parseInt(match[1]!, 10) : undefined;

    return {
      number,
      title: options.title,
      body: options.body,
      state: "open",
      labels: options.labels ?? [],
      milestone: options.milestone,
      assignees: options.assignees,
    };
  }

  async updateIssue(
    number: number,
    updates: IssueUpdateOptions
  ): Promise<IssueModel> {
    const args = ["issue", "edit", String(number)];

    if (updates.title) {
      args.push("--title", updates.title);
    }
    if (updates.body) {
      args.push("--body", updates.body);
    }
    if (updates.labels?.length) {
      args.push("--add-label", updates.labels.join(","));
    }
    if (updates.milestone) {
      args.push("--milestone", updates.milestone);
    }
    if (updates.assignees?.length) {
      args.push("--add-assignee", updates.assignees.join(","));
    }

    // Handle state change separately
    if (updates.state === "closed") {
      this.runGh(["issue", "close", String(number)]);
    } else if (updates.state === "open") {
      this.runGh(["issue", "reopen", String(number)]);
    }

    this.runGh(args);

    // Fetch updated issue
    const updated = await this.getIssue(number);
    if (!updated) {
      throw new GitHubBackendError(`Issue ${number} not found after update`, this.name);
    }
    return updated;
  }

  async closeIssue(number: number): Promise<void> {
    this.runGh(["issue", "close", String(number)]);
  }

  async listLabels(): Promise<Label[]> {
    const output = this.runGh(["label", "list", "--json", "name,color,description"]);
    const labels = JSON.parse(output) as Array<Record<string, unknown>>;

    return labels.map((label) => ({
      name: label["name"] as string,
      color: label["color"] as string | undefined,
      description: label["description"] as string | undefined,
    }));
  }

  async createLabel(label: Label): Promise<Label> {
    const args = ["label", "create", label.name];

    if (label.color) {
      args.push("--color", label.color);
    }
    if (label.description) {
      args.push("--description", label.description);
    }

    this.runGh(args);
    return label;
  }

  async deleteLabel(name: string): Promise<void> {
    this.runGh(["label", "delete", name, "--yes"]);
  }

  async listMilestones(state?: "open" | "closed"): Promise<Milestone[]> {
    // gh doesn't have direct milestone list, use API
    const args = ["api", "repos/{owner}/{repo}/milestones"];
    if (state) {
      args.push("--jq", `.[] | select(.state == "${state}")`);
    }

    try {
      const output = this.runGh(args);
      const milestones = JSON.parse(output) as Array<Record<string, unknown>>;

      return milestones.map((m) => ({
        number: m["number"] as number,
        title: m["title"] as string,
        description: m["description"] as string | undefined,
        state: m["state"] as "open" | "closed",
        dueOn: m["due_on"] as string | undefined,
      }));
    } catch {
      return [];
    }
  }

  async createMilestone(milestone: Milestone): Promise<Milestone> {
    const body = JSON.stringify({
      title: milestone.title,
      description: milestone.description,
      due_on: milestone.dueOn,
    });

    const output = this.runGh([
      "api",
      "repos/{owner}/{repo}/milestones",
      "-X",
      "POST",
      "-f",
      `title=${milestone.title}`,
      ...(milestone.description ? ["-f", `description=${milestone.description}`] : []),
      ...(milestone.dueOn ? ["-f", `due_on=${milestone.dueOn}`] : []),
    ]);

    const created = JSON.parse(output) as Record<string, unknown>;
    return {
      number: created["number"] as number,
      title: created["title"] as string,
      description: created["description"] as string | undefined,
      state: created["state"] as "open" | "closed",
      dueOn: created["due_on"] as string | undefined,
    };
  }

  async closeMilestone(number: number): Promise<void> {
    this.runGh([
      "api",
      `repos/{owner}/{repo}/milestones/${number}`,
      "-X",
      "PATCH",
      "-f",
      "state=closed",
    ]);
  }

  /**
   * Run gh command and return stdout
   */
  private runGh(args: string[]): string {
    try {
      const result = execSync(`gh ${args.join(" ")}`, {
        cwd: this.repoPath,
        encoding: "utf-8",
        stdio: ["pipe", "pipe", "pipe"],
      });
      return result;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      throw new GitHubBackendError(`gh command failed: ${message}`, this.name);
    }
  }

  /**
   * Parse issue from gh JSON output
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
