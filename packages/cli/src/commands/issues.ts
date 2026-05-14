/**
 * Issues command — adapter for the generic resource command factory.
 */

import chalk from "chalk";
import { ResourceStore } from "@chimera-lab/services";
import type { IssueListOptions } from "@chimera-lab/services";
import type { IssueModel } from "@chimera-lab/core";
import { parseOpenClosedStateOption } from "../utils/state-options.js";
import type { ResourceAdapter } from "./resource-adapter.js";
import { createResourceCommand } from "./resource-commands.js";

// -- Local type ---------------------------------------------------------------

interface IssueState {
  localId?: number;
  number?: number;
  title: string;
  body?: string;
  state: "open" | "closed";
  labels: string[];
  milestone?: string;
  status: "planned" | "synced" | "modified";
}

// -- Store --------------------------------------------------------------------

const issueStore = new ResourceStore<IssueState>({
  file: "settings",
  section: "issues",
  orgInheritance: true,
  matchKey: (i): string => (i.title ?? "").toLowerCase(),
  syncSection: "issues",
});

// -- Adapter ------------------------------------------------------------------

const issueAdapter: ResourceAdapter<IssueState, IssueModel> = {
  name: "issues",
  singular: "issue",
  groupLabel: "milestone",
  groupFlag: "-m, --milestone <milestone>",
  defaultGroup: "unassigned",
  store: issueStore,

  // GitHub ops
  listRemote: (backend, opts?) => backend.listIssues(opts as IssueListOptions | undefined),
  getRemote: async (backend, id) => backend.getIssue(parseInt(id, 10)),
  createRemote: async (backend, item) =>
    backend.createIssue({
      title: item.title,
      body: item.body,
      labels: item.labels,
      milestone: item.milestone,
    }),
  updateRemote: async (backend, id, updates) => {
    const state =
      updates["state"] === "open" || updates["state"] === "closed" ? updates["state"] : undefined;
    return backend.updateIssue(parseInt(id, 10), {
      title: updates["title"] as string | undefined,
      body: updates["body"] as string | undefined,
      state,
      labels: updates["labels"] as string[] | undefined,
    });
  },
  closeRemote: async (backend, id) => backend.closeIssue(parseInt(id, 10)),

  // Conversion
  toLocal: (remote) => ({
    number: remote.number,
    title: remote.title,
    body: remote.body,
    state: remote.state ?? "open",
    labels: remote.labels ?? [],
    milestone: remote.milestone,
    status: "synced",
  }),
  matchKey: (item) => (item.title ?? "").toLowerCase(),
  remoteDisplayId: (r) => `#${r.number}`,
  localDisplayName: (item) => item.title ?? "(untitled)",

  // Display
  listColumns: ["#", "Title", "State", "Labels"],
  listWidths: [6, 50, 8, 30],
  formatRemoteRow: (issue) => [
    String(issue.number),
    issue.title.substring(0, 50) + (issue.title.length > 50 ? "..." : ""),
    issue.state === "open" ? chalk.green("open") : chalk.red("closed"),
    (issue.labels ?? []).join(", "),
  ],
  formatLocalItem: (item) => {
    const lines: string[] = [];
    const id = item.localId ? `#${item.localId} ` : "";
    const status = item.status ? chalk.yellow(item.status) : "";
    lines.push(`${id}${item.title ?? "(untitled)"}  ${status}`.trimEnd());
    if (item.labels?.length > 0) {
      lines.push(chalk.dim(`labels: ${item.labels.join(", ")}`));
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
    { flags: "--labels <labels...>", description: "Filter by labels" },
  ],
  planOptions: [
    { flags: "-t, --title <title>", description: "Issue title", required: true },
    { flags: "-b, --body <body>", description: "Issue body" },
    { flags: "--labels <labels>", description: "Comma-separated labels" },
  ],
  createOptions: [
    { flags: "-t, --title <title>", description: "Issue title", required: true },
    { flags: "-b, --body <body>", description: "Issue body" },
    { flags: "--labels <labels...>", description: "Labels to apply" },
  ],
  updateOptions: [
    { flags: "-t, --title <title>", description: "New title" },
    { flags: "-b, --body <body>", description: "New body" },
    { flags: "-s, --state <state>", description: "New state (open, closed)" },
    { flags: "--labels <labels...>", description: "New labels" },
  ],

  // Builders
  buildPlanItem: (options, group, existingItems) => {
    const nextId = existingItems.reduce((max, i) => Math.max(max, i.localId ?? 0), 0) + 1;
    const labels = options["labels"]
      ? String(options["labels"])
          .split(",")
          .map((l) => l.trim())
      : [];
    return {
      localId: nextId,
      title: options["title"] as string,
      body: options["body"] as string | undefined,
      state: "open",
      labels,
      milestone: group,
      status: "planned",
    };
  },
  buildCreatePayload: (options) => ({
    title: options["title"] as string,
    body: options["body"] as string | undefined,
    state: "open",
    labels: (options["labels"] as string[] | undefined) ?? [],
    milestone: options["milestone"] as string | undefined,
    status: "planned" as const,
  }),
  buildUpdatePayload: (options) => ({
    title: options["title"],
    body: options["body"],
    state: options["state"],
    labels: options["labels"],
  }),
  buildListFilter: (options) => {
    const state = parseOpenClosedStateOption(String(options["state"] ?? "open"));
    return {
      state,
      labels: options["labels"] as string[] | undefined,
    };
  },
};

export const issuesCommand = createResourceCommand(issueAdapter);
