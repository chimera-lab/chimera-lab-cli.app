/**
 * Repo command group
 *
 * Commands: info, template
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import {
  getPathResolver,
  SettingsService,
  TemplateService,
  GitClient,
} from "@chimera-lab/services";
import { discoverAll, getDocumentCounts } from "@chimera-lab/documents";
import { output, printTable, icons } from "../utils/console.js";

export const repoCommand = new Command("repo").description(
  "Repository management"
);

/**
 * repo info - Show repository information
 */
repoCommand
  .command("info")
  .description("Show current repository information")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Loading repository info...").start();

    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      spinner.fail("Not in a git repository");
      process.exit(1);
    }

    const settings = new SettingsService(repoPath);
    const git = new GitClient(repoPath);

    // Get submodule ignore patterns
    const ignore = await git.getSubmoduleIgnorePatterns();

    const [branch, status, remoteUrl, docCounts] = await Promise.all([
      git.getCurrentBranch(),
      git.getStatus(),
      git.getRemoteUrl(),
      Promise.resolve(getDocumentCounts(repoPath, { ignore })),
    ]);

    const info = {
      path: repoPath,
      branch,
      isClean: status.isClean,
      remoteUrl,
      settings: settings.loadSettings(),
      metadata: settings.loadMetadata(),
      documents: docCounts,
    };

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify(info, null, 2));
      return;
    }

    output.heading("Repository Info");
    console.log();

    console.log(`  ${icons.bullet} Path: ${repoPath}`);
    console.log(`  ${icons.bullet} Branch: ${chalk.cyan(branch)}`);
    console.log(
      `  ${icons.bullet} Status: ${status.isClean ? chalk.green("clean") : chalk.yellow("modified")}`
    );
    console.log(`  ${icons.bullet} Remote: ${remoteUrl ?? chalk.dim("(none)")}`);
    console.log();

    output.heading("Documents");
    for (const [type, count] of Object.entries(docCounts)) {
      console.log(`  ${icons.bullet} ${type}: ${count}`);
    }
  });

/**
 * repo template - Template subcommand group
 */
const templateCommand = new Command("template").description(
  "Template operations"
);

templateCommand
  .command("detect")
  .description("Detect template for current repository")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const result = templateService.detect(repoPath);

    if (!result.templateName) {
      output.warning("No template detected for this repository");
      return;
    }

    output.heading("Template Detection");
    console.log();
    console.log(`  ${icons.bullet} Template: ${chalk.bold(result.templateName)}`);
    console.log(
      `  ${icons.bullet} Path: ${result.templatePath ?? chalk.dim("(not found)")}`
    );
    console.log(
      `  ${icons.bullet} Manifest: ${result.manifest ? chalk.green("found") : chalk.yellow("not found")}`
    );

    if (result.manifest) {
      console.log();
      console.log(`  ${icons.bullet} Version: ${result.manifest.version}`);
      if (result.manifest.description) {
        console.log(`  ${icons.bullet} Description: ${result.manifest.description}`);
      }
    }
  });

templateCommand
  .command("list")
  .description("List available templates")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const templates = templateService.listTemplates();

    if (templates.length === 0) {
      output.warning("No templates found");
      return;
    }

    output.heading(`Templates (${templates.length})`);
    console.log();

    for (const template of templates) {
      console.log(`  ${icons.bullet} ${template.name}`);
      console.log(`    ${chalk.dim(template.path)}`);
    }
  });

/**
 * repo template validate - Validate template synchronization
 */
templateCommand
  .command("validate")
  .description("Validate template file synchronization")
  .action(async () => {
    const spinner = ora("Validating template...").start();

    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    if (!repoPath || !orgPath) {
      spinner.fail("Not in a valid repository");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const detection = templateService.detect(repoPath);

    if (!detection.templateName || !detection.templatePath) {
      spinner.fail("No template detected for this repository");
      process.exit(1);
    }

    const result = templateService.validate(repoPath, detection.templatePath);
    spinner.stop();

    output.heading("Template Validation");
    console.log();
    console.log(`  ${icons.bullet} Template: ${detection.templateName}`);
    console.log();

    if (result.isValid) {
      console.log(`  ${icons.check} All files synchronized`);
    } else {
      if (result.missingFiles.length > 0) {
        console.log(`  ${icons.cross} Missing files (${result.missingFiles.length}):`);
        for (const file of result.missingFiles) {
          console.log(`    ${chalk.red("-")} ${file}`);
        }
        console.log();
      }

      if (result.outdatedFiles.length > 0) {
        console.log(`  ${icons.warning} Outdated files (${result.outdatedFiles.length}):`);
        for (const file of result.outdatedFiles) {
          console.log(`    ${chalk.yellow("~")} ${file}`);
        }
        console.log();
      }
    }
  });

/**
 * repo template reset - Reset files from template
 */
templateCommand
  .command("reset")
  .description("Reset documentation from template")
  .option("--dry-run", "Show what would be reset without making changes")
  .action(async (options: { dryRun?: boolean }) => {
    const spinner = ora("Detecting template...").start();

    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    if (!repoPath || !orgPath) {
      spinner.fail("Not in a valid repository");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const detection = templateService.detect(repoPath);

    if (!detection.templateName || !detection.templatePath) {
      spinner.fail("No template detected for this repository");
      process.exit(1);
    }

    const result = templateService.reset(repoPath, detection.templatePath, {
      dryRun: options.dryRun,
    });

    spinner.stop();

    output.heading("Template Reset");
    console.log();
    console.log(`  ${icons.bullet} Template: ${detection.templateName}`);
    console.log();

    if (options.dryRun) {
      output.info("Dry-run mode: no changes made");
      console.log();
    }

    if (result.resetFiles.length > 0) {
      console.log(
        `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would reset" : "Reset"} ${result.resetFiles.length} files:`
      );
      for (const file of result.resetFiles) {
        console.log(`    ${chalk.green("+")} ${file}`);
      }
    } else {
      console.log(`  ${icons.info} No files to reset`);
    }
  });

/**
 * repo template update - Apply template updates
 */
templateCommand
  .command("update")
  .description("Apply template manifest to repository")
  .option("--dry-run", "Show what would be updated without making changes")
  .option("--overwrite", "Overwrite existing files")
  .action(async (options: { dryRun?: boolean; overwrite?: boolean }) => {
    const spinner = ora("Applying template updates...").start();

    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    if (!repoPath || !orgPath) {
      spinner.fail("Not in a valid repository");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const detection = templateService.detect(repoPath);

    if (!detection.templateName || !detection.templatePath) {
      spinner.fail("No template detected for this repository");
      process.exit(1);
    }

    const result = templateService.update(repoPath, detection.templatePath, {
      dryRun: options.dryRun,
      overwrite: options.overwrite,
    });

    spinner.stop();

    output.heading("Template Update");
    console.log();
    console.log(`  ${icons.bullet} Template: ${detection.templateName}`);
    console.log();

    if (options.dryRun) {
      output.info("Dry-run mode: no changes made");
      console.log();
    }

    if (result.addedFiles.length > 0) {
      console.log(
        `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would add" : "Added"} ${result.addedFiles.length} files:`
      );
      for (const file of result.addedFiles) {
        console.log(`    ${chalk.green("+")} ${file}`);
      }
      console.log();
    }

    if (result.updatedFiles.length > 0) {
      console.log(
        `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would update" : "Updated"} ${result.updatedFiles.length} files:`
      );
      for (const file of result.updatedFiles) {
        console.log(`    ${chalk.cyan("~")} ${file}`);
      }
      console.log();
    }

    if (result.skippedFiles.length > 0) {
      console.log(`  ${icons.info} Skipped ${result.skippedFiles.length} existing files`);
    }

    if (result.addedFiles.length === 0 && result.updatedFiles.length === 0) {
      console.log(`  ${icons.info} No updates needed - repository is up to date`);
    }
  });

repoCommand.addCommand(templateCommand);
