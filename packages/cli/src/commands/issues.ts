/**
 * Issues command group
 *
 * Manage GitHub issues for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, getGitHubBackend } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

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
  .option("--json", "Output as JSON")
  .action(
    async (options: {
      state: string;
      labels?: string[];
      json?: boolean;
    }) => {
      const spinner = ora("Fetching issues...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        const backend = await getGitHubBackend(repoPath);
        const state = options.state === "all" ? undefined : (options.state as "open" | "closed");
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
        output.error(String(error));
        process.exit(1);
      }
    }
  );

/**
 * issues create - Create an issue
 */
issuesCommand
  .command("create")
  .description("Create a new issue")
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
          spinner.fail("Not in a git repository");
          process.exit(1);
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
        output.error(String(error));
        process.exit(1);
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
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      await backend.closeIssue(parseInt(number, 10));

      spinner.succeed(`Closed issue #${number}`);
    } catch (error) {
      spinner.fail("Failed to close issue");
      output.error(String(error));
      process.exit(1);
    }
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
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      const issues = await backend.listIssues({ state: undefined }); // all states

      // Save to local cache
      const { writeFileSync, mkdirSync } = await import("fs");
      const { join } = await import("path");

      const cacheDir = join(repoPath, ".chimera-lab");
      mkdirSync(cacheDir, { recursive: true });

      const cachePath = join(cacheDir, "issues.json");
      writeFileSync(cachePath, JSON.stringify(issues, null, 2));

      spinner.succeed(`Synced ${issues.length} issues to ${cachePath}`);
    } catch (error) {
      spinner.fail("Failed to sync issues");
      output.error(String(error));
      process.exit(1);
    }
  });
