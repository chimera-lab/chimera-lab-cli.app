/**
 * Milestones command — adapter for the generic resource command factory.
 */
import chalk from "chalk";
import { ResourceStore } from "@chimera-lab/services";
import { parseOpenClosedStateOption } from "../utils/state-options.js";
import { createResourceCommand } from "./resource-commands.js";
// -- Store --------------------------------------------------------------------
const milestoneStore = new ResourceStore({
    file: "settings",
    section: "milestones",
    orgInheritance: true,
    matchKey: (m) => m.title.toLowerCase(),
    syncSection: "milestones",
});
// -- Adapter ------------------------------------------------------------------
const milestoneAdapter = {
    name: "milestones",
    singular: "milestone",
    groupLabel: "group",
    groupFlag: "-g, --group <group>",
    defaultGroup: "default",
    store: milestoneStore,
    // GitHub ops
    listRemote: (backend, opts) => {
        const state = opts?.["state"];
        return backend.listMilestones(state);
    },
    createRemote: async (backend, item) => backend.createMilestone({
        number: 0,
        title: item.title,
        description: item.description,
        dueOn: item.dueOn,
        state: "open",
    }),
    updateRemote: async (backend, id, updates) => backend.updateMilestone(parseInt(id, 10), {
        title: updates["title"],
        description: updates["description"],
        dueOn: updates["due"],
    }),
    closeRemote: async (backend, id) => backend.closeMilestone(parseInt(id, 10)),
    // Conversion
    toLocal: (remote) => ({
        title: remote.title,
        ...(remote.description ? { description: remote.description } : {}),
        ...(remote.dueOn ? { dueOn: remote.dueOn } : {}),
    }),
    matchKey: (item) => item.title.toLowerCase(),
    remoteDisplayId: (r) => `#${r.number ?? "?"}`,
    localDisplayName: (item) => item.title,
    // Display
    listColumns: ["#", "Title", "State", "Due"],
    listWidths: [6, 40, 8, 12],
    formatRemoteRow: (m) => {
        const due = m.dueOn ? new Date(m.dueOn).toLocaleDateString() : "-";
        return [
            String(m.number ?? "-"),
            m.title,
            m.state === "open" ? chalk.green("open") : chalk.red("closed"),
            due,
        ];
    },
    formatLocalItem: (item) => {
        const lines = [`${item.title}`];
        if (item.description) {
            lines.push(chalk.dim(item.description));
        }
        if (item.dueOn) {
            lines.push(chalk.dim(`due: ${item.dueOn}`));
        }
        return lines;
    },
    // Command options
    listRemoteOptions: [
        { flags: "-s, --state <state>", description: "Filter by state (open, closed, all)", defaultValue: "open" },
    ],
    planOptions: [
        { flags: "-t, --title <title>", description: "Milestone title", required: true },
        { flags: "-d, --description <description>", description: "Milestone description" },
        { flags: "--due <date>", description: "Due date (YYYY-MM-DD)" },
    ],
    createOptions: [
        { flags: "-t, --title <title>", description: "Milestone title", required: true },
        { flags: "-d, --description <description>", description: "Milestone description" },
        { flags: "--due <date>", description: "Due date (YYYY-MM-DD)" },
    ],
    updateOptions: [
        { flags: "-t, --title <title>", description: "New title" },
        { flags: "-d, --description <description>", description: "New description" },
        { flags: "--due <date>", description: "New due date (YYYY-MM-DD)" },
    ],
    // Builders
    buildPlanItem: (options) => ({
        title: options["title"],
        description: options["description"],
        dueOn: options["due"],
    }),
    buildCreatePayload: (options) => ({
        title: options["title"],
        description: options["description"],
        dueOn: options["due"],
    }),
    buildUpdatePayload: (options) => ({
        title: options["title"],
        description: options["description"],
        due: options["due"],
    }),
    buildListFilter: (options) => {
        const state = parseOpenClosedStateOption(String(options["state"] ?? "open"));
        return { state };
    },
};
export const milestonesCommand = createResourceCommand(milestoneAdapter);
//# sourceMappingURL=milestones.js.map