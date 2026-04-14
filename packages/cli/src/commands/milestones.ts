/**
 * Milestones command group
 *
 * Manage GitHub milestones for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, getGitHubBackend, MilestonesService, SettingsService } from "@chimera-lab/services";
import { output, printTable, icons, exitWithError, failAndExit } from "../utils/console.js";
import { parseOpenClosedStateOption } from "../utils/state-options.js";

export const milestonesCommand = new Command("milestones").description(
  "Manage repository milestones"
);

async function requireMilestonesService(): Promise<MilestonesService> {
  const resolver = getPathResolver();
  const repoPath = await resolver.getRepoPath();

  if (!repoPath) {
    throw new Error("Not in a git repository");
  }

  return new MilestonesService(repoPath);
}

/**
 * milestones list - List milestones
 */
milestonesCommand
  .command("list")
  .description("List repository milestones")
  .option("-s, --state <state>", "Filter by state (open, closed, all)", "open")
  .option("-l, --local", "List milestone definitions from settings.json instead of GitHub")
  .option("-g, --group <group>", "Filter by group (only with --local)")
  .option("--json", "Output as JSON")
  .action(async (options: { state: string; local?: boolean; group?: string; json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    // --local: read from settings.json grouped
    if (options.local) {
      const orgPath = await resolver.getOrgPath();
      const service = new SettingsService(repoPath);
      const allSettings = service.loadSettings();
      const orgSettings = orgPath ? new SettingsService(orgPath).loadSettings() : null;

      const orgGroups: Record<string, import("@chimera-lab/core").MilestoneDefinition[]> =
        orgSettings?.milestones ?? {};
      const repoGroups: Record<string, import("@chimera-lab/core").MilestoneDefinition[]> =
        allSettings?.milestones ?? {};
      const groupNames = [...new Set([...Object.keys(orgGroups), ...Object.keys(repoGroups)])];

      const filtered = options.group
        ? groupNames.filter((g) => g === options.group)
        : groupNames;

      if (filtered.length === 0) {
        output.info(
          options.group
            ? `No milestone definitions found for group '${options.group}'`
            : "No milestone definitions found in settings.json"
        );
        return;
      }

      if (options.json) {
        const result: Record<string, import("@chimera-lab/core").MilestoneDefinition[]> = {};
        for (const g of filtered) {
          result[g] = service.resolveEffectiveMilestones(orgPath ?? null, g);
        }
        console.log(JSON.stringify(result, null, 2));
        return;
      }

      const totalMs = filtered.reduce(
        (sum, g) => sum + service.resolveEffectiveMilestones(orgPath ?? null, g).length,
        0
      );
      output.heading(
        `Milestone definitions — ${filtered.length} group(s), ${totalMs} milestone(s)`
      );

      for (const g of filtered) {
        const milestones = service.resolveEffectiveMilestones(orgPath ?? null, g);
        console.log();
        console.log(`  ${chalk.bold(chalk.cyan(g))} ${chalk.dim(`(${milestones.length})`)}`);
        for (const m of milestones) {
          console.log(`    ${icons.bullet} ${m.title}`);
          if (m.description) {
            console.log(`      ${chalk.dim(m.description)}`);
          }
          if (m.dueOn) {
            console.log(`      ${chalk.dim(`due: ${m.dueOn}`)}`);
          }
        }
      }
      return;
    }

    // Default: fetch from GitHub
    const spinner = ora("Fetching milestones...").start();

    try {
      const state = parseOpenClosedStateOption(options.state);
      const service = await requireMilestonesService();
      const milestones = await service.list(state);

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(milestones, null, 2));
        return;
      }

      if (milestones.length === 0) {
        output.info("No milestones found");
        return;
      }

      output.heading(`Milestones (${milestones.length})`);
      console.log();

      const headers = ["#", "Title", "State", "Due"];
      const rows = milestones.map((m) => {
        const due = m.dueOn ? new Date(m.dueOn).toLocaleDateString() : "-";
        return [
          String(m.number ?? "-"),
          m.title,
          m.state === "open" ? chalk.green("open") : chalk.red("closed"),
          due,
        ];
      });

      printTable(headers, rows, [6, 40, 8, 12]);
    } catch (error) {
      spinner.fail("Failed to fetch milestones");
      exitWithError(String(error));
    }
  });

/**
 * milestones create - Create a milestone
 */
milestonesCommand
  .command("create")
  .description("Create a new milestone")
  .requiredOption("-t, --title <title>", "Milestone title")
  .option("-d, --description <description>", "Milestone description")
  .option("--due <date>", "Due date (YYYY-MM-DD)")
  .action(
    async (options: { title: string; description?: string; due?: string }) => {
      const spinner = ora("Creating milestone...").start();

      try {
        const service = await requireMilestonesService();
        const milestone = await service.create(options);

        spinner.succeed(`Created milestone #${milestone.number}: ${milestone.title}`);
      } catch (error) {
        spinner.fail("Failed to create milestone");
        exitWithError(String(error));
      }
    }
  );

/**
 * milestones close - Close a milestone
 */
milestonesCommand
  .command("close <number>")
  .description("Close a milestone")
  .action(async (number: string) => {
    const spinner = ora(`Closing milestone #${number}...`).start();

    try {
      const service = await requireMilestonesService();
      await service.close(parseInt(number, 10));

      spinner.succeed(`Closed milestone #${number}`);
    } catch (error) {
      spinner.fail("Failed to close milestone");
      exitWithError(String(error));
    }
  });

/**
 * milestones update - Update a milestone
 */
milestonesCommand
  .command("update <number>")
  .description("Update a milestone")
  .option("-t, --title <title>", "New title")
  .option("-d, --description <description>", "New description")
  .option("--due <date>", "New due date (YYYY-MM-DD)")
  .action(
    async (
      number: string,
      options: { title?: string; description?: string; due?: string }
    ) => {
      const spinner = ora(`Updating milestone #${number}...`).start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          exitWithError("Not in a git repository");
        }

        // Note: Backend doesn't have updateMilestone, would need to use GitHub API directly
        // For now, log the planned update
        spinner.info(
          `Update milestone #${number}: title=${options.title}, due=${options.due}`
        );
        output.warning("Milestone update requires direct API call (not yet implemented)");
      } catch (error) {
        spinner.fail("Failed to update milestone");
        exitWithError(String(error));
      }
    }
  );

/**
 * milestones delete - Delete a milestone
 */
milestonesCommand
  .command("delete <number>")
  .description("Delete a milestone")
  .action(async (number: string) => {
    const spinner = ora(`Deleting milestone #${number}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        exitWithError("Not in a git repository");
      }

      // Note: Backend doesn't have deleteMilestone
      spinner.info(`Delete milestone #${number}`);
      output.warning("Milestone delete requires direct API call (not yet implemented)");
    } catch (error) {
      spinner.fail("Failed to delete milestone");
      exitWithError(String(error));
    }
  });

/**
 * milestones sync - Sync milestones with local cache
 */
milestonesCommand
  .command("sync")
  .description("Sync milestones from GitHub into .chimera-lab/settings.json")
  .option("-g, --group <group>", "Group name to store synced milestones under", "synced")
  .action(async (options: { group: string }) => {
    const spinner = ora("Syncing milestones...").start();

    try {
      const service = await requireMilestonesService();
      const result = await service.syncDefinitions(options.group);
      spinner.succeed(`Synced ${result.count} milestones into group '${result.group}' in ${result.settingsPath}`);
    } catch (error) {
      spinner.fail("Failed to sync milestones");
      exitWithError(String(error));
    }
  });

/**
 * milestones plan - Define a milestone in settings.json (org or repo level)
 *
 * Adds or updates a milestone definition locally without touching GitHub.
 * Run at the org root to define org-wide defaults.
 */
milestonesCommand
  .command("plan")
  .description("Define a milestone in settings.json (local definition, no GitHub call)")
  .requiredOption("-t, --title <title>", "Milestone title")
  .option("-d, --description <description>", "Milestone description")
  .option("--due <date>", "Due date (YYYY-MM-DD)")
  .option("-g, --group <group>", "Group name to add the milestone to", "default")
  .action(
    async (options: { title: string; description?: string; due?: string; group: string }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const service = new SettingsService(repoPath);
      service.upsertMilestoneDefinition(
        {
          title: options.title,
          description: options.description,
          dueOn: options.due,
        },
        options.group
      );

      output.success(`Milestone '${options.title}' defined in group '${options.group}' in settings.json`);
    }
  );

/**
 * milestones check - Show diff between settings definitions and GitHub state
 *
 * Resolves effective milestones (org + repo) and compares with live GitHub milestones.
 */
milestonesCommand
  .command("check")
  .description(
    "Show diff between effective milestone definitions (org+repo settings) and GitHub"
  )
  .option("-g, --group <group>", "Resolve only this group (omit for all groups)")
  .option("--json", "Output as JSON")
  .action(async (options: { group?: string; json?: boolean }) => {
    const spinner = ora("Resolving effective milestones...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const service = new SettingsService(repoPath);
      const defined = service.resolveEffectiveMilestones(orgPath ?? null, options.group);
      const backend = await getGitHubBackend(repoPath);
      const githubMilestones = await backend.listMilestones();

      spinner.stop();

      const githubByTitle = new Map(
        githubMilestones.map((m) => [m.title.toLowerCase(), m])
      );

      const missing = defined.filter((d) => !githubByTitle.has(d.title.toLowerCase()));
      const present = defined.filter((d) => githubByTitle.has(d.title.toLowerCase()));

      if (options.json) {
        console.log(JSON.stringify({ defined, missing, present }, null, 2));
        return;
      }

      output.heading(`Milestone Check (${defined.length} defined)`);
      console.log();

      if (defined.length === 0) {
        output.info("No milestone definitions found in settings.json (org or repo)");
        output.dim(
          "Use 'cmr milestones plan -t <title>' to define milestones."
        );
        return;
      }

      console.log(
        `  ${icons.bullet} Source: ${orgPath ? chalk.cyan("org") : chalk.dim("repo only")}`
      );
      console.log();

      for (const m of present) {
        console.log(
          `  ${icons.check} ${chalk.green(m.title)} — already on GitHub`
        );
      }
      for (const m of missing) {
        console.log(
          `  ${icons.cross} ${chalk.yellow(m.title)} — missing on GitHub`
        );
      }

      if (missing.length > 0) {
        console.log();
        output.info(`${missing.length} milestone(s) missing. Run 'cmr milestones apply' to create them.`);
      }
    } catch (error) {
      spinner.fail("Failed to check milestones");
      exitWithError(String(error));
    }
  });

/**
 * milestones apply - Apply effective milestone definitions to GitHub
 *
 * Creates any missing milestones (org defaults + repo additions) on GitHub.
 * Skips milestones that already exist unless --overwrite is passed.
 */
milestonesCommand
  .command("apply")
  .description(
    "Apply effective milestone definitions (org+repo settings) to GitHub"
  )
  .option("-g, --group <group>", "Apply only this group (omit for all groups)")
  .option("--overwrite", "Close and recreate already-existing milestones")
  .option("--dry-run", "Preview changes without touching GitHub")
  .option("--json", "Output as JSON")
  .action(
    async (options: {
      group?: string;
      overwrite?: boolean;
      dryRun?: boolean;
      json?: boolean;
    }) => {
      const spinner = ora("Resolving effective milestones...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        const orgPath = await resolver.getOrgPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const service = new SettingsService(repoPath);
        const defined = service.resolveEffectiveMilestones(orgPath ?? null, options.group);

        if (defined.length === 0) {
          spinner.info("No milestone definitions found in settings.json (org or repo)");
          return;
        }

        spinner.text = "Fetching milestones from GitHub...";
        const backend = await getGitHubBackend(repoPath);
        const githubMilestones = await backend.listMilestones();
        const githubByTitle = new Map(
          githubMilestones.map((m) => [m.title.toLowerCase(), m])
        );

        spinner.stop();

        const results: Array<{
          title: string;
          status: "created" | "skipped" | "dry-run";
        }> = [];

        for (const ms of defined) {
          const exists = githubByTitle.has(ms.title.toLowerCase());

          if (exists && !options.overwrite) {
            results.push({ title: ms.title, status: "skipped" });
            continue;
          }

          if (options.dryRun) {
            results.push({ title: ms.title, status: "dry-run" });
            continue;
          }

          const milestonesService = await requireMilestonesService();
          await milestonesService.create({
            title: ms.title,
            description: ms.description,
            due: ms.dueOn,
          });

          results.push({ title: ms.title, status: "created" });
        }

        if (options.json) {
          console.log(JSON.stringify(results, null, 2));
          return;
        }

        const created = results.filter((r) => r.status === "created");
        const skipped = results.filter((r) => r.status === "skipped");
        const dryRun = results.filter((r) => r.status === "dry-run");

        output.heading("Milestones Apply");
        console.log();
        for (const r of created) {
          console.log(`  ${icons.check} ${chalk.green(r.title)} — created`);
        }
        for (const r of dryRun) {
          console.log(`  ${icons.info} ${chalk.cyan(r.title)} — would be applied`);
        }
        for (const r of skipped) {
          console.log(`  ${icons.bullet} ${chalk.dim(r.title)} — skipped (already exists)`);
        }
        console.log();
        if (options.dryRun) {
          output.info(`Dry-run: ${dryRun.length} milestone(s) would be applied.`);
        } else {
          output.success(
            `Applied ${created.length} milestone(s). Skipped ${skipped.length}.`
          );
        }
      } catch (error) {
        spinner.fail("Failed to apply milestones");
        exitWithError(String(error));
      }
    }
  );
