import type { Milestone } from "@chimera-lab/core";
import { getGitHubBackend } from "./github/factory.js";
import { writeRepoCacheJson } from "./repo-data-io.js";

export class MilestonesService {
  constructor(private readonly repoPath: string) {}

  async list(state?: "open" | "closed"): Promise<Milestone[]> {
    const backend = await getGitHubBackend(this.repoPath);
    return backend.listMilestones(state);
  }

  async create(options: {
    title: string;
    description?: string;
    due?: string;
  }): Promise<Milestone> {
    const backend = await getGitHubBackend(this.repoPath);
    return backend.createMilestone({
      number: 0,
      title: options.title,
      description: options.description,
      dueOn: options.due,
      state: "open",
    });
  }

  async close(number: number): Promise<void> {
    const backend = await getGitHubBackend(this.repoPath);
    await backend.closeMilestone(number);
  }

  async syncCache(): Promise<{ cachePath: string; count: number }> {
    const milestones = await this.list();
    const cachePath = writeRepoCacheJson(
      this.repoPath,
      "milestones.json",
      milestones
    );
    return { cachePath, count: milestones.length };
  }
}
