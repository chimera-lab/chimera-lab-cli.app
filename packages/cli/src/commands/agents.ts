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
import { output, icons } from "../utils/console.js";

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
        process.stdout.write(JSON.stringify(agents, null, 2) + "\n");
        return;
      }

      if (agents.length === 0) {
        output.info("No agents found");
        return;
      }

      output.heading(`Agents (${agents.length})`);
      process.stdout.write("\n");

      for (const agent of agents) {
        process.stdout.write(`  ${icons.bullet} ${chalk.cyan(agent.name)}\n`);
        if (agent.description) {
          process.stdout.write(`    ${chalk.dim(agent.description)}\n`);
        }
        process.stdout.write(`    ${chalk.dim("File:")} ${agent.path}\n`);
        process.stdout.write("\n");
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
      process.stdout.write("\n");

      if (agent.description) {
        process.stdout.write(`  ${chalk.dim("Description:")} ${agent.description}\n`);
      }
      process.stdout.write(`  ${chalk.dim("File:")} ${agent.path}\n`);

      if (agent.frontmatter) {
        process.stdout.write("\n");
        process.stdout.write(`  ${chalk.dim("Frontmatter:")}\n`);
        for (const [key, value] of Object.entries(agent.frontmatter)) {
          process.stdout.write(`    ${key}: ${JSON.stringify(value)}\n`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to load agent");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * agents install - Install agent from organization
 */
agentsCommand
  .command("install <name>")
  .description("Install agent from organization templates")
  .action(async (name: string) => {
    const spinner = ora(`Installing agent: ${name}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath || !orgPath) {
        spinner.fail("Not in a valid repository");
        process.exit(1);
      }

      // Look for agent in org agents directory
      const { existsSync, copyFileSync, mkdirSync } = await import("fs");
      const { join } = await import("path");

      const orgAgentsDir = join(orgPath, ".github", "agents");
      const agentFile = join(orgAgentsDir, `${name}.agent.md`);

      if (!existsSync(agentFile)) {
        spinner.fail(`Agent not found in organization: ${name}`);
        process.exit(1);
      }

      const targetDir = join(repoPath, ".github", "agents");
      mkdirSync(targetDir, { recursive: true });

      const targetFile = join(targetDir, `${name}.agent.md`);
      copyFileSync(agentFile, targetFile);

      spinner.succeed(`Installed agent: ${name}`);
    } catch (error) {
      spinner.fail("Failed to install agent");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * agents update - Update agent from organization
 */
agentsCommand
  .command("update <name>")
  .description("Update agent from organization templates")
  .action(async (name: string) => {
    const spinner = ora(`Updating agent: ${name}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath || !orgPath) {
        spinner.fail("Not in a valid repository");
        process.exit(1);
      }

      const { existsSync, copyFileSync } = await import("fs");
      const { join } = await import("path");

      const orgAgentsDir = join(orgPath, ".github", "agents");
      const agentFile = join(orgAgentsDir, `${name}.agent.md`);
      const targetFile = join(repoPath, ".github", "agents", `${name}.agent.md`);

      if (!existsSync(agentFile)) {
        spinner.fail(`Agent not found in organization: ${name}`);
        process.exit(1);
      }

      if (!existsSync(targetFile)) {
        spinner.fail(`Agent not installed locally: ${name}`);
        process.exit(1);
      }

      copyFileSync(agentFile, targetFile);
      spinner.succeed(`Updated agent: ${name}`);
    } catch (error) {
      spinner.fail("Failed to update agent");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * agents validate - Validate agent documents
 */
agentsCommand
  .command("validate")
  .description("Validate agent documents")
  .argument("[name]", "Specific agent to validate")
  .action(async (name?: string) => {
    const spinner = ora("Validating agents...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const gitClient = new GitClient(repoPath);
      const ignore = await gitClient.getSubmoduleIgnorePatterns();
      const agents = discoverAgents(repoPath, { ignore });

      const toValidate = name
        ? agents.filter((a) => a.name.toLowerCase() === name.toLowerCase())
        : agents;

      if (toValidate.length === 0) {
        spinner.warn(name ? `Agent not found: ${name}` : "No agents found");
        return;
      }

      spinner.stop();

      let valid = 0;
      let invalid = 0;

      for (const agent of toValidate) {
        // Basic validation: check required fields
        const issues: string[] = [];

        if (!agent.name) {
          issues.push("Missing name");
        }
        if (!agent.description) {
          issues.push("Missing description");
        }

        if (issues.length === 0) {
          process.stdout.write(`${icons.check} ${chalk.green(agent.name)}: valid\n`);
          valid++;
        } else {
          process.stdout.write(`${icons.cross} ${chalk.red(agent.name)}: ${issues.join(", ")}\n`);
          invalid++;
        }
      }

      process.stdout.write("\n");
      output.info(`Valid: ${valid}, Invalid: ${invalid}`);

      if (invalid > 0) {
        process.exit(1);
      }
    } catch (error) {
      spinner.fail("Failed to validate agents");
      output.error(String(error));
      process.exit(1);
    }
  });
