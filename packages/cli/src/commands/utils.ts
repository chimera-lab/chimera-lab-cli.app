/**
 * Utils command group
 *
 * Utility commands: cache, metric, graph
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { discoverAll, getDocumentCounts } from "@chimera-lab/documents";
import { output, printTable, icons } from "../utils/console.js";

export const utilsCommand = new Command("utils").description(
  "Utility commands"
);

// Cache subcommand group
const cacheCommand = new Command("cache").description("Cache management");

cacheCommand
  .command("clear")
  .description("Clear all caches")
  .action(() => {
    // Clear any singleton caches
    const service = getOrgService();
    service.clearCache();
    output.success("Cache cleared");
  });

cacheCommand
  .command("status")
  .description("Show cache status")
  .action(() => {
    output.heading("Cache Status");
    console.log();
    console.log(`  ${icons.info} AST cache: in-memory (session)`);
    console.log(`  ${icons.info} Org cache: in-memory (session)`);
  });

utilsCommand.addCommand(cacheCommand);

// Metric subcommand group
const metricCommand = new Command("metric").description("Statistical metrics");

metricCommand
  .command("docs")
  .description("Show document metrics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Calculating metrics...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const counts = getDocumentCounts(repoPath);

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(counts, null, 2));
        return;
      }

      output.heading("Document Metrics");
      console.log();

      const total = Object.values(counts).reduce((a, b) => a + b, 0);
      console.log(`  ${icons.bullet} Total documents: ${chalk.bold(total)}`);
      console.log();

      for (const [type, count] of Object.entries(counts)) {
        console.log(`  ${icons.bullet} ${type}: ${count}`);
      }
    } catch (error) {
      spinner.fail("Failed to calculate metrics");
      output.error(String(error));
      process.exit(1);
    }
  });

metricCommand
  .command("repo")
  .description("Show repository metrics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Calculating metrics...").start();

    try {
      const service = getOrgService();
      const stats = await service.getStats();

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(stats, null, 2));
        return;
      }

      output.heading("Repository Metrics");
      console.log();

      console.log(`  ${icons.bullet} Total repos: ${chalk.bold(stats.totalRepos)}`);
      console.log(`  ${icons.bullet} Templates: ${stats.templateCount}`);
      console.log();

      output.heading("By Suffix");
      for (const [suffix, count] of Object.entries(stats.bySuffix)) {
        console.log(`  ${icons.bullet} ${suffix}: ${count}`);
      }
    } catch (error) {
      spinner.fail("Failed to calculate metrics");
      output.error(String(error));
      process.exit(1);
    }
  });

utilsCommand.addCommand(metricCommand);

// Graph subcommand group (placeholder for now)
const graphCommand = new Command("graph").description("Visual graph generation");

graphCommand
  .command("repo")
  .description("Generate repository relationship graph")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const spinner = ora("Generating graph...").start();

    try {
      const service = getOrgService();
      const repos = await service.getAllRepos();

      spinner.stop();

      if (options.format === "tree") {
        output.heading("Repository Graph");
        console.log();

        // Simple tree representation
        for (const repo of repos) {
          const indent = "  ".repeat(repo.level);
          const icon = repo.isTemplate ? "📦" : "📁";
          console.log(`${indent}${icon} ${repo.name}`);
        }
      } else if (options.format === "dot") {
        // DOT format for Graphviz
        console.log("digraph repos {");
        console.log("  rankdir=LR;");
        for (const repo of repos) {
          console.log(`  "${repo.name}";`);
        }
        console.log("}");
      }
    } catch (error) {
      spinner.fail("Failed to generate graph");
      output.error(String(error));
      process.exit(1);
    }
  });

graphCommand
  .command("agents")
  .description("Generate agent relationship graph")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const spinner = ora("Generating graph...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const docs = discoverAll(repoPath);

      spinner.stop();

      if (options.format === "tree") {
        output.heading("Agent Graph");
        console.log();

        for (const agent of docs.agents) {
          console.log(`  🤖 ${agent.name}`);
        }

        console.log();
        output.heading("Skills");
        for (const skill of docs.skills) {
          console.log(`  📚 ${skill.name}`);
        }

        console.log();
        output.heading("Prompts");
        for (const prompt of docs.prompts) {
          console.log(`  📝 ${prompt.name}`);
        }
      } else if (options.format === "dot") {
        console.log("digraph agents {");
        console.log("  rankdir=TB;");
        for (const agent of docs.agents) {
          console.log(`  "${agent.name}" [shape=box];`);
        }
        console.log("}");
      }
    } catch (error) {
      spinner.fail("Failed to generate graph");
      output.error(String(error));
      process.exit(1);
    }
  });

utilsCommand.addCommand(graphCommand);
