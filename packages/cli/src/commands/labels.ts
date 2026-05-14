/**
 * Labels command — adapter for the generic resource command factory.
 */

import chalk from "chalk";
import { ResourceStore } from "@chimera-lab/services";
import type { Label, LabelDefinition } from "@chimera-lab/core";
import type { ResourceAdapter } from "./resource-adapter.js";
import { createResourceCommand } from "./resource-commands.js";

// -- Store --------------------------------------------------------------------

const labelStore = new ResourceStore<LabelDefinition>({
  file: "settings",
  section: "labels",
  orgInheritance: true,
  matchKey: (l): string => l.name.toLowerCase(),
  syncSection: "labels",
});

// -- Adapter ------------------------------------------------------------------

const labelAdapter: ResourceAdapter<LabelDefinition, Label> = {
  name: "labels",
  singular: "label",
  groupLabel: "group",
  groupFlag: "-g, --group <group>",
  defaultGroup: "default",
  store: labelStore,

  // GitHub ops
  listRemote: (backend) => backend.listLabels(),
  createRemote: async (backend, item) =>
    backend.createLabel({
      name: item.name,
      color: item.color,
      description: item.description,
    }),
  updateRemote: async (backend, id, updates) =>
    backend.updateLabel(id, {
      name: updates["newName"] as string | undefined,
      color: updates["color"] as string | undefined,
      description: updates["description"] as string | undefined,
    }),
  deleteRemote: async (backend, id) => backend.deleteLabel(id),

  // Conversion
  toLocal: (remote) => {
    const color =
      typeof remote.color === "string" && /^[0-9a-fA-F]{6}$/.test(remote.color)
        ? remote.color.toLowerCase()
        : "ededed";
    return {
      name: remote.name,
      color,
      ...(remote.description ? { description: remote.description } : {}),
    };
  },
  matchKey: (item) => item.name.toLowerCase(),
  remoteDisplayId: (r) => r.name,
  localDisplayName: (item) => item.name,

  // Display
  listColumns: ["Color", "Name", "Description"],
  listWidths: [6, 30, 50],
  formatRemoteRow: (label) => [
    label.color ? chalk.hex(`#${label.color}`)("●") : "●",
    label.name,
    label.description ?? "",
  ],
  formatLocalItem: (item) => {
    const color = chalk.hex(`#${item.color}`)("●");
    const lines: string[] = [`${color} ${item.name}`];
    if (item.description) {
      lines.push(chalk.dim(item.description));
    }
    return lines;
  },

  // Command options
  planOptions: [
    { flags: "-n, --name <name>", description: "Label name", required: true },
    {
      flags: "-c, --color <color>",
      description: "Label color (6 hex digits without #)",
      required: true,
    },
    { flags: "-d, --description <description>", description: "Label description" },
  ],
  createOptions: [
    { flags: "-n, --name <name>", description: "Label name", required: true },
    {
      flags: "-c, --color <color>",
      description: "Label color (hex without #)",
      defaultValue: "ededed",
    },
    { flags: "-d, --description <description>", description: "Label description" },
  ],
  updateOptions: [
    { flags: "-c, --color <color>", description: "New color (hex without #)" },
    { flags: "-d, --description <description>", description: "New description" },
    { flags: "--new-name <newName>", description: "Rename the label" },
  ],

  // Builders
  buildPlanItem: (options) => {
    const color = String(options["color"]).replace(/^#/, "").toLowerCase();
    if (!/^[0-9a-fA-F]{6}$/.test(color)) {
      throw new Error(`Invalid color: ${options["color"]}. Must be 6 hex digits (e.g. ededed)`);
    }
    return {
      name: options["name"] as string,
      color,
      description: options["description"] as string | undefined,
    };
  },
  buildCreatePayload: (options) => ({
    name: options["name"] as string,
    color: String(options["color"] ?? "ededed"),
    description: options["description"] as string | undefined,
  }),
  buildUpdatePayload: (options) => ({
    color: options["color"],
    description: options["description"],
    newName: options["newName"],
  }),
};

export const labelsCommand = createResourceCommand(labelAdapter);
