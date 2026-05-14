/**
 * Project command group
 *
 * Commands: list, show, tree
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, ConfigService } from "@chimera-lab/services";
import { output, printTable, icons, exitWithError } from "../utils/console.js";
import {
  renderMarkdownTable,
  renderMarkdownCard,
  renderMarkdownStats,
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
        const meta = new ConfigService(repo.path).loadMetadata();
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
          process.stdout.write(JSON.stringify(projects.map(p => ({ ...p.repo, metadata: p.meta })), null, 2) + "\n");
          break;

        case "md": {
          if (projects.length === 0) {
            process.stdout.write("_No projects found._" + "\n");
            break;
          }
          const headers = ["Name", "Description", "Tags"];
          const rows = projects.map((p) => [p.name, p.description, p.tags]);
          process.stdout.write(renderMarkdownTable(headers, rows) + "\n");
          break;
        }

        case "table":
        default: {
          if (projects.length === 0) {
            output.warning("No projects found");
            return;
          }

          output.heading(`Projects (${projects.length})`);
          process.stdout.write("\n");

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

      const meta = new ConfigService(projectRepo.path).loadMetadata();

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
          process.stdout.write(JSON.stringify({ ...projectRepo, metadata: meta, members: memberRepos }, null, 2) + "\n");
          break;

        case "md":
          process.stdout.write(renderMarkdownCard(fields) + "\n");
          break;

        case "table":
        default:
          output.heading(normalizedName);
          process.stdout.write("\n");
          for (const field of fields) {
            process.stdout.write(`  ${icons.bullet} ${chalk.bold(field.label)}: ${field.value}\n`);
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
    process.stdout.write("\n");

    for (const project of projectRepos) {
      const name = project.name.replace(/\.project$/, "");
      const members = allRepos.filter(
        (r) => r.path !== project.path && r.path.startsWith(project.path + "/")
      );

      const icon = "📂";
      process.stdout.write(`${icon} ${chalk.bold(name)}${chalk.dim(` (${members.length} repos)`)}\n`);

      for (const member of members) {
        const memberIcon = member.suffix === ".topic" ? "📚" : member.isTemplate ? "📦" : "📁";
        const suffix = member.suffix ? chalk.dim(` (${member.suffix})`) : "";
        process.stdout.write(`  ${memberIcon} ${member.name}${suffix}\n`);
      }

      process.stdout.write("\n");
    }
  });

/**
 * project members - List member repositories for a project
 */
projectCommand
  .command("members")
  .description("List member repositories in a project")
  .argument("[name]", "Project name (with or without .project suffix; defaults to cwd)")
  .option("--group-by <field>", "Group results by field (type)")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (
      name: string | undefined,
      options: { groupBy?: string; output?: string; json?: boolean },
    ) => {
      const service = getOrgService();
      const allRepos = await service.getAllRepos();

      let projectPath: string;

      if (name) {
        const normalizedName = name.replace(/\.project$/, "");
        const projectRepo = allRepos.find(
          (r) =>
            r.suffix === ".project" &&
            (r.name === `${normalizedName}.project` || r.name === normalizedName),
        );
        if (!projectRepo) {
          exitWithError(`Project not found: ${name}`);
        }
        projectPath = projectRepo.path;
      } else {
        projectPath = process.cwd();
      }

      const memberRepos = allRepos.filter(
        (r) => r.path !== projectPath && r.path.startsWith(projectPath + "/"),
      );

      const format = options.json ? "json" : (options.output ?? "table");
      const groupByType = options.groupBy === "type";

      switch (format) {
        case "json": {
          const items = memberRepos.map((r) => ({
            name: r.name,
            suffix: r.suffix ?? "",
            path: r.path.replace(projectPath + "/", ""),
            url: r.remoteUrl ?? "",
          }));
          process.stdout.write(JSON.stringify({ items }, null, 2) + "\n");
          break;
        }

        case "md": {
          if (memberRepos.length === 0) {
            process.stdout.write("_No member repositories found._" + "\n");
            break;
          }
          if (groupByType) {
            const grouped = new Map<string, typeof memberRepos>();
            for (const repo of memberRepos) {
              const key = repo.suffix ?? "other";
              if (!grouped.has(key)) grouped.set(key, []);
              grouped.get(key)!.push(repo);
            }
            const lines: string[] = [];
            for (const [suffix, repos] of grouped) {
              lines.push(`\n**${suffix}**\n`);
              for (const r of repos) {
                const meta = new ConfigService(r.path).loadMetadata();
                lines.push(
                  `- ${r.name}${meta?.description ? ` — ${meta.description}` : ""}`,
                );
              }
            }
            process.stdout.write(lines.join("\n") + "\n");
          } else {
            const headers = ["Name", "Type", "Path"];
            const rows = memberRepos.map((r) => [
              r.name,
              r.suffix ?? "-",
              r.path.replace(projectPath + "/", ""),
            ]);
            process.stdout.write(renderMarkdownTable(headers, rows) + "\n");
          }
          break;
        }

        case "table":
        default: {
          if (memberRepos.length === 0) {
            output.warning("No member repositories found");
            return;
          }
          if (groupByType) {
            const grouped = new Map<string, typeof memberRepos>();
            for (const repo of memberRepos) {
              const key = repo.suffix ?? "other";
              if (!grouped.has(key)) grouped.set(key, []);
              grouped.get(key)!.push(repo);
            }
            for (const [suffix, repos] of grouped) {
              output.heading(suffix);
              process.stdout.write("\n");
              const headers = ["Name", "Path"];
              const rows = repos.map((r) => [
                r.name,
                r.path.replace(projectPath + "/", ""),
              ]);
              printTable(headers, rows, [40, 50]);
              process.stdout.write("\n");
            }
          } else {
            output.heading(`Members (${memberRepos.length})`);
            process.stdout.write("\n");
            const headers = ["Name", "Type", "Path"];
            const rows = memberRepos.map((r) => [
              r.name,
              r.suffix ?? "-",
              r.path.replace(projectPath + "/", ""),
            ]);
            printTable(headers, rows, [35, 15, 40]);
          }
          break;
        }
      }
    },
  );

/**
 * project status - Health summary for a project
 */
projectCommand
  .command("status")
  .description("Show health summary for a project")
  .argument("[name]", "Project name (with or without .project suffix; defaults to cwd)")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (
      name: string | undefined,
      options: { output?: string; json?: boolean },
    ) => {
      const service = getOrgService();
      const allRepos = await service.getAllRepos();

      let projectPath: string;

      if (name) {
        const normalizedName = name.replace(/\.project$/, "");
        const projectRepo = allRepos.find(
          (r) =>
            r.suffix === ".project" &&
            (r.name === `${normalizedName}.project` || r.name === normalizedName),
        );
        if (!projectRepo) {
          exitWithError(`Project not found: ${name}`);
        }
        projectPath = projectRepo.path;
      } else {
        projectPath = process.cwd();
      }

      const members = allRepos.filter(
        (r) => r.path !== projectPath && r.path.startsWith(projectPath + "/"),
      );

      const bySuffix: Record<string, number> = {};
      for (const r of members) {
        const key = r.suffix ?? "unknown";
        bySuffix[key] = (bySuffix[key] ?? 0) + 1;
      }

      const stats: Record<string, string | number> = {
        "Total members": members.length,
        ...bySuffix,
      };

      const format = options.json ? "json" : (options.output ?? "table");

      switch (format) {
        case "json":
          process.stdout.write(JSON.stringify(stats, null, 2) + "\n");
          break;

        case "md": {
          if (members.length === 0) {
            process.stdout.write("_No member repositories found._" + "\n");
            break;
          }
          process.stdout.write(renderMarkdownStats(stats) + "\n");
          break;
        }

        case "table":
        default: {
          if (members.length === 0) {
            output.warning("No member repositories found");
            return;
          }
          output.heading("Project Status");
          process.stdout.write("\n");
          for (const [key, value] of Object.entries(stats)) {
            process.stdout.write(`  ${icons.bullet} ${chalk.bold(key)}: ${value}\n`);
          }
          break;
        }
      }
    },
  );
