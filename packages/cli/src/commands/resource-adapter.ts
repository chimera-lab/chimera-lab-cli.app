/**
 * Resource Adapter Interface
 *
 * Defines how a resource type (issues, labels, milestones) plugs into the
 * generic command factory in resource-commands.ts.
 */

import type { Command } from "commander";
import type { ResourceStore, GitHubBackend } from "@chimera-lab/services";

/**
 * Commander.js option definition
 */
export interface OptionDef {
  /** Commander flags string, e.g. "-t, --title <title>" */
  flags: string;
  /** Help description */
  description: string;
  /** When true the option is added via .requiredOption() */
  required?: boolean;
  /** Default value passed to Commander */
  defaultValue?: string;
}

/**
 * Adapter that describes a resource type for the generic command factory.
 *
 * @typeParam TLocal  - Shape stored locally (e.g. IssueState, LabelDefinition)
 * @typeParam TRemote - Shape returned from GitHub (e.g. IssueModel, Label)
 */
export interface ResourceAdapter<TLocal, TRemote> {
  // -- Identity ---------------------------------------------------------------

  /** Resource name (plural): "issues", "labels", "milestones" */
  name: string;
  /** Singular name: "issue", "label", "milestone" */
  singular: string;
  /** Group concept label: "milestone" for issues, "group" for labels/milestones */
  groupLabel: string;
  /** Commander flag for group: "-m, --milestone <milestone>" or "-g, --group <group>" */
  groupFlag: string;
  /** Default group name when none specified */
  defaultGroup: string;

  // -- Storage ----------------------------------------------------------------

  /** Resource store instance */
  store: ResourceStore<TLocal>;

  // -- GitHub operations (all use the shared GitHubBackend) -------------------

  /** List all remote items */
  listRemote(backend: GitHubBackend, options?: Record<string, unknown>): Promise<TRemote[]>;
  /** Get a single remote item by id (number or name). Optional. */
  getRemote?(backend: GitHubBackend, id: string): Promise<TRemote | null>;
  /** Create an item on GitHub. Returns the created remote item. */
  createRemote(backend: GitHubBackend, item: TLocal): Promise<TRemote>;
  /** Update an item on GitHub. Optional — guard against undefined in the command. */
  updateRemote?(backend: GitHubBackend, id: string, updates: Record<string, unknown>): Promise<TRemote | void>;
  /** Delete an item on GitHub. Optional. */
  deleteRemote?(backend: GitHubBackend, id: string): Promise<void>;
  /** Close an item on GitHub (issues/milestones). Optional. */
  closeRemote?(backend: GitHubBackend, id: string): Promise<void>;

  // -- Conversion -------------------------------------------------------------

  /** Convert a remote item to local item format (for sync) */
  toLocal(remote: TRemote): TLocal;
  /** Extract the match key from a local item (used for comparison: e.g. title.toLowerCase()) */
  matchKey(item: TLocal): string;
  /** Extract display name/id from a remote item */
  remoteDisplayId(remote: TRemote): string;
  /** Extract display name from a local item */
  localDisplayName(item: TLocal): string;

  // -- Display ----------------------------------------------------------------

  /** Column headers for remote list table */
  listColumns: string[];
  /** Column widths for remote list table */
  listWidths: number[];
  /** Format a remote item as a table row */
  formatRemoteRow(item: TRemote): string[];
  /** Format a local item for grouped display (one or two lines) */
  formatLocalItem(item: TLocal): string[];

  // -- Command options --------------------------------------------------------

  /** Extra options for `list` when fetching remote (e.g. --state for issues/milestones) */
  listRemoteOptions?: OptionDef[];
  /** Options for `plan` command */
  planOptions: OptionDef[];
  /** Options for `create` command */
  createOptions: OptionDef[];
  /** Options for `update` command */
  updateOptions: OptionDef[];

  // -- Builders ---------------------------------------------------------------

  /** Build a local item from plan command options */
  buildPlanItem(options: Record<string, unknown>, group: string, existingItems: TLocal[]): TLocal;
  /** Build a payload for createRemote from create command options */
  buildCreatePayload(options: Record<string, unknown>): TLocal;
  /** Build an update payload from update command options */
  buildUpdatePayload(options: Record<string, unknown>): Record<string, unknown>;
  /** Extract list filter options for listRemote from commander options */
  buildListFilter?(options: Record<string, unknown>): Record<string, unknown>;
}
