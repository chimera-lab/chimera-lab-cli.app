/**
 * Org command group
 *
 * Commands: list, tree, stats
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";

export const orgCommand = new Command("org").description(
  "Organization and repository management"
);

/**
 * org list - List repositories
 */
orgCommand
  .command("list")
  .description("List all repositories in organization")
  .option("-s, --suffix <suffix>", "Filter by suffix (.topic, .app, etc.)")
  .option("-p, --pattern <pattern>", "Filter by name pattern")
  .option("--json", "Output as JSON")
  .option("-t, --templates", "Include template repositories")
  .action(
    async (options: {
      suffix?: string;
      pattern?: string;
      json?: boolean;
      templates?: boolean;
    }) => {
      const spinner = ora("Discovering repositories...").start();

      const service = getOrgService();

      let repos = await service.getAllRepos();

      // Apply filters
      if (options.suffix) {
        repos = repos.filter((r) => r.suffix === options.suffix);
      }
      if (options.pattern) {
        const regex = new RegExp(options.pattern);
        repos = repos.filter((r) => regex.test(r.name));
      }
      if (!options.templates) {
        repos = repos.filter((r) => !r.isTemplate);
      }

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(repos, null, 2));
        return;
      }

      if (repos.length === 0) {
        output.warning("No repositories found");
        return;
      }

      output.heading(`Repositories (${repos.length})`);
      console.log();

      const headers = ["Name", "Suffix", "Level", "Path"];
      const rows = repos.map((repo) => [
        repo.name,
        repo.suffix ?? "-",
        String(repo.level),
        repo.path.replace(process.cwd() + "/", ""),
      ]);

      printTable(headers, rows, [30, 12, 6, 50]);
    }
  );

/**
 * org tree - Display repository tree
 */
orgCommand
  .command("tree")
  .description("Display repository hierarchy as tree")
  .action(async () => {
    const spinner = ora("Building tree...").start();

    const service = getOrgService();
    const repos = await service.getAllRepos();

    spinner.stop();

    if (repos.length === 0) {
      output.warning("No repositories found");
      return;
    }

    const config = await service.getOrgConfig();
    output.heading(config?.name ?? "Organization");
    console.log();

    // Group by level
    const byLevel = new Map<number, typeof repos>();
    for (const repo of repos) {
      const level = byLevel.get(repo.level) ?? [];
      level.push(repo);
      byLevel.set(repo.level, level);
    }

    // Display tree
    const levels = Array.from(byLevel.keys()).sort();
    for (const level of levels) {
      const levelRepos = byLevel.get(level) ?? [];
      for (const repo of levelRepos) {
        const indent = "  ".repeat(level);
        const icon = repo.isTemplate ? "📦" : repo.suffix === ".topic" ? "📚" : "📁";
        const suffix = repo.suffix ? chalk.dim(` (${repo.suffix})`) : "";
        console.log(`${indent}${icon} ${repo.name}${suffix}`);
      }
    }
  });

/**
 * org topic - List topic repositories
 */
orgCommand
  .command("topic")
  .description("List topic repositories with hierarchy")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Discovering topic repositories...").start();

    const service = getOrgService();
    const repos = await service.getAllRepos();
    const topicRepos = repos.filter((r) => r.suffix === ".topic");

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify(topicRepos, null, 2));
      return;
    }

    if (topicRepos.length === 0) {
      output.warning("No topic repositories found");
      return;
    }

    output.heading(`Topic Repositories (${topicRepos.length})`);
    console.log();

    const headers = ["Name", "Level", "Path"];
    const rows = topicRepos.map((repo) => [
      repo.name.replace(".topic", ""),
      String(repo.level),
      repo.path.replace(process.cwd() + "/", ""),
    ]);

    printTable(headers, rows, [40, 6, 50]);
  });

/**
 * org stats - Show organization statistics
 */
orgCommand
  .command("stats")
  .description("Show organization statistics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Calculating statistics...").start();

    const service = getOrgService();
    const stats = await service.getStats();

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify(stats, null, 2));
      return;
    }

    output.heading("Organization Statistics");
    console.log();

    console.log(`  ${icons.bullet} Total repositories: ${chalk.bold(stats.totalRepos)}`);
    console.log(`  ${icons.bullet} Templates: ${chalk.bold(stats.templateCount)}`);
    console.log();

    // By suffix
    output.heading("By Suffix");
    for (const [suffix, count] of Object.entries(stats.bySuffix)) {
      console.log(`  ${icons.bullet} ${suffix}: ${count}`);
    }
    console.log();

    // By level
    output.heading("By Level");
    for (const [level, count] of Object.entries(stats.byLevel)) {
      console.log(`  ${icons.bullet} Level ${level}: ${count}`);
    }
  });
