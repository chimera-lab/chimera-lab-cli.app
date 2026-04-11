/**
 * Skills command group (under docs)
 *
 * Manage skill documents.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { discoverSkills } from "@chimera-lab/documents";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const skillsCommand = new Command("skills").description(
  "Manage skill documents"
);

/**
 * skills list - List skills
 */
skillsCommand
  .command("list")
  .description("List all skill documents")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Discovering skills...").start();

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

      const skills = discoverSkills(repoPath, { ignore });

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(skills, null, 2));
        return;
      }

      if (skills.length === 0) {
        output.info("No skills found");
        return;
      }

      output.heading(`Skills (${skills.length})`);
      console.log();

      for (const skill of skills) {
        console.log(`  ${icons.bullet} ${chalk.cyan(skill.name)}`);
        if (skill.description) {
          console.log(`    ${chalk.dim(skill.description)}`);
        }
        console.log(`    ${chalk.dim("Folder:")} ${skill.folderPath}`);
        console.log();
      }
    } catch (error) {
      spinner.fail("Failed to discover skills");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * skills show - Show skill details
 */
skillsCommand
  .command("show <name>")
  .description("Show skill details")
  .action(async (name: string) => {
    const spinner = ora("Loading skill...").start();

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

      const skills = discoverSkills(repoPath, { ignore });
      const skill = skills.find(
        (s) => s.name.toLowerCase() === name.toLowerCase()
      );

      spinner.stop();

      if (!skill) {
        output.error(`Skill not found: ${name}`);
        process.exit(1);
      }

      output.heading(skill.name);
      console.log();

      if (skill.description) {
        console.log(`  ${chalk.dim("Description:")} ${skill.description}`);
      }
      console.log(`  ${chalk.dim("Folder:")} ${skill.folderPath}`);
      console.log(`  ${chalk.dim("File:")} ${skill.path}`);

      if (skill.frontmatter) {
        console.log();
        console.log(`  ${chalk.dim("Frontmatter:")}`);
        for (const [key, value] of Object.entries(skill.frontmatter)) {
          console.log(`    ${key}: ${JSON.stringify(value)}`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to load skill");
      output.error(String(error));
      process.exit(1);
    }
  });
