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
import { output, icons } from "../utils/console.js";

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
        process.stdout.write(JSON.stringify(prompts, null, 2) + "\n");
        return;
      }

      if (prompts.length === 0) {
        output.info("No prompts found");
        return;
      }

      output.heading(`Prompts (${prompts.length})`);
      process.stdout.write("\n");

      for (const prompt of prompts) {
        process.stdout.write(`  ${icons.bullet} ${chalk.cyan(prompt.name)}\n`);
        if (prompt.description) {
          process.stdout.write(`    ${chalk.dim(prompt.description)}\n`);
        }
        if (prompt.agent) {
          process.stdout.write(`    ${chalk.dim("Agent:")} ${prompt.agent}\n`);
        }
        process.stdout.write(`    ${chalk.dim("File:")} ${prompt.path}\n`);
        process.stdout.write("\n");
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
      process.stdout.write("\n");

      if (prompt.description) {
        process.stdout.write(`  ${chalk.dim("Description:")} ${prompt.description}\n`);
      }
      if (prompt.agent) {
        process.stdout.write(`  ${chalk.dim("Agent:")} ${prompt.agent}\n`);
      }
      process.stdout.write(`  ${chalk.dim("File:")} ${prompt.path}\n`);

      if (prompt.frontmatter) {
        process.stdout.write("\n");
        process.stdout.write(`  ${chalk.dim("Frontmatter:")}\n`);
        for (const [key, value] of Object.entries(prompt.frontmatter)) {
          process.stdout.write(`    ${key}: ${JSON.stringify(value)}\n`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to load prompt");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * prompts install - Install prompt from organization
 */
promptsCommand
  .command("install <name>")
  .description("Install prompt from organization templates")
  .action(async (name: string) => {
    const spinner = ora(`Installing prompt: ${name}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath || !orgPath) {
        spinner.fail("Not in a valid repository");
        process.exit(1);
      }

      const { existsSync, copyFileSync, mkdirSync } = await import("fs");
      const { join } = await import("path");

      const orgPromptsDir = join(orgPath, ".github", "prompts");
      const promptFile = join(orgPromptsDir, `${name}.prompt.md`);

      if (!existsSync(promptFile)) {
        spinner.fail(`Prompt not found in organization: ${name}`);
        process.exit(1);
      }

      const targetDir = join(repoPath, ".github", "prompts");
      mkdirSync(targetDir, { recursive: true });

      const targetFile = join(targetDir, `${name}.prompt.md`);
      copyFileSync(promptFile, targetFile);

      spinner.succeed(`Installed prompt: ${name}`);
    } catch (error) {
      spinner.fail("Failed to install prompt");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * prompts update - Update prompt from organization
 */
promptsCommand
  .command("update <name>")
  .description("Update prompt from organization templates")
  .action(async (name: string) => {
    const spinner = ora(`Updating prompt: ${name}...`).start();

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

      const orgPromptsDir = join(orgPath, ".github", "prompts");
      const promptFile = join(orgPromptsDir, `${name}.prompt.md`);
      const targetFile = join(repoPath, ".github", "prompts", `${name}.prompt.md`);

      if (!existsSync(promptFile)) {
        spinner.fail(`Prompt not found in organization: ${name}`);
        process.exit(1);
      }

      if (!existsSync(targetFile)) {
        spinner.fail(`Prompt not installed locally: ${name}`);
        process.exit(1);
      }

      copyFileSync(promptFile, targetFile);
      spinner.succeed(`Updated prompt: ${name}`);
    } catch (error) {
      spinner.fail("Failed to update prompt");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * prompts validate - Validate prompt documents
 */
promptsCommand
  .command("validate")
  .description("Validate prompt documents")
  .argument("[name]", "Specific prompt to validate")
  .action(async (name?: string) => {
    const spinner = ora("Validating prompts...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const gitClient = new GitClient(repoPath);
      const ignore = await gitClient.getSubmoduleIgnorePatterns();
      const prompts = discoverPrompts(repoPath, { ignore });

      const toValidate = name
        ? prompts.filter((p) => p.name.toLowerCase() === name.toLowerCase())
        : prompts;

      if (toValidate.length === 0) {
        spinner.warn(name ? `Prompt not found: ${name}` : "No prompts found");
        return;
      }

      spinner.stop();

      let valid = 0;
      let invalid = 0;

      for (const prompt of toValidate) {
        const issues: string[] = [];

        if (!prompt.name) {
          issues.push("Missing name");
        }
        if (!prompt.description) {
          issues.push("Missing description");
        }

        if (issues.length === 0) {
          process.stdout.write(`${icons.check} ${chalk.green(prompt.name)}: valid\n`);
          valid++;
        } else {
          process.stdout.write(`${icons.cross} ${chalk.red(prompt.name)}: ${issues.join(", ")}\n`);
          invalid++;
        }
      }

      process.stdout.write("\n");
      output.info(`Valid: ${valid}, Invalid: ${invalid}`);

      if (invalid > 0) {
        process.exit(1);
      }
    } catch (error) {
      spinner.fail("Failed to validate prompts");
      output.error(String(error));
      process.exit(1);
    }
  });
