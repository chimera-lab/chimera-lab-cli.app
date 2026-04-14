/**
 * Labels command group
 *
 * Manage GitHub labels for the current repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import {
  getPathResolver,
  getGitHubBackend,
  SettingsService,
} from "@chimera-lab/services";
import { output, printTable, icons, exitWithError, failAndExit } from "../utils/console.js";

export const labelsCommand = new Command("labels").description(
  "Manage repository labels"
);

/**
 * labels list - List labels
 */
labelsCommand
  .command("list")
  .description("List repository labels")
  .option("-l, --local", "List label definitions from settings.json instead of GitHub")
  .option("-g, --group <group>", "Filter by group (only with --local)")
  .option("--json", "Output as JSON")
  .action(async (options: { local?: boolean; group?: string; json?: boolean }) => {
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

      // Merge org + repo groups
      const orgGroups: Record<string, import("@chimera-lab/core").LabelDefinition[]> =
        orgSettings?.labels ?? {};
      const repoGroups: Record<string, import("@chimera-lab/core").LabelDefinition[]> =
        allSettings?.labels ?? {};
      const groupNames = [...new Set([...Object.keys(orgGroups), ...Object.keys(repoGroups)])];

      const filtered = options.group
        ? groupNames.filter((g) => g === options.group)
        : groupNames;

      if (filtered.length === 0) {
        output.info(
          options.group
            ? `No label definitions found for group '${options.group}'`
            : "No label definitions found in settings.json"
        );
        return;
      }

      if (options.json) {
        const result: Record<string, import("@chimera-lab/core").LabelDefinition[]> = {};
        for (const g of filtered) {
          result[g] = service.resolveEffectiveLabels(orgPath ?? null, g);
        }
        console.log(JSON.stringify(result, null, 2));
        return;
      }

      const totalLabels = filtered.reduce(
        (sum, g) => sum + service.resolveEffectiveLabels(orgPath ?? null, g).length,
        0
      );
      output.heading(
        `Label definitions — ${filtered.length} group(s), ${totalLabels} label(s)`
      );

      for (const g of filtered) {
        const labels = service.resolveEffectiveLabels(orgPath ?? null, g);
        console.log();
        console.log(`  ${chalk.bold(chalk.cyan(g))} ${chalk.dim(`(${labels.length})`)}`);
        for (const label of labels) {
          const color = chalk.hex(`#${label.color}`)("●");
          console.log(`    ${color} ${label.name}`);
          if (label.description) {
            console.log(`      ${chalk.dim(label.description)}`);
          }
        }
      }
      return;
    }

    // Default: fetch from GitHub
    const spinner = ora("Fetching labels...").start();

    try {
      const backend = await getGitHubBackend(repoPath);
      const labels = await backend.listLabels();

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(labels, null, 2));
        return;
      }

      if (labels.length === 0) {
        output.info("No labels found");
        return;
      }

      output.heading(`Labels (${labels.length})`);
      console.log();

      for (const label of labels) {
        const color = label.color ? chalk.hex(`#${label.color}`)("●") : "●";
        console.log(`  ${color} ${label.name}`);
        if (label.description) {
          console.log(`    ${chalk.dim(label.description)}`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to fetch labels");
      exitWithError(String(error));
    }
  });

/**
 * labels create - Create a label
 */
labelsCommand
  .command("create")
  .description("Create a new label")
  .requiredOption("-n, --name <name>", "Label name")
  .option("-c, --color <color>", "Label color (hex without #)", "ededed")
  .option("-d, --description <description>", "Label description")
  .action(
    async (options: { name: string; color: string; description?: string }) => {
      const spinner = ora("Creating label...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const backend = await getGitHubBackend(repoPath);
        const label = await backend.createLabel({
          name: options.name,
          color: options.color,
          description: options.description,
        });

        spinner.succeed(`Created label: ${label.name}`);
      } catch (error) {
        spinner.fail("Failed to create label");
        exitWithError(String(error));
      }
    }
  );

/**
 * labels delete - Delete a label
 */
labelsCommand
  .command("delete <name>")
  .description("Delete a label")
  .action(async (name: string) => {
    const spinner = ora(`Deleting label: ${name}...`).start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      await backend.deleteLabel(name);

      spinner.succeed(`Deleted label: ${name}`);
    } catch (error) {
      spinner.fail("Failed to delete label");
      exitWithError(String(error));
    }
  });

/**
 * labels update - Update a label
 */
labelsCommand
  .command("update <name>")
  .description("Update an existing label")
  .option("-c, --color <color>", "New color (hex without #)")
  .option("-d, --description <description>", "New description")
  .option("--new-name <newName>", "Rename the label")
  .action(
    async (
      name: string,
      options: { color?: string; description?: string; newName?: string }
    ) => {
      const spinner = ora(`Updating label: ${name}...`).start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const backend = await getGitHubBackend(repoPath);

        // Delete and recreate since backend doesn't have update method
        const labels = await backend.listLabels();
        const existing = labels.find((l) => l.name === name);

        if (!existing) {
          failAndExit(spinner, `Label not found: ${name}`);
        }

        await backend.deleteLabel(name);
        await backend.createLabel({
          name: options.newName ?? name,
          color: options.color ?? existing.color ?? "ededed",
          description: options.description ?? existing.description,
        });

        spinner.succeed(`Updated label: ${options.newName ?? name}`);
      } catch (error) {
        spinner.fail("Failed to update label");
        exitWithError(String(error));
      }
    }
  );

/**
 * labels sync - Sync labels with local cache
 */
labelsCommand
  .command("sync")
  .description("Sync labels from GitHub into .chimera-lab/settings.json")
  .option("-g, --group <group>", "Group name to store synced labels under", "synced")
  .action(async (options: { group: string }) => {
    const spinner = ora("Syncing labels...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const backend = await getGitHubBackend(repoPath);
      const labels = await backend.listLabels();
      const settingsService = new SettingsService(repoPath);
      const current = settingsService.loadSettings() ?? {};

      const normalized = labels.map((label) => {
        const color =
          typeof label.color === "string" && /^[0-9a-fA-F]{6}$/.test(label.color)
            ? label.color.toLowerCase()
            : "ededed";
        return {
          name: label.name,
          color,
          ...(label.description ? { description: label.description } : {}),
        };
      });

      const labelGroups = current.labels ?? {};
      settingsService.saveSettings({
        ...current,
        labels: { ...labelGroups, [options.group]: normalized },
      });

      spinner.succeed(`Synced ${normalized.length} labels into group '${options.group}' in .chimera-lab/settings.json`);
    } catch (error) {
      spinner.fail("Failed to sync labels");
      exitWithError(String(error));
    }
  });

/**
 * labels plan - Define a label in settings.json (org or repo level)
 *
 * Adds or updates a label definition locally without touching GitHub.
 * Run at the org root to define org-wide defaults.
 * Run inside a repo to add/override repo-specific labels.
 */
labelsCommand
  .command("plan")
  .description("Define a label in settings.json (local definition, no GitHub call)")
  .requiredOption("-n, --name <name>", "Label name")
  .requiredOption("-c, --color <color>", "Label color (6 hex digits without #)")
  .option("-d, --description <description>", "Label description")
  .option("-g, --group <group>", "Group name to add the label to", "default")
  .action(
    async (options: { name: string; color: string; description?: string; group: string }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const normalized = options.color.replace(/^#/, "");
      if (!/^[0-9a-fA-F]{6}$/.test(normalized)) {
        output.error(`Invalid color: ${options.color}. Must be 6 hex digits (e.g. ededed)`);
        process.exit(1);
      }

      const service = new SettingsService(repoPath);
      service.upsertLabelDefinition(
        {
          name: options.name,
          color: normalized.toLowerCase(),
          description: options.description,
        },
        options.group
      );

      output.success(`Label '${options.name}' defined in group '${options.group}' in settings.json`);
    }
  );

/**
 * labels check - Show diff between settings definitions and GitHub state
 *
 * Resolves effective labels (org + repo) and compares with live GitHub labels.
 * Inherits org-level labels from the organization root settings.json.
 */
labelsCommand
  .command("check")
  .description(
    "Show diff between effective label definitions (org+repo settings) and GitHub"
  )
  .option("-g, --group <group>", "Resolve only this group (omit for all groups)")
  .option("--json", "Output as JSON")
  .action(async (options: { group?: string; json?: boolean }) => {
    const spinner = ora("Resolving effective labels...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath) {
        failAndExit(spinner, "Not in a git repository");
      }

      const service = new SettingsService(repoPath);
      const defined = service.resolveEffectiveLabels(orgPath ?? null, options.group);

      spinner.text = "Fetching labels from GitHub...";
      const backend = await getGitHubBackend(repoPath);
      const githubLabels = await backend.listLabels();

      spinner.stop();

      const githubByName = new Map(
        githubLabels.map((l) => [l.name.toLowerCase(), l])
      );

      const missing = defined.filter((d) => !githubByName.has(d.name.toLowerCase()));
      const present = defined.filter((d) => githubByName.has(d.name.toLowerCase()));

      if (options.json) {
        console.log(
          JSON.stringify({ defined, missing, present }, null, 2)
        );
        return;
      }

      output.heading(`Label Check (${defined.length} defined)`);
      console.log();

      if (defined.length === 0) {
        output.info("No label definitions found in settings.json (org or repo)");
        output.dim(
          "Use 'cmr labels plan -n <name> -c <color>' to define labels."
        );
        return;
      }

      console.log(
        `  ${icons.bullet} Source: ${orgPath ? chalk.cyan("org") : chalk.dim("repo only")}`
      );
      console.log();

      for (const label of present) {
        console.log(
          `  ${icons.check} ${chalk.green(label.name)} ${chalk.dim(`#${label.color}`)} — already on GitHub`
        );
      }
      for (const label of missing) {
        console.log(
          `  ${icons.cross} ${chalk.yellow(label.name)} ${chalk.dim(`#${label.color}`)} — missing on GitHub`
        );
      }

      if (missing.length > 0) {
        console.log();
        output.info(`${missing.length} label(s) missing. Run 'cmr labels apply' to create them.`);
      }
    } catch (error) {
      spinner.fail("Failed to check labels");
      exitWithError(String(error));
    }
  });

/**
 * labels apply - Apply effective label definitions to GitHub
 *
 * Creates any missing labels (org defaults + repo additions) on GitHub.
 * Skips labels that already exist unless --overwrite is passed.
 * Inherits org-level labels from the organization root settings.json.
 */
labelsCommand
  .command("apply")
  .description(
    "Apply effective label definitions (org+repo settings) to GitHub"
  )
  .option("-g, --group <group>", "Apply only this group (omit for all groups)")
  .option("--overwrite", "Delete and recreate already-existing labels")
  .option("--dry-run", "Preview changes without touching GitHub")
  .option("--json", "Output as JSON")
  .action(
    async (options: {
      group?: string;
      overwrite?: boolean;
      dryRun?: boolean;
      json?: boolean;
    }) => {
      const spinner = ora("Resolving effective labels...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        const orgPath = await resolver.getOrgPath();

        if (!repoPath) {
          failAndExit(spinner, "Not in a git repository");
        }

        const service = new SettingsService(repoPath);
        const defined = service.resolveEffectiveLabels(orgPath ?? null, options.group);

        if (defined.length === 0) {
          spinner.info("No label definitions found in settings.json (org or repo)");
          return;
        }

        spinner.text = "Fetching labels from GitHub...";
        const backend = await getGitHubBackend(repoPath);
        const githubLabels = await backend.listLabels();
        const githubByName = new Map(
          githubLabels.map((l) => [l.name.toLowerCase(), l])
        );

        spinner.stop();

        const results: Array<{
          name: string;
          status: "created" | "overwritten" | "skipped" | "dry-run";
        }> = [];

        for (const label of defined) {
          const key = label.name.toLowerCase();
          const exists = githubByName.has(key);

          if (exists && !options.overwrite) {
            results.push({ name: label.name, status: "skipped" });
            continue;
          }

          if (options.dryRun) {
            results.push({
              name: label.name,
              status: "dry-run",
            });
            continue;
          }

          if (exists && options.overwrite) {
            await backend.deleteLabel(label.name);
          }

          await backend.createLabel({
            name: label.name,
            color: label.color,
            description: label.description,
          });

          results.push({
            name: label.name,
            status: exists ? "overwritten" : "created",
          });
        }

        if (options.json) {
          console.log(JSON.stringify(results, null, 2));
          return;
        }

        const created = results.filter(
          (r) => r.status === "created" || r.status === "overwritten"
        );
        const skipped = results.filter((r) => r.status === "skipped");
        const dryRun = results.filter((r) => r.status === "dry-run");

        output.heading("Labels Apply");
        console.log();
        for (const r of created) {
          console.log(
            `  ${icons.check} ${chalk.green(r.name)} — ${r.status}`
          );
        }
        for (const r of dryRun) {
          console.log(`  ${icons.info} ${chalk.cyan(r.name)} — would be applied`);
        }
        for (const r of skipped) {
          console.log(`  ${icons.bullet} ${chalk.dim(r.name)} — skipped (already exists)`);
        }
        console.log();
        if (options.dryRun) {
          output.info(`Dry-run: ${dryRun.length} label(s) would be applied.`);
        } else {
          output.success(
            `Applied ${created.length} label(s). Skipped ${skipped.length}.`
          );
        }
      } catch (error) {
        spinner.fail("Failed to apply labels");
        exitWithError(String(error));
      }
    }
  );
