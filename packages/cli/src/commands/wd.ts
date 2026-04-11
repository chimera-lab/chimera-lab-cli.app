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

/**
 * wd org - Get organization root path
 */
wdCommand
  .command("org")
  .description("Get organization root path")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    // Output just the path for shell integration
    console.log(orgPath);
  });

/**
 * wd repo - Get current repository root path
 */
wdCommand
  .command("repo")
  .description("Get current repository root path")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    // Output just the path for shell integration
    console.log(repoPath);
  });

/**
 * wd goto - Go to a repository (outputs cd command)
 */
wdCommand
  .command("goto <name>")
  .description("Output cd command to navigate to repository")
  .action(async (name: string) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();

    // Fuzzy match: check if name is contained in repo name
    let repo = repos.find(
      (r) => r.name.toLowerCase() === name.toLowerCase()
    );

    if (!repo) {
      // Try partial match
      repo = repos.find(
        (r) => r.name.toLowerCase().includes(name.toLowerCase())
      );
    }

    if (!repo) {
      output.error(`Repository not found: ${name}`);
      console.log();
      output.info("Available repositories:");
      for (const r of repos.slice(0, 10)) {
        console.log(`  - ${r.name}`);
      }
      process.exit(1);
    }

    // Output the cd command for shell integration
    // User can integrate with: eval "$(cmr wd goto <name>)"
    console.log(`cd ${repo.path}`);
  });
