/**
 * wd (working directory) command
 *
 * Navigate to repository directories.
 */

import { Command } from "commander";
import chalk from "chalk";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { output, icons } from "../utils/console.js";

export const wdCommand = new Command("wd").description(
  "Working directory navigation"
);

/**
 * wd - Show current working directory info
 */
wdCommand
  .command("show", { isDefault: true })
  .description("Show current repository info")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    output.heading("Working Directory");
    console.log();

    console.log(`  ${icons.bullet} Current: ${process.cwd()}`);
    console.log(`  ${icons.bullet} Repository: ${repoPath ?? chalk.dim("(none)")}`);
    console.log(`  ${icons.bullet} Organization: ${orgPath ?? chalk.dim("(none)")}`);
  });

/**
 * wd list - List repositories for navigation
 */
wdCommand
  .command("list")
  .description("List repositories (for navigation)")
  .option("-s, --suffix <suffix>", "Filter by suffix")
  .action(async (options: { suffix?: string }) => {
    const service = getOrgService();
    let repos = await service.getAllRepos();

    if (options.suffix) {
      repos = repos.filter((r) => r.suffix === options.suffix);
    }

    output.heading("Repositories");
    console.log();

    for (const repo of repos) {
      const suffix = repo.suffix ? chalk.dim(` (${repo.suffix})`) : "";
      console.log(`  ${icons.bullet} ${repo.name}${suffix}`);
      console.log(`    ${chalk.dim(repo.path)}`);
    }
  });

/**
 * wd path - Get path to a repository
 */
wdCommand
  .command("path <name>")
  .description("Get path to a repository")
  .action(async (name: string) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();

    const repo = repos.find(
      (r) => r.name.toLowerCase() === name.toLowerCase()
    );

    if (!repo) {
      output.error(`Repository not found: ${name}`);
      process.exit(1);
    }

    // Output just the path for shell integration
    console.log(repo.path);
  });
