import type { Milestone } from "@chimera-lab/core";
export declare class MilestonesService {
    private readonly repoPath;
    constructor(repoPath: string);
    list(state?: "open" | "closed"): Promise<Milestone[]>;
    create(options: {
        title: string;
        description?: string;
        due?: string;
    }): Promise<Milestone>;
    close(number: number): Promise<void>;
    syncDefinitions(group?: string): Promise<{
        settingsPath: string;
        count: number;
        group: string;
    }>;
}
//# sourceMappingURL=milestones-service.d.ts.map