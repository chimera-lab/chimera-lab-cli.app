/**
 * Prompts command group (under docs)
 *
 * Manage prompt template documents.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { discoverPrompts } from "@chimera-lab/documents";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const promptsCommand = new Command("prompts").description(
  "Manage prompt template documents"
);

/**
 * prompts list - List prompts
 */
promptsCommand
  .command("list")
  .description("List all prompt documents")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Discovering prompts...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      // Exclude submodules
      const gitClient = new GitClient(repoPath);
      const ignore = await gitClient.getSubmoduleIgnorePatterns();

      const prompts = discoverPrompts(repoPath, { ignore });

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(prompts, null, 2));
        return;
      }

      if (prompts.length === 0) {
        output.info("No prompts found");
        return;
      }

      output.heading(`Prompts (${prompts.length})`);
      console.log();

      for (const prompt of prompts) {
        console.log(`  ${icons.bullet} ${chalk.cyan(prompt.name)}`);
        if (prompt.description) {
          console.log(`    ${chalk.dim(prompt.description)}`);
        }
        if (prompt.agent) {
          console.log(`    ${chalk.dim("Agent:")} ${prompt.agent}`);
        }
        console.log(`    ${chalk.dim("File:")} ${prompt.path}`);
        console.log();
      }
    } catch (error) {
      spinner.fail("Failed to discover prompts");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * prompts show - Show prompt details
 */
promptsCommand
  .command("show <name>")
  .description("Show prompt details")
  .action(async (name: string) => {
    const spinner = ora("Loading prompt...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      // Exclude submodules
      const gitClient = new GitClient(repoPath);
      const ignore = await gitClient.getSubmoduleIgnorePatterns();

      const prompts = discoverPrompts(repoPath, { ignore });
      const prompt = prompts.find(
        (p) => p.name.toLowerCase() === name.toLowerCase()
      );

      spinner.stop();

      if (!prompt) {
        output.error(`Prompt not found: ${name}`);
        process.exit(1);
      }

      output.heading(prompt.name);
      console.log();

      if (prompt.description) {
        console.log(`  ${chalk.dim("Description:")} ${prompt.description}`);
      }
      if (prompt.agent) {
        console.log(`  ${chalk.dim("Agent:")} ${prompt.agent}`);
      }
      console.log(`  ${chalk.dim("File:")} ${prompt.path}`);

      if (prompt.frontmatter) {
        console.log();
        console.log(`  ${chalk.dim("Frontmatter:")}`);
        for (const [key, value] of Object.entries(prompt.frontmatter)) {
          console.log(`    ${key}: ${JSON.stringify(value)}`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to load prompt");
      output.error(String(error));
      process.exit(1);
    }
  });
