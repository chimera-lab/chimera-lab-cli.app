/**
 * Milestones command — adapter for the generic resource command factory.
 */

import chalk from "chalk";
import { ResourceStore } from "@chimera-lab/services";
import type { Milestone, MilestoneDefinition } from "@chimera-lab/core";
import { parseOpenClosedStateOption } from "../utils/state-options.js";
import type { ResourceAdapter } from "./resource-adapter.js";
import { createResourceCommand } from "./resource-commands.js";

// -- Store --------------------------------------------------------------------

const milestoneStore = new ResourceStore<MilestoneDefinition>({
  file: "settings",
  section: "milestones",
  orgInheritance: true,
  matchKey: (m): string => m.title.toLowerCase(),
  syncSection: "milestones",
});

// -- Adapter ------------------------------------------------------------------

const milestoneAdapter: ResourceAdapter<MilestoneDefinition, Milestone> = {
  name: "milestones",
  singular: "milestone",
  groupLabel: "group",
  groupFlag: "-g, --group <group>",
  defaultGroup: "default",
  store: milestoneStore,

  // GitHub ops
  listRemote: (backend, opts?) => {
    const state = opts?.["state"] as "open" | "closed" | undefined;
    return backend.listMilestones(state);
  },
  createRemote: async (backend, item) =>
    backend.createMilestone({
      number: 0,
      title: item.title,
      description: item.description,
      dueOn: item.dueOn,
      state: "open",
    }),
  updateRemote: async (backend, id, updates) =>
    backend.updateMilestone(parseInt(id, 10), {
      title: updates["title"] as string | undefined,
      description: updates["description"] as string | undefined,
      dueOn: updates["due"] as string | null | undefined,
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
    const lines: string[] = [`${item.title}`];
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
    {
      flags: "-s, --state <state>",
      description: "Filter by state (open, closed, all)",
      defaultValue: "open",
    },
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
    title: options["title"] as string,
    description: options["description"] as string | undefined,
    dueOn: options["due"] as string | undefined,
  }),
  buildCreatePayload: (options) => ({
    title: options["title"] as string,
    description: options["description"] as string | undefined,
    dueOn: options["due"] as string | undefined,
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
