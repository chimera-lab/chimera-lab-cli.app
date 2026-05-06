/**
 * GitHub CLI Backend
 *
 * Uses the `gh` CLI for GitHub operations.
 */
import { spawnSync } from "node:child_process";
import { IssueModelSchema, LabelSchema, MilestoneSchema, } from "@chimera-lab/core";
import { z } from "zod";
import { GitHubBackendError } from "./backend.js";
const IssueCliSchema = z.object({
    number: z.number().int().optional(),
    title: z.string(),
    body: z.string().nullable().optional(),
    state: z.string().optional().transform((v) => v?.toLowerCase()),
    labels: z.array(z.object({ name: z.string() })).optional(),
    milestone: z.object({ title: z.string() }).nullable().optional(),
    assignees: z.array(z.object({ login: z.string() })).optional(),
});
const LabelCliSchema = z.object({
    name: z.string(),
    color: z.string().optional(),
    description: z.string().nullable().optional(),
});
const MilestoneCliSchema = z.object({
    number: z.number().int().optional(),
    title: z.string(),
    description: z.string().nullable().optional(),
    state: z.enum(["open", "closed"]).optional(),
    due_on: z.string().nullable().optional(),
});
/**
 * GitHub CLI Backend
 */
export class GitHubCLIBackend {
    name = "cli";
    repoPath;
    constructor(repoPath) {
        this.repoPath = repoPath;
    }
    async isAvailable() {
        try {
            const result = spawnSync("gh", ["auth", "status"], {
                cwd: this.repoPath,
                stdio: "pipe",
            });
            return result.status === 0;
        }
        catch {
            return false;
        }
    }
    async listIssues(options) {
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
        const parsedJson = JSON.parse(output);
        const issuesParsed = z.array(IssueCliSchema).safeParse(parsedJson);
        if (!issuesParsed.success) {
            throw new GitHubBackendError("Invalid issue list payload from gh CLI", this.name);
        }
        return issuesParsed.data.map((issue) => this.parseIssue(issue));
    }
    async getIssue(number) {
        try {
            const output = this.runGh([
                "issue",
                "view",
                String(number),
                "--json",
                "number,title,state,labels,milestone,assignees,body",
            ]);
            const parsedJson = JSON.parse(output);
            const issueParsed = IssueCliSchema.safeParse(parsedJson);
            if (!issueParsed.success) {
                return null;
            }
            return this.parseIssue(issueParsed.data);
        }
        catch {
            return null;
        }
    }
    async createIssue(options) {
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
        const number = match ? parseInt(match[1], 10) : undefined;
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
    async updateIssue(number, updates) {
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
        }
        else if (updates.state === "open") {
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
    async closeIssue(number) {
        this.runGh(["issue", "close", String(number)]);
    }
    async listLabels() {
        const output = this.runGh(["label", "list", "--json", "name,color,description"]);
        const parsedJson = JSON.parse(output);
        const labelsParsed = z.array(LabelCliSchema).safeParse(parsedJson);
        if (!labelsParsed.success) {
            throw new GitHubBackendError("Invalid label list payload from gh CLI", this.name);
        }
        return labelsParsed.data.map((label) => LabelSchema.parse({
            name: label.name,
            color: label.color,
            description: label.description ?? undefined,
        }));
    }
    async createLabel(label) {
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
    async deleteLabel(name) {
        this.runGh(["label", "delete", name, "--yes"]);
    }
    async updateLabel(name, updates) {
        const args = ["label", "edit", name];
        if (updates.name)
            args.push("--name", updates.name);
        if (updates.color)
            args.push("--color", updates.color);
        if (updates.description !== undefined)
            args.push("--description", updates.description);
        this.runGh(args);
        return LabelSchema.parse({
            name: updates.name ?? name,
            color: updates.color,
            description: updates.description,
        });
    }
    async listMilestones(state) {
        // gh doesn't have direct milestone list, use API
        const args = [
            "api",
            `repos/{owner}/{repo}/milestones${state ? `?state=${state}` : ""}`,
        ];
        try {
            const output = this.runGh(args);
            const parsedJson = JSON.parse(output);
            const milestonesParsed = z.array(MilestoneCliSchema).safeParse(parsedJson);
            if (!milestonesParsed.success) {
                return [];
            }
            return milestonesParsed.data.map((m) => MilestoneSchema.parse({
                number: m.number,
                title: m.title,
                description: m.description ?? undefined,
                state: m.state,
                dueOn: m.due_on ?? undefined,
            }));
        }
        catch {
            return [];
        }
    }
    async createMilestone(milestone) {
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
        const parsedJson = JSON.parse(output);
        const createdParsed = MilestoneCliSchema.safeParse(parsedJson);
        if (!createdParsed.success) {
            throw new GitHubBackendError("Invalid created milestone payload from gh CLI", this.name);
        }
        return MilestoneSchema.parse({
            number: createdParsed.data.number,
            title: createdParsed.data.title,
            description: createdParsed.data.description ?? undefined,
            state: createdParsed.data.state,
            dueOn: createdParsed.data.due_on ?? undefined,
        });
    }
    async closeMilestone(number) {
        this.runGh([
            "api",
            `repos/{owner}/{repo}/milestones/${number}`,
            "-X",
            "PATCH",
            "-f",
            "state=closed",
        ]);
    }
    async updateMilestone(id, updates) {
        const args = [
            "api",
            `repos/{owner}/{repo}/milestones/${id}`,
            "-X",
            "PATCH",
        ];
        if (updates.title !== undefined)
            args.push("-f", `title=${updates.title}`);
        if (updates.description !== undefined)
            args.push("-f", `description=${updates.description}`);
        if (updates.dueOn !== undefined)
            args.push("-f", `due_on=${updates.dueOn ?? ""}`);
        if (updates.state !== undefined)
            args.push("-f", `state=${updates.state}`);
        const output = this.runGh(args);
        const parsedJson = JSON.parse(output);
        const parsed = MilestoneCliSchema.safeParse(parsedJson);
        if (!parsed.success) {
            throw new GitHubBackendError("Invalid updated milestone payload from gh CLI", this.name);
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
     * Run gh command and return stdout
     */
    runGh(args) {
        const result = spawnSync("gh", args, {
            cwd: this.repoPath,
            encoding: "utf-8",
            stdio: ["pipe", "pipe", "pipe"],
        });
        if (result.error) {
            throw new GitHubBackendError(`gh command failed: ${result.error.message}`, this.name);
        }
        if (result.status !== 0) {
            const stderr = result.stderr ?? "";
            throw new GitHubBackendError(`gh command failed (exit ${result.status ?? "?"}): ${stderr}`, this.name);
        }
        return result.stdout ?? "";
    }
    /**
     * Parse issue from gh JSON output
     */
    parseIssue(data) {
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
//# sourceMappingURL=cli-backend.js.map