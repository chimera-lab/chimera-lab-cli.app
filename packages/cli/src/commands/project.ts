/**
 * Project command group
 *
 * Commands: list, show, tree
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, SettingsService } from "@chimera-lab/services";
import { output, printTable, icons, exitWithError } from "../utils/console.js";
import {
  renderMarkdownTable,
  renderMarkdownCard,
} from "../utils/markdown-formatter.js";

export const projectCommand = new Command("project").description(
  "Project management and discovery"
);

/**
 * project list - List all projects
 */
projectCommand
  .command("list")
  .description("List all projects in organization")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (options: { output?: string; json?: boolean }) => {
      const spinner = ora("Discovering projects...").start();

      const service = getOrgService();
      const repos = await service.getReposByFilter({ suffix: ".project" });

      // Load metadata for each project
      const projects = repos.map((repo) => {
        const meta = new SettingsService(repo.path).loadMetadata();
        return {
          name: repo.name.replace(/\.project$/, ""),
          description: meta?.description ?? "",
          tags: meta?.tags?.join(", ") ?? "",
          path: repo.path,
          repo,
          meta,
        };
      });

      spinner.stop();

      const format = options.json ? "json" : (options.output ?? "table");

      switch (format) {
        case "json":
          console.log(JSON.stringify(projects.map(p => ({ ...p.repo, metadata: p.meta })), null, 2));
          break;

        case "md": {
          if (projects.length === 0) {
            console.log("_No projects found._");
            break;
          }
          const headers = ["Name", "Description", "Tags"];
          const rows = projects.map((p) => [p.name, p.description, p.tags]);
          console.log(renderMarkdownTable(headers, rows));
          break;
        }

        case "table":
        default: {
          if (projects.length === 0) {
            output.warning("No projects found");
            return;
          }

          output.heading(`Projects (${projects.length})`);
          console.log();

          const headers = ["Name", "Description", "Tags"];
          const rows = projects.map((p) => [p.name, p.description, p.tags]);
          printTable(headers, rows, [30, 40, 30]);
          break;
        }
      }
    }
  );

/**
 * project show - Show project details
 */
projectCommand
  .command("show")
  .description("Show details for a specific project")
  .argument("<name>", "Project name (with or without .project suffix)")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (
      name: string,
      options: { output?: string; json?: boolean }
    ) => {
      const spinner = ora("Loading project...").start();

      const service = getOrgService();
      const repos = await service.getReposByFilter({ suffix: ".project" });

      // Match by name with or without suffix
      const normalizedName = name.replace(/\.project$/, "");
      const projectRepo = repos.find(
        (r) => r.name === `${normalizedName}.project` || r.name === normalizedName
      );

      if (!projectRepo) {
        spinner.stop();
        exitWithError(`Project not found: ${name}`);
      }

      const meta = new SettingsService(projectRepo.path).loadMetadata();

      // Find member repos (repos under the project's path)
      const allRepos = await service.getAllRepos();
      const memberRepos = allRepos.filter(
        (r) => r.path !== projectRepo.path && r.path.startsWith(projectRepo.path + "/")
      );

      spinner.stop();

      const format = options.json ? "json" : (options.output ?? "table");

      const fields = [
        { label: "Name", value: normalizedName },
        { label: "Description", value: meta?.description ?? "-" },
        { label: "Tags", value: meta?.tags?.join(", ") ?? "-" },
        { label: "Template", value: projectRepo.template ?? "-" },
        { label: "Path", value: projectRepo.path.replace(process.cwd() + "/", "") },
        { label: "Members", value: memberRepos.length > 0 ? memberRepos.map((r) => r.name).join(", ") : "-" },
      ];

      switch (format) {
        case "json":
          console.log(JSON.stringify({ ...projectRepo, metadata: meta, members: memberRepos }, null, 2));
          break;

        case "md":
          console.log(renderMarkdownCard(fields));
          break;

        case "table":
        default:
          output.heading(normalizedName);
          console.log();
          for (const field of fields) {
            console.log(`  ${icons.bullet} ${chalk.bold(field.label)}: ${field.value}`);
          }
          break;
      }
    }
  );

/**
 * project tree - Show project hierarchy
 */
projectCommand
  .command("tree")
  .description("Show project hierarchy with member repositories")
  .action(async () => {
    const spinner = ora("Building project tree...").start();

    const service = getOrgService();
    const allRepos = await service.getAllRepos();
    const projectRepos = allRepos.filter((r) => r.suffix === ".project");

    spinner.stop();

    if (projectRepos.length === 0) {
      output.warning("No projects found");
      return;
    }

    output.heading(`Project Hierarchy (${projectRepos.length} projects)`);
    console.log();

    for (const project of projectRepos) {
      const name = project.name.replace(/\.project$/, "");
      const members = allRepos.filter(
        (r) => r.path !== project.path && r.path.startsWith(project.path + "/")
      );

      const icon = "📂";
      console.log(`${icon} ${chalk.bold(name)}${chalk.dim(` (${members.length} repos)`)}`);

      for (const member of members) {
        const memberIcon = member.suffix === ".topic" ? "📚" : member.isTemplate ? "📦" : "📁";
        const suffix = member.suffix ? chalk.dim(` (${member.suffix})`) : "";
        console.log(`  ${memberIcon} ${member.name}${suffix}`);
      }

      console.log();
    }
  });
