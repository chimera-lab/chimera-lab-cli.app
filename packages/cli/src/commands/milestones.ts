/**
 * Milestones command group
 *
 * Manage GitHub milestones for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, getGitHubBackend } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const milestonesCommand = new Command("milestones").description(
  "Manage repository milestones"
);

/**
 * milestones list - List milestones
 */
milestonesCommand
  .command("list")
  .description("List repository milestones")
  .option("-s, --state <state>", "Filter by state (open, closed, all)", "open")
  .option("--json", "Output as JSON")
  .action(async (options: { state: string; json?: boolean }) => {
    const spinner = ora("Fetching milestones...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      const state = options.state === "all" ? undefined : (options.state as "open" | "closed");
      const milestones = await backend.listMilestones(state);

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(milestones, null, 2));
        return;
      }

      if (milestones.length === 0) {
        output.info("No milestones found");
        return;
      }

      output.heading(`Milestones (${milestones.length})`);
      console.log();

      const headers = ["#", "Title", "State", "Due"];
      const rows = milestones.map((m) => {
        const due = m.dueOn ? new Date(m.dueOn).toLocaleDateString() : "-";
        return [
          String(m.number ?? "-"),
          m.title,
          m.state === "open" ? chalk.green("open") : chalk.red("closed"),
          due,
        ];
      });

      printTable(headers, rows, [6, 40, 8, 12]);
    } catch (error) {
      spinner.fail("Failed to fetch milestones");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * milestones create - Create a milestone
 */
milestonesCommand
  .command("create")
  .description("Create a new milestone")
  .requiredOption("-t, --title <title>", "Milestone title")
  .option("-d, --description <description>", "Milestone description")
  .option("--due <date>", "Due date (YYYY-MM-DD)")
  .action(
    async (options: { title: string; description?: string; due?: string }) => {
      const spinner = ora("Creating milestone...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        const backend = await getGitHubBackend(repoPath);
        const milestone = await backend.createMilestone({
          number: 0, // Will be assigned by API
          title: options.title,
          description: options.description,
          dueOn: options.due,
          state: "open",
        });

        spinner.succeed(`Created milestone #${milestone.number}: ${milestone.title}`);
      } catch (error) {
        spinner.fail("Failed to create milestone");
        output.error(String(error));
        process.exit(1);
      }
    }
  );

/**
 * milestones close - Close a milestone
 */
milestonesCommand
  .command("close <number>")
  .description("Close a milestone")
  .action(async (number: string) => {
    const spinner = ora(`Closing milestone #${number}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      await backend.closeMilestone(parseInt(number, 10));

      spinner.succeed(`Closed milestone #${number}`);
    } catch (error) {
      spinner.fail("Failed to close milestone");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * milestones update - Update a milestone
 */
milestonesCommand
  .command("update <number>")
  .description("Update a milestone")
  .option("-t, --title <title>", "New title")
  .option("-d, --description <description>", "New description")
  .option("--due <date>", "New due date (YYYY-MM-DD)")
  .action(
    async (
      number: string,
      options: { title?: string; description?: string; due?: string }
    ) => {
      const spinner = ora(`Updating milestone #${number}...`).start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        // Note: Backend doesn't have updateMilestone, would need to use GitHub API directly
        // For now, log the planned update
        spinner.info(
          `Update milestone #${number}: title=${options.title}, due=${options.due}`
        );
        output.warning("Milestone update requires direct API call (not yet implemented)");
      } catch (error) {
        spinner.fail("Failed to update milestone");
        output.error(String(error));
        process.exit(1);
      }
    }
  );

/**
 * milestones delete - Delete a milestone
 */
milestonesCommand
  .command("delete <number>")
  .description("Delete a milestone")
  .action(async (number: string) => {
    const spinner = ora(`Deleting milestone #${number}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      // Note: Backend doesn't have deleteMilestone
      spinner.info(`Delete milestone #${number}`);
      output.warning("Milestone delete requires direct API call (not yet implemented)");
    } catch (error) {
      spinner.fail("Failed to delete milestone");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * milestones sync - Sync milestones with local cache
 */
milestonesCommand
  .command("sync")
  .description("Sync milestones to local .chimera-lab/milestones.json cache")
  .action(async () => {
    const spinner = ora("Syncing milestones...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      const milestones = await backend.listMilestones();

      // Save to local cache
      const { writeFileSync, mkdirSync } = await import("fs");
      const { join } = await import("path");

      const cacheDir = join(repoPath, ".chimera-lab");
      mkdirSync(cacheDir, { recursive: true });

      const cachePath = join(cacheDir, "milestones.json");
      writeFileSync(cachePath, JSON.stringify(milestones, null, 2));

      spinner.succeed(`Synced ${milestones.length} milestones to ${cachePath}`);
    } catch (error) {
      spinner.fail("Failed to sync milestones");
      output.error(String(error));
      process.exit(1);
    }
  });
