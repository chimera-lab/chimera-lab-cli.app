/**
 * Labels command group
 *
 * Manage GitHub labels for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, getGitHubBackend } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const labelsCommand = new Command("labels").description(
  "Manage repository labels"
);

/**
 * labels list - List labels
 */
labelsCommand
  .command("list")
  .description("List repository labels")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Fetching labels...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      const labels = await backend.listLabels();

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(labels, null, 2));
        return;
      }

      if (labels.length === 0) {
        output.info("No labels found");
        return;
      }

      output.heading(`Labels (${labels.length})`);
      console.log();

      for (const label of labels) {
        const color = label.color ? chalk.hex(`#${label.color}`)("●") : "●";
        console.log(`  ${color} ${label.name}`);
        if (label.description) {
          console.log(`    ${chalk.dim(label.description)}`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to fetch labels");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * labels create - Create a label
 */
labelsCommand
  .command("create")
  .description("Create a new label")
  .requiredOption("-n, --name <name>", "Label name")
  .option("-c, --color <color>", "Label color (hex without #)", "ededed")
  .option("-d, --description <description>", "Label description")
  .action(
    async (options: { name: string; color: string; description?: string }) => {
      const spinner = ora("Creating label...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        const backend = await getGitHubBackend(repoPath);
        const label = await backend.createLabel({
          name: options.name,
          color: options.color,
          description: options.description,
        });

        spinner.succeed(`Created label: ${label.name}`);
      } catch (error) {
        spinner.fail("Failed to create label");
        output.error(String(error));
        process.exit(1);
      }
    }
  );

/**
 * labels delete - Delete a label
 */
labelsCommand
  .command("delete <name>")
  .description("Delete a label")
  .action(async (name: string) => {
    const spinner = ora(`Deleting label: ${name}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      await backend.deleteLabel(name);

      spinner.succeed(`Deleted label: ${name}`);
    } catch (error) {
      spinner.fail("Failed to delete label");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * labels update - Update a label
 */
labelsCommand
  .command("update <name>")
  .description("Update an existing label")
  .option("-c, --color <color>", "New color (hex without #)")
  .option("-d, --description <description>", "New description")
  .option("--new-name <newName>", "Rename the label")
  .action(
    async (
      name: string,
      options: { color?: string; description?: string; newName?: string }
    ) => {
      const spinner = ora(`Updating label: ${name}...`).start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        const backend = await getGitHubBackend(repoPath);

        // Delete and recreate since backend doesn't have update method
        const labels = await backend.listLabels();
        const existing = labels.find((l) => l.name === name);

        if (!existing) {
          spinner.fail(`Label not found: ${name}`);
          process.exit(1);
        }

        await backend.deleteLabel(name);
        await backend.createLabel({
          name: options.newName ?? name,
          color: options.color ?? existing.color ?? "ededed",
          description: options.description ?? existing.description,
        });

        spinner.succeed(`Updated label: ${options.newName ?? name}`);
      } catch (error) {
        spinner.fail("Failed to update label");
        output.error(String(error));
        process.exit(1);
      }
    }
  );

/**
 * labels sync - Sync labels with local cache
 */
labelsCommand
  .command("sync")
  .description("Sync labels to local .chimera-lab/labels.json cache")
  .action(async () => {
    const spinner = ora("Syncing labels...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const backend = await getGitHubBackend(repoPath);
      const labels = await backend.listLabels();

      // Save to local cache
      const { writeFileSync, mkdirSync } = await import("fs");
      const { join } = await import("path");

      const cacheDir = join(repoPath, ".chimera-lab");
      mkdirSync(cacheDir, { recursive: true });

      const cachePath = join(cacheDir, "labels.json");
      writeFileSync(cachePath, JSON.stringify(labels, null, 2));

      spinner.succeed(`Synced ${labels.length} labels to ${cachePath}`);
    } catch (error) {
      spinner.fail("Failed to sync labels");
      output.error(String(error));
      process.exit(1);
    }
  });
