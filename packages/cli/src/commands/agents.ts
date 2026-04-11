/**
 * Agents command group (under docs)
 *
 * Manage AI agent documents.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { discoverAgents } from "@chimera-lab/documents";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const agentsCommand = new Command("agents").description(
  "Manage AI agent documents"
);

/**
 * agents list - List agents
 */
agentsCommand
  .command("list")
  .description("List all agent documents")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Discovering agents...").start();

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

      const agents = discoverAgents(repoPath, { ignore });

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(agents, null, 2));
        return;
      }

      if (agents.length === 0) {
        output.info("No agents found");
        return;
      }

      output.heading(`Agents (${agents.length})`);
      console.log();

      for (const agent of agents) {
        console.log(`  ${icons.bullet} ${chalk.cyan(agent.name)}`);
        if (agent.description) {
          console.log(`    ${chalk.dim(agent.description)}`);
        }
        console.log(`    ${chalk.dim("File:")} ${agent.path}`);
        console.log();
      }
    } catch (error) {
      spinner.fail("Failed to discover agents");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * agents show - Show agent details
 */
agentsCommand
  .command("show <name>")
  .description("Show agent details")
  .action(async (name: string) => {
    const spinner = ora("Loading agent...").start();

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

      const agents = discoverAgents(repoPath, { ignore });
      const agent = agents.find(
        (a) => a.name.toLowerCase() === name.toLowerCase()
      );

      spinner.stop();

      if (!agent) {
        output.error(`Agent not found: ${name}`);
        process.exit(1);
      }

      output.heading(agent.name);
      console.log();

      if (agent.description) {
        console.log(`  ${chalk.dim("Description:")} ${agent.description}`);
      }
      console.log(`  ${chalk.dim("File:")} ${agent.path}`);

      if (agent.frontmatter) {
        console.log();
        console.log(`  ${chalk.dim("Frontmatter:")}`);
        for (const [key, value] of Object.entries(agent.frontmatter)) {
          console.log(`    ${key}: ${JSON.stringify(value)}`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to load agent");
      output.error(String(error));
      process.exit(1);
    }
  });
