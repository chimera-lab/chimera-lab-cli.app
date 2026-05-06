import { join } from "node:path";
import { getGitHubBackend } from "./github/factory.js";
import { SettingsService } from "./settings-service.js";
export class MilestonesService {
    repoPath;
    constructor(repoPath) {
        this.repoPath = repoPath;
    }
    async list(state) {
        const backend = await getGitHubBackend(this.repoPath);
        return backend.listMilestones(state);
    }
    async create(options) {
        const backend = await getGitHubBackend(this.repoPath);
        return backend.createMilestone({
            number: 0,
            title: options.title,
            description: options.description,
            dueOn: options.due,
            state: "open",
        });
    }
    async close(number) {
        const backend = await getGitHubBackend(this.repoPath);
        await backend.closeMilestone(number);
    }
    async syncDefinitions(group = "synced") {
        const milestones = await this.list();
        const settingsService = new SettingsService(this.repoPath);
        const current = settingsService.loadSettings() ?? {};
        const definitions = milestones.map((milestone) => ({
            title: milestone.title,
            ...(milestone.description ? { description: milestone.description } : {}),
            ...(milestone.dueOn ? { dueOn: milestone.dueOn } : {}),
        }));
        const msGroups = current.milestones ?? {};
        settingsService.saveSettings({
            ...current,
            milestones: { ...msGroups, [group]: definitions },
        });
        return {
            settingsPath: join(this.repoPath, ".chimera-lab", "settings.json"),
            count: definitions.length,
            group,
        };
    }
}
//# sourceMappingURL=milestones-service.js.map