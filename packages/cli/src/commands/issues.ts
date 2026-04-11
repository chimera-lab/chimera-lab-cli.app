/**
 * Issues command group
 *
 * Manage GitHub issues for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import {
  getPathResolver,
  getGitHubBackend,
  loadMetaCollection,
  saveMetaCollection,
  writeRepoCacheJson,
} from "@chimera-lab/services";
import {
  output,
  printTable,
  icons,
  exitWithError,
  failAndExit,
} from "../utils/console.js";
import { parseOpenClosedStateOption } from "../utils/state-options.js";

/**
 * Issue state for local tracking
 */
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

interface IssueCollection {
  local: IssueState[];
  synced: IssueState[];
}

function isIssueState(value: unknown): value is IssueState {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }

  const state = Reflect.get(value, "state");
  const status = Reflect.get(value, "status");
  const title = Reflect.get(value, "title");
  const labels = Reflect.get(value, "labels");

  return (
    (state === "open" || state === "closed") &&
    (status === "planned" || status === "synced" || status === "modified") &&
    typeof title === "string" &&
    Array.isArray(labels) &&
    labels.every((item) => typeof item === "string")
  );
}

function loadIssueCollection(repoPath: string): IssueCollection {
  const collection = loadMetaCollection(repoPath, "issues");
  return {
    local: collection.local.filter(isIssueState),
    synced: collection.synced.filter(isIssueState),
  };
}

function saveIssueCollection(repoPath: string, collection: IssueCollection): void {
  saveMetaCollection(repoPath, "issues", collection);
}

export const issuesCommand = new Command("issues").description(
  "Manage repository issues"
);

/**
 * issues list - List issues
 */
issuesCommand
  .command("list")
  .description("List repository issues")
  .option("-s, --state <state>", "Filter by state (open, closed, all)", "open")
  .option("-l, --labels <labels...>", "Filter by labels")
  .option("--local", "Show local planned issues only")
  .option("--json", "Output as JSON")
  .action(
    async (options: {
      state: string;
      labels?: string[];
      local?: boolean;
      json?: boolean;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        exitWithError("Not in a git repository");
      }

      if (options.local) {
        const collection = loadIssueCollection(repoPath);

        if (options.json) {
          console.log(JSON.stringify(collection.local, null, 2));
          return;
        }

        if (collection.local.length === 0) {
          output.info("No local issues found");
          return;
        }

        output.heading(`Local Issues (${collection.local.length})`);
        console.log();

        const headers = ["ID", "Title", "Status", "Labels"];
        const rows = collection.local.map((issue) => [
          String(issue.localId ?? "-"),
          issue.title.substring(0, 50) + (issue.title.length > 50 ? "..." : ""),
          chalk.yellow(issue.status),
          issue.labels.join(", "),
        ]);

        printTable(headers, rows, [6, 50, 10, 30]);
        return;
      }

      const spinner = ora("Fetching issues...").start();

      try {
        const backend = await getGitHubBackend(repoPath);
        const state = parseOpenClosedStateOption(options.state);
        const issues = await backend.listIssues({
          state,
          labels: options.labels,
        });

        spinner.stop();

        if (options.json) {
          console.log(JSON.stringify(issues, null, 2));
          return;
        }

        if (issues.length === 0) {
          output.info("No issues found");
          return;
        }

        output.heading(`Issues (${issues.length})`);
        console.log();

        const headers = ["#", "Title", "State", "Labels"];
        const rows = issues.map((issue) => [
          String(issue.number),
          issue.title.substring(0, 50) + (issue.title.length > 50 ? "..." : ""),
          issue.state === "open" ? chalk.green("open") : chalk.red("closed"),
          (issue.labels ?? []).join(", "),
        ]);

        printTable(headers, rows, [6, 50, 8, 30]);
      } catch (error) {
        spinner.fail("Failed to fetch issues");
        exitWithError(String(error));
      }
    }
  );

/**
 * issues info - Show issue details
 */
issuesCommand
  .command("info <number>")
  .description("Show issue details")
  .option("--json", "Output as JSON")
  .action(async (number: string, options: { json?: boolean }) => {
    const spinner = ora(`Fetching issue #${number}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      const issue = await backend.getIssue(parseInt(number, 10));

      spinner.stop();

      if (!issue) {
        exitWithError(`Issue #${number} not found`);
      }

      if (options.json) {
        console.log(JSON.stringify(issue, null, 2));
        return;
      }

      output.heading(`Issue #${issue.number}`);
      console.log();
      console.log(`  ${icons.bullet} Title: ${issue.title}`);
      console.log(`  ${icons.bullet} State: ${issue.state === "open" ? chalk.green("open") : chalk.red("closed")}`);
      console.log(`  ${icons.bullet} Labels: ${(issue.labels ?? []).join(", ") || chalk.dim("none")}`);
      if (issue.milestone) {
        console.log(`  ${icons.bullet} Milestone: ${issue.milestone}`);
      }
      if (issue.body) {
        console.log();
        console.log(chalk.dim("Body:"));
        console.log(issue.body);
      }
    } catch (error) {
      spinner.fail("Failed to fetch issue");
      exitWithError(String(error));
    }
  });

/**
 * issues plan - Plan a new issue locally
 */
issuesCommand
  .command("plan")
  .description("Plan a new issue locally (without creating on GitHub)")
  .requiredOption("-t, --title <title>", "Issue title")
  .option("-b, --body <body>", "Issue body")
  .option("-l, --labels <labels>", "Comma-separated labels")
  .option("-m, --milestone <milestone>", "Milestone name")
  .action(
    async (options: {
      title: string;
      body?: string;
      labels?: string;
      milestone?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        exitWithError("Not in a git repository");
      }

      const collection = loadIssueCollection(repoPath);

      const nextId = collection.local.reduce((max, i) => Math.max(max, i.localId ?? 0), 0) + 1;

      const issue: IssueState = {
        localId: nextId,
        title: options.title,
        body: options.body,
        state: "open",
        labels: options.labels ? options.labels.split(",").map(l => l.trim()) : [],
        milestone: options.milestone,
        status: "planned",
      };

      collection.local.push(issue);
      saveIssueCollection(repoPath, collection);

      output.success(`Planned issue #${nextId}: ${options.title}`);
      output.info("Use 'cmr repo issues push' to create on GitHub");
    }
  );

/**
 * issues create - Create an issue on GitHub
 */
issuesCommand
  .command("create")
  .description("Create a new issue on GitHub")
  .requiredOption("-t, --title <title>", "Issue title")
  .option("-b, --body <body>", "Issue body")
  .option("-l, --labels <labels...>", "Labels to apply")
  .option("-m, --milestone <milestone>", "Milestone name or number")
  .action(
    async (options: {
      title: string;
      body?: string;
      labels?: string[];
      milestone?: string;
    }) => {
      const spinner = ora("Creating issue...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const backend = await getGitHubBackend(repoPath);
        const issue = await backend.createIssue({
          title: options.title,
          body: options.body,
          labels: options.labels,
          milestone: options.milestone,
        });

        spinner.succeed(`Created issue #${issue.number}`);
      } catch (error) {
        spinner.fail("Failed to create issue");
        exitWithError(String(error));
      }
    }
  );

/**
 * issues push - Push planned issues to GitHub
 */
issuesCommand
  .command("push")
  .description("Push locally planned issues to GitHub")
  .option("-a, --all", "Push all planned issues")
  .option("-i, --id <id>", "Push specific issue by local ID")
  .action(async (options: { all?: boolean; id?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      exitWithError("Not in a git repository");
    }

    const collection = loadIssueCollection(repoPath);
    const planned = collection.local.filter(i => i.status === "planned");

    if (planned.length === 0) {
      output.info("No planned issues to push");
      return;
    }

    const toPush = options.id
      ? planned.filter(i => String(i.localId) === options.id)
      : options.all ? planned : planned.slice(0, 1);

    if (toPush.length === 0) {
      output.warning(`No issue found with ID ${options.id}`);
      return;
    }

    const spinner = ora(`Pushing ${toPush.length} issue(s)...`).start();

    try {
      const backend = await getGitHubBackend(repoPath);

      for (const issue of toPush) {
        const created = await backend.createIssue({
          title: issue.title,
          body: issue.body,
          labels: issue.labels,
          milestone: issue.milestone,
        });

        // Update local state
        issue.number = created.number;
        issue.status = "synced";
      }

      saveIssueCollection(repoPath, collection);
      spinner.succeed(`Pushed ${toPush.length} issue(s) to GitHub`);
    } catch (error) {
      spinner.fail("Failed to push issues");
      exitWithError(String(error));
    }
  });

/**
 * issues pull - Pull issues from GitHub to local state
 */
issuesCommand
  .command("pull")
  .description("Pull issues from GitHub to local state")
  .option("-s, --state <state>", "Filter by state (open, closed, all)", "open")
  .action(async (options: { state: string }) => {
    const spinner = ora("Pulling issues from GitHub...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      const state = parseOpenClosedStateOption(options.state);
      const issues = await backend.listIssues({ state });

      const collection = loadIssueCollection(repoPath);

      // Update synced list
      collection.synced = issues.map(i => ({
        number: i.number,
        title: i.title,
        body: i.body,
        state: i.state ?? "open",
        labels: i.labels ?? [],
        milestone: i.milestone,
        status: "synced" as const,
      }));

      saveIssueCollection(repoPath, collection);
      spinner.succeed(`Pulled ${issues.length} issues from GitHub`);
    } catch (error) {
      spinner.fail("Failed to pull issues");
      exitWithError(String(error));
    }
  });

/**
 * issues update - Update an issue
 */
issuesCommand
  .command("update <number>")
  .description("Update an issue")
  .option("-t, --title <title>", "New title")
  .option("-b, --body <body>", "New body")
  .option("-s, --state <state>", "New state (open, closed)")
  .option("-l, --labels <labels...>", "New labels")
  .action(
    async (
      number: string,
      options: {
        title?: string;
        body?: string;
        state?: string;
        labels?: string[];
      }
    ) => {
      const spinner = ora(`Updating issue #${number}...`).start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const backend = await getGitHubBackend(repoPath);
        const updateState =
          options.state === "open" || options.state === "closed" ? options.state : undefined;
        await backend.updateIssue(parseInt(number, 10), {
          title: options.title,
          body: options.body,
          state: updateState,
          labels: options.labels,
        });

        spinner.succeed(`Updated issue #${number}`);
      } catch (error) {
        spinner.fail("Failed to update issue");
        exitWithError(String(error));
      }
    }
  );

/**
 * issues close - Close an issue
 */
issuesCommand
  .command("close <number>")
  .description("Close an issue")
  .action(async (number: string) => {
    const spinner = ora(`Closing issue #${number}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      await backend.closeIssue(parseInt(number, 10));

      spinner.succeed(`Closed issue #${number}`);
    } catch (error) {
      spinner.fail("Failed to close issue");
      exitWithError(String(error));
    }
  });

/**
 * issues delete - Delete a local planned issue
 */
issuesCommand
  .command("delete <id>")
  .description("Delete a local planned issue")
  .action(async (id: string) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      exitWithError("Not in a git repository");
    }

    const collection = loadIssueCollection(repoPath);
    const index = collection.local.findIndex(i => String(i.localId) === id);

    if (index === -1) {
      output.warning(`No local issue found with ID ${id}`);
      return;
    }

    const issue = collection.local[index]!;
    collection.local.splice(index, 1);
    saveIssueCollection(repoPath, collection);

    output.success(`Deleted local issue #${id}: ${issue.title}`);
  });

/**
 * issues sync - Sync issues with local cache
 */
issuesCommand
  .command("sync")
  .description("Sync issues to local .chimera-lab/issues.json cache")
  .action(async () => {
    const spinner = ora("Syncing issues...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      const issues = await backend.listIssues({ state: undefined }); // all states

      const cachePath = writeRepoCacheJson(repoPath, "issues.json", issues);

      spinner.succeed(`Synced ${issues.length} issues to ${cachePath}`);
    } catch (error) {
      spinner.fail("Failed to sync issues");
      exitWithError(String(error));
    }
  });
