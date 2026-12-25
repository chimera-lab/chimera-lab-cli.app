/**
 * Repo command group
 *
 * Commands: info, template
 */

import { Command } from "commander";
import { existsSync, rmSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { join, basename, dirname } from "node:path";
import chalk from "chalk";
import inquirer from "inquirer";
import ora from "ora";
import {
  getPathResolver,
  ConfigService,
  TemplateService,
  GitClient,
  RepairOriginService,
  type TemplateFileChange,
} from "@chimera-lab/services";
import { getDocumentCounts } from "@chimera-lab/documents";
import { resolveRepoType, resolveRepoTypePolicy, unifiedDiff } from "@chimera-lab/core";
import { output, icons } from "../utils/console.js";
import { runMetaInit } from "./meta.js";

export const repoCommand = new Command("repo").description("Repository management");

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

    const settings = new ConfigService(repoPath);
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
      settings: settings.loadConfig(),
      metadata: settings.loadMetadata(),
      documents: docCounts,
    };

    spinner.stop();

    if (options.json) {
      process.stdout.write(JSON.stringify(info, null, 2) + "\n");
      return;
    }

    output.heading("Repository Info");
    process.stdout.write("\n");

    process.stdout.write(`  ${icons.bullet} Path: ${repoPath}\n`);
    process.stdout.write(`  ${icons.bullet} Branch: ${chalk.cyan(branch)}\n`);
    process.stdout.write(
      `  ${icons.bullet} Status: ${status.isClean ? chalk.green("clean") : chalk.yellow("modified")}\n`
    );
    process.stdout.write(`  ${icons.bullet} Remote: ${remoteUrl ?? chalk.dim("(none)")}\n`);
    process.stdout.write("\n");

    output.heading("Documents");
    for (const [type, count] of Object.entries(docCounts)) {
      process.stdout.write(`  ${icons.bullet} ${type}: ${count}\n`);
    }
  });

/**
 * repo init - Bootstrap a chimera-lab repository.
 *
 * Creates `.chimera-lab/`, optionally installs a template, then runs the
 * `meta init` flow to fill in description / tags / type interactively.
 */
repoCommand
  .command("init")
  .description("Bootstrap a chimera-lab repository (settings + meta init)")
  .option("-t, --template <name>", "Install this template before initializing meta")
  .option("--important-only", "Only prompt for important metadata fields", false)
  .option("--non-interactive", "Skip interactive prompts; only apply inferences", false)
  .action(
    async (options: { template?: string; importantOnly?: boolean; nonInteractive?: boolean }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      output.heading("Repository Init");
      process.stdout.write("\n");
      process.stdout.write(`  ${icons.bullet} Repository: ${chalk.cyan(basename(repoPath))}\n`);

      const settings = new ConfigService(repoPath);
      settings.ensureSettingsDir();
      process.stdout.write(`  ${icons.check} Settings dir: ${chalk.dim(".chimera-lab/")}\n`);

      if (options.template) {
        process.stdout.write("\n");
        process.stdout.write(
          `  ${icons.bullet} Installing template: ${chalk.bold(options.template)}\n`
        );
        const remoteUrl = buildTemplateRemoteUrl(options.template);
        const orgPath = await resolver.getOrgPath();
        const templateService = orgPath ? new TemplateService(orgPath) : null;
        const templatePath = templateService?.findTemplatePath(options.template) ?? null;
        const templateHash =
          templatePath && templateService
            ? await templateService.resolveTemplateHash(templatePath)
            : null;

        const currentMeta = settings.loadMetadata() ?? {};
        settings.saveMetadata({
          ...currentMeta,
          repo: {
            ...(currentMeta.repo ?? {}),
            template: options.template,
            templateHash,
          },
        });

        const templateRefPath = join(settings.getSettingsDir(), ".template");
        if (!safeIsDirectory(templateRefPath) && !existsSync(templateRefPath)) {
          writeFileSync(templateRefPath, `${options.template}\n`);
        }
        process.stdout.write(
          `  ${icons.check} Template installed: ${chalk.cyan(options.template)}\n`
        );
        process.stdout.write(`  ${icons.bullet} Remote: ${chalk.blue(remoteUrl)}\n`);
      }

      process.stdout.write("\n");
      try {
        await runMetaInit({
          importantOnly: options.importantOnly,
          nonInteractive: options.nonInteractive,
        });
      } catch (err) {
        output.error(err instanceof Error ? err.message : String(err));
        process.exit(1);
      }

      process.stdout.write("\n");
      output.success("Repository initialized");
      output.info(
        "Next: run `cmr docs render` to materialize templates and `cmr docs check` to validate."
      );
    }
  );

/**
 * repo template - Template subcommand group
 */
const templateCommand = new Command("template").description("Template operations");

/**
 * Print a per-file summary followed by the unified diff of each planned template change.
 */
function printTemplateChangeDiffs(changes: TemplateFileChange[]): void {
  if (changes.length === 0) {
    return;
  }

  const labels: Record<TemplateFileChange["action"], string> = {
    add: chalk.green("+ new"),
    update: chalk.yellow("~ changed"),
    conflict: chalk.red("! conflict"),
    delete: chalk.red("- remove"),
  };

  process.stdout.write("\n");
  for (const change of changes) {
    process.stdout.write(`  [${labels[change.action]}] ${change.file}\n`);
    const lines = unifiedDiff(change.file, change.before, change.after).split("\n");
    lines.forEach((line, index) => {
      if (line === "") return;
      // The first two lines are the ---/+++ file header; later lines are hunk content
      let styled: string;
      if (index < 2) styled = chalk.bold(line);
      else if (line.startsWith("@@")) styled = chalk.cyan(line);
      else if (line.startsWith("+")) styled = chalk.green(line);
      else if (line.startsWith("-")) styled = chalk.red(line);
      else styled = line;
      process.stdout.write(`    ${styled}\n`);
    });
    process.stdout.write("\n");
  }
}

function matchesGlobPattern(filePath: string, pattern: string): boolean {
  const escaped = pattern.replace(/[.+^${}()|[\]\\]/g, "\\$&");
  const regexPattern = escaped
    .replace(/\*\*/g, "::DOUBLE_STAR::")
    .replace(/\*/g, "[^/]*")
    .replace(/::DOUBLE_STAR::/g, ".*")
    .replace(/\?/g, ".");

  return new RegExp(`^${regexPattern}$`).test(filePath);
}

function getListedExtraFiles(
  extraFiles: string[],
  listNewFiles?: boolean,
  listNewFilesPattern?: string
): string[] {
  if (!listNewFiles && !listNewFilesPattern) {
    return [];
  }

  if (!listNewFilesPattern) {
    return extraFiles;
  }

  return extraFiles.filter((file) => matchesGlobPattern(file, listNewFilesPattern));
}

templateCommand
  .command("install")
  .description("Install template reference for current repository")
  .argument("[template]", "Template name to install (inferred via detect if omitted)")
  .option("-r, --remote <url>", "Remote template URL")
  .option("--submodule", "Add template as git submodule")
  .option("--no-submodule", "Do not add template as git submodule")
  .option("--copy-docs", "Copy template files after install when template is available")
  .option("-f, --force", "Replace existing template without confirmation")
  .option("--no-meta-init", "Skip the interactive `meta init` step after install")
  .action(
    async (
      templateArg: string | undefined,
      options: {
        remote?: string;
        submodule?: boolean;
        copyDocs?: boolean;
        force?: boolean;
        metaInit?: boolean;
      }
    ) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      let templateName = templateArg;

      // If no template argument provided, infer via detect
      if (!templateName) {
        if (!orgPath) {
          output.error(
            "No template argument given and could not find organization root to detect template"
          );
          process.exit(1);
        }
        const templateService = new TemplateService(orgPath);
        const detected = templateService.detect(repoPath);
        if (!detected.templateName) {
          output.error(
            "No template argument given and no template could be detected for this repository"
          );
          process.exit(1);
        }
        templateName = detected.templateName;
        output.dim(`Detected template: ${templateName}`);
      }

      const settings = new ConfigService(repoPath);
      settings.ensureSettingsDir();
      const currentMeta = settings.loadMetadata() ?? {};
      const currentTemplate = currentMeta.repo?.template?.trim();

      if (currentTemplate && currentTemplate !== templateName && !options.force) {
        const answer = await inquirer.prompt<{ replace: boolean }>([
          {
            type: "confirm",
            name: "replace",
            message: `Repository already has template '${currentTemplate}'. Replace it?`,
            default: false,
          },
        ]);

        if (!answer.replace) {
          output.warning("Cancelled by user");
          return;
        }
      }

      const remoteUrl = options.remote ?? buildTemplateRemoteUrl(templateName);

      const templateService = orgPath ? new TemplateService(orgPath) : null;
      const templatePath = templateService?.findTemplatePath(templateName) ?? null;
      const templateHash =
        templatePath && templateService
          ? await templateService.resolveTemplateHash(templatePath)
          : null;
      const templateRefPath = join(settings.getSettingsDir(), ".template");

      let submoduleAdded = false;
      let submoduleReplaced = false;
      let submoduleSkippedReason: string | null = null;

      if (options.submodule !== false && remoteUrl) {
        const submoduleResult = await installTemplateSubmodule(
          repoPath,
          remoteUrl,
          templateRefPath
        );
        submoduleAdded = submoduleResult.added;
        submoduleReplaced = submoduleResult.replaced ?? false;
        submoduleSkippedReason = submoduleResult.reason ?? null;
      }

      // Write to meta.json → repo.template (source of truth, Python baseline)
      settings.saveMetadata({
        ...currentMeta,
        repo: {
          ...(currentMeta.repo ?? {}),
          template: templateName,
          templateHash,
        },
      });

      let savedAsFile = false;
      const templateRefIsDirectory = safeIsDirectory(templateRefPath);
      if (!templateRefIsDirectory) {
        writeFileSync(templateRefPath, `${templateName}\n`);
        savedAsFile = true;
      }

      output.heading("Template Install");
      process.stdout.write("\n");
      process.stdout.write(
        `  ${icons.check} Installed template reference: ${chalk.bold(templateName)}\n`
      );
      process.stdout.write(`  ${icons.bullet} Remote: ${chalk.blue(remoteUrl)}\n`);
      process.stdout.write(
        `  ${icons.bullet} Saved: ${savedAsFile ? chalk.cyan(relativePathFromRepo(repoPath, templateRefPath)) : chalk.dim("settings.json only (.template is a directory)")}\n`
      );

      if (submoduleAdded) {
        const verb = submoduleReplaced ? "Replaced" : "Added";
        process.stdout.write(
          `  ${icons.check} Submodule: ${verb} ${chalk.cyan(".chimera-lab/.template")} → ${chalk.blue(remoteUrl)}\n`
        );
      } else if (options.submodule !== false) {
        process.stdout.write(
          `  ${icons.info} Submodule: ${chalk.dim(submoduleSkippedReason ?? "not added")}\n`
        );
      }

      if (templatePath) {
        process.stdout.write(`  ${icons.bullet} Resolved: ${templatePath}\n`);
      } else {
        process.stdout.write(
          `  ${icons.warning} Saved as fake template reference (template not resolved in organization)\n`
        );
      }

      if (options.copyDocs && templatePath) {
        const result = templateService?.reset(repoPath, templatePath, {
          overwrite: false,
        });

        if (result) {
          process.stdout.write("\n");
          process.stdout.write(
            `  ${icons.check} Copied template files: ${result.resetFiles.length}\n`
          );
        }
      }

      // After install, surface missing metadata so the new repo lands in
      // a renderable state. Skipped with `--no-meta-init`.
      if (options.metaInit !== false) {
        process.stdout.write("\n");
        try {
          await runMetaInit({ silent: false });
        } catch (err) {
          output.warning(`meta init skipped: ${err instanceof Error ? err.message : String(err)}`);
        }
      }
    }
  );

templateCommand
  .command("uninstall")
  .description("Remove template reference from current repository")
  .option("--submodule", "Remove template submodule if present")
  .option("--no-submodule", "Keep template submodule on disk")
  .action(async (options: { submodule?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const settings = new ConfigService(repoPath);
    settings.ensureSettingsDir();

    const currentSettings = settings.loadConfig() ?? {};
    const currentMeta = settings.loadMetadata() ?? {};
    const currentTemplate = currentMeta.repo?.template;
    const templateRefPath = join(settings.getSettingsDir(), ".template");

    if (!currentTemplate && !existsSync(templateRefPath)) {
      output.warning("No template is configured for this repository");
      return;
    }

    // Clear from meta.json → repo.template (source of truth)
    const nextMeta = { ...currentMeta };
    if (nextMeta.repo) {
      nextMeta.repo = { ...nextMeta.repo, template: null, templateHash: null };
    }
    settings.saveMetadata(nextMeta);

    const nextSettings = { ...currentSettings };
    settings.saveConfig(nextSettings);

    let removedFile = false;
    if (existsSync(templateRefPath) && !safeIsDirectory(templateRefPath)) {
      unlinkSync(templateRefPath);
      removedFile = true;
    }

    let removedSubmodule = false;
    if (options.submodule !== false && safeIsDirectory(templateRefPath)) {
      removedSubmodule = await uninstallTemplateSubmodule(repoPath);
    }

    output.heading("Template Uninstall");
    process.stdout.write("\n");
    process.stdout.write(
      `  ${icons.check} Removed template setting${currentTemplate ? `: ${chalk.bold(currentTemplate)}` : ""}\n`
    );
    if (removedFile) {
      process.stdout.write(
        `  ${icons.check} Removed file reference: ${chalk.cyan(relativePathFromRepo(repoPath, templateRefPath))}\n`
      );
    }
    if (removedSubmodule) {
      process.stdout.write(
        `  ${icons.check} Removed submodule: ${chalk.cyan(".chimera-lab/.template")}\n`
      );
    } else if (safeIsDirectory(templateRefPath)) {
      process.stdout.write(
        `  ${icons.info} Submodule retained: ${chalk.dim(".chimera-lab/.template")}\n`
      );
    }
  });

templateCommand
  .command("detect")
  .description("Detect template for current repository and save to meta.json")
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

    // Check whether the template was already saved or was auto-detected from suffix
    const alreadySaved = templateService.readInstalledTemplateName(repoPath);

    if (!alreadySaved) {
      // Save detected template to meta.json
      const settings = new ConfigService(repoPath);
      settings.ensureSettingsDir();
      const currentMeta = settings.loadMetadata() ?? {};
      settings.saveMetadata({
        ...currentMeta,
        repo: {
          ...(currentMeta.repo ?? {}),
          template: result.templateName,
        },
      });
    }

    output.heading("Template Detect");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Template: ${chalk.bold(result.templateName)}\n`);
    process.stdout.write(
      `  ${icons.bullet} Source: ${alreadySaved ? chalk.cyan("installed reference") : chalk.dim("suffix detection") + chalk.green(" → saved to meta.json")}\n`
    );
    if (result.templatePath) {
      process.stdout.write(`  ${icons.bullet} Path: ${chalk.dim(result.templatePath)}\n`);
    } else {
      process.stdout.write(`  ${icons.warning} Template not available locally\n`);
    }
  });

templateCommand
  .command("status")
  .description("Show full status of the current repository template")
  .action(async () => {
    const spinner = ora("Loading template status...").start();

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
      const meta = new ConfigService(repoPath).loadMetadata();
      if (meta?.repo?.type === "template") {
        spinner.stop();
        output.info("This repository is a template baseline — it has no parent template.");
        process.exit(0);
      }
      spinner.fail("No template detected for this repository");
      process.exit(1);
    }

    const status = await templateService.getStatus(
      repoPath,
      detection.templateName,
      detection.templatePath
    );
    spinner.stop();

    const repoType = resolveRepoType(repoPath);
    const repoTypePolicy = resolveRepoTypePolicy(repoType ? `.${repoType}` : "");

    output.heading("Template Status");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Template:  ${chalk.bold(status.templateName)}\n`);
    process.stdout.write(
      `  ${icons.bullet} Branch:    ${status.branch ?? chalk.dim("(not set)")}\n`
    );
    process.stdout.write(
      `  ${icons.bullet} Manifest:  ${status.manifestPresent ? chalk.green("found") : chalk.yellow("not found")}\n`
    );
    process.stdout.write(`  ${icons.bullet} Files:     ${status.managedFileCount} managed\n`);
    process.stdout.write("\n");

    const localShort = status.localHash ? status.localHash.slice(0, 12) : chalk.dim("(none)");
    const upstreamShort = status.upstreamHash
      ? status.upstreamHash.slice(0, 12)
      : chalk.dim("(none)");
    process.stdout.write(`  ${icons.bullet} Applied:   ${localShort}\n`);
    process.stdout.write(`  ${icons.bullet} Current:   ${upstreamShort}\n`);
    process.stdout.write(
      `  ${status.isUpToDate ? icons.check : icons.warning} Sync:      ${status.isUpToDate ? chalk.green("up to date") : chalk.yellow("upgrade available")}\n`
    );

    if (status.divergedFileCount > 0) {
      if (repoTypePolicy.isTemplateSource) {
        process.stdout.write(
          `  ${icons.info} Diverged:  ${chalk.dim(`${status.divergedFileCount} file(s) diverge from parent template (expected — template source)`)}\n`
        );
      } else {
        process.stdout.write(
          `  ${icons.warning} Diverged:  ${chalk.yellow(`${status.divergedFileCount} file(s) differ from template`)}\n`
        );
      }
    } else {
      process.stdout.write(`  ${icons.check} Files:     ${chalk.green("synchronized")}\n`);
    }

    if (status.unresolvedFileCount > 0) {
      if (repoTypePolicy.isTemplateSource) {
        process.stdout.write(
          `  ${icons.info} Unresolved: ${chalk.dim(`${status.unresolvedFileCount} file(s) with unresolved placeholders (expected — template source)`)}\n`
        );
      } else {
        process.stdout.write(
          `  ${icons.warning} Unresolved: ${chalk.yellow(`${status.unresolvedFileCount} file(s) with unresolved placeholders`)}\n`
        );
      }
    }
  });

templateCommand
  .command("show")
  .description("Show files available in the current repository template")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    if (!repoPath || !orgPath) {
      output.error("Not in a valid repository");
      process.exit(1);
    }

    const templateService = new TemplateService(orgPath);
    const detection = templateService.detect(repoPath);

    if (!detection.templateName) {
      output.warning("This repository does not have a template configured");
      output.dim("Use 'cmr repo template install <name>' to add a template");
      return;
    }

    if (!detection.templatePath) {
      output.warning(
        `Template '${detection.templateName}' is configured but not available locally`
      );
      return;
    }

    const files = templateService.listTemplateFiles(detection.templatePath);

    if (files.length === 0) {
      output.warning(`No template files found in ${detection.templateName}`);
      return;
    }

    output.heading("Template Information");
    process.stdout.write("\n");
    process.stdout.write(
      `  ${icons.bullet} Local template: ${chalk.cyan(detection.templateName)}\n`
    );
    process.stdout.write(`  ${icons.bullet} Location: ${chalk.dim(detection.templatePath)}\n`);
    process.stdout.write(`  ${icons.bullet} Files: ${chalk.cyan(String(files.length))}\n`);
    process.stdout.write("\n");

    // Group files by directory and print as a tree
    const groups = new Map<string, string[]>();
    for (const file of files) {
      const dir = file.path;
      if (!groups.has(dir)) groups.set(dir, []);
      groups.get(dir)!.push(file.name);
    }

    // Sort: root (".") first, then alphabetically
    const sortedDirs = Array.from(groups.keys()).sort((a, b) => {
      if (a === ".") return -1;
      if (b === ".") return 1;
      return a.localeCompare(b);
    });

    for (const dir of sortedDirs) {
      const dirFiles = groups.get(dir)!;
      const label = dir === "." ? chalk.bold.dim("/") : chalk.bold.dim(`${dir}/`);
      process.stdout.write(`  ${label}\n`);
      for (const name of dirFiles) {
        process.stdout.write(`    ${name}\n`);
      }
      process.stdout.write("\n");
    }
  });

templateCommand
  .command("list")
  .description("List available templates in the organization")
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
    process.stdout.write("\n");

    for (const template of templates) {
      process.stdout.write(`  ${icons.bullet} ${template.name}\n`);
      process.stdout.write(`    ${chalk.dim(template.path)}\n`);
    }
  });

/**
 * repo template diff - Show differences between template and repository
 */
templateCommand
  .command("diff")
  .description("Show differences between template and repository")
  .option("--summary", "Show summary only")
  .option("--list-new-files", "List files in repository that don't exist in template")
  .option(
    "--list-new-files-pattern <glob>",
    "Filter new files by glob pattern (e.g., '*.md', 'docs/**')"
  )
  .action(
    async (options: {
      summary?: boolean;
      listNewFiles?: boolean;
      listNewFilesPattern?: string;
    }) => {
      const spinner = ora("Computing template differences...").start();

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
        const meta = new ConfigService(repoPath).loadMetadata();
        if (meta?.repo?.type === "template") {
          spinner.stop();
          output.info("This repository is a template baseline — it has no parent template.");
          process.exit(0);
        }
        spinner.fail("No template detected for this repository");
        process.exit(1);
      }

      const result = await templateService.validate(repoPath, detection.templatePath);
      const listedExtraFiles = getListedExtraFiles(
        result.extraFiles,
        options.listNewFiles,
        options.listNewFilesPattern
      );
      const hasListedExtraFiles = listedExtraFiles.length > 0;
      spinner.stop();

      const repoType = resolveRepoType(repoPath);
      const repoTypePolicy = resolveRepoTypePolicy(repoType ? `.${repoType}` : "");
      const isTemplateSource = repoTypePolicy.isTemplateSource ?? false;

      output.heading("Template Diff");
      process.stdout.write("\n");
      process.stdout.write(`  ${icons.bullet} Template: ${detection.templateName}\n`);
      if (isTemplateSource) {
        process.stdout.write(
          `  ${icons.info} This repository is a template source — managed file divergence is expected.\n`
        );
      }
      process.stdout.write("\n");

      // Summary only mode
      if (options.summary) {
        process.stdout.write(
          `  ${result.isValid ? icons.check : isTemplateSource ? icons.info : icons.cross} Managed files: ${result.outdatedFiles.length + result.missingFiles.length > 0 ? "diverged" : "synchronized"}\n`
        );
        if (options.listNewFiles || options.listNewFilesPattern) {
          process.stdout.write(`  ${icons.info} New files: ${listedExtraFiles.length}\n`);
        }
        process.stdout.write("\n");

        if (isTemplateSource ? hasListedExtraFiles : !result.isValid || hasListedExtraFiles) {
          process.exit(1);
        }
        return;
      }

      // Full diff output
      if (result.isValid && !hasListedExtraFiles) {
        process.stdout.write(`  ${icons.check} All files synchronized\n`);
      } else {
        if (result.missingFiles.length > 0) {
          if (isTemplateSource) {
            process.stdout.write(
              `  ${icons.info} Missing files (${result.missingFiles.length}):\n`
            );
            for (const file of result.missingFiles) {
              process.stdout.write(`    ${chalk.dim("-")} ${file}\n`);
            }
          } else {
            process.stdout.write(
              `  ${icons.cross} Missing files (${result.missingFiles.length}):\n`
            );
            for (const file of result.missingFiles) {
              process.stdout.write(`    ${chalk.red("-")} ${file}\n`);
            }
          }
          process.stdout.write("\n");
        }

        if (result.outdatedFiles.length > 0) {
          if (isTemplateSource) {
            process.stdout.write(
              `  ${icons.info} Outdated files (${result.outdatedFiles.length}):\n`
            );
            for (const file of result.outdatedFiles) {
              process.stdout.write(`    ${chalk.dim("~")} ${file}\n`);
            }
          } else {
            process.stdout.write(
              `  ${icons.warning} Outdated files (${result.outdatedFiles.length}):\n`
            );
            for (const file of result.outdatedFiles) {
              process.stdout.write(`    ${chalk.yellow("~")} ${file}\n`);
            }
          }
          process.stdout.write("\n");
        }

        if (options.listNewFiles || options.listNewFilesPattern) {
          if (listedExtraFiles.length > 0) {
            const suffix = options.listNewFilesPattern
              ? ` matching '${options.listNewFilesPattern}'`
              : "";
            process.stdout.write(
              `  ${icons.info} New files (${listedExtraFiles.length})${suffix}:\n`
            );
            for (const file of listedExtraFiles) {
              process.stdout.write(`    ${chalk.cyan("+")} ${file}\n`);
            }
            process.stdout.write("\n");
          } else {
            const suffix = options.listNewFilesPattern
              ? ` matching '${options.listNewFilesPattern}'`
              : "";
            process.stdout.write(`  ${icons.info} No new files found${suffix}\n`);
            process.stdout.write("\n");
          }
        }
      }

      // Exit with error if any issues (template sources only fail for extra files)
      if (isTemplateSource ? hasListedExtraFiles : !result.isValid || hasListedExtraFiles) {
        process.exit(1);
      }
    }
  );

/**
 * repo template clear - Remove extra files (files not in the template)
 */
templateCommand
  .command("clear")
  .description("Remove files in the repository that are not part of the template")
  .option("--dry-run", "Show what would be removed without making changes")
  .option("-p, --pattern <glob>", "Only remove files matching this glob pattern")
  .option("-y, --yes", "Skip confirmation prompt")
  .action(async (options: { dryRun?: boolean; pattern?: string; yes?: boolean }) => {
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

    spinner.text = "Computing extra files...";
    const result = await templateService.validate(repoPath, detection.templatePath);
    spinner.stop();

    let extraFiles = result.extraFiles;
    if (options.pattern) {
      extraFiles = extraFiles.filter((f) => matchesGlobPattern(f, options.pattern!));
    }

    if (extraFiles.length === 0) {
      const suffix = options.pattern ? ` matching '${options.pattern}'` : "";
      output.info(`No extra files found${suffix}`);
      return;
    }

    output.heading("Template Clear");
    process.stdout.write("\n");
    const suffix = options.pattern ? ` matching '${options.pattern}'` : "";
    process.stdout.write(
      `  ${icons.info} Extra files to remove${suffix} (${extraFiles.length}):\n`
    );
    for (const file of extraFiles) {
      process.stdout.write(`    ${chalk.red("-")} ${file}\n`);
    }
    process.stdout.write("\n");

    if (options.dryRun) {
      process.stdout.write(`  ${icons.info} Dry run — no files removed\n`);
      return;
    }

    if (!options.yes) {
      const { default: readline } = await import("node:readline");
      const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
      const answer = await new Promise<string>((resolve) => {
        rl.question(`  Remove ${extraFiles.length} file(s)? [y/N] `, resolve);
      });
      rl.close();
      if (answer.trim().toLowerCase() !== "y") {
        process.stdout.write(`  ${icons.info} Cancelled\n`);
        return;
      }
    }

    let removed = 0;
    let failed = 0;
    for (const file of extraFiles) {
      const absPath = join(repoPath, file);
      try {
        rmSync(absPath, { recursive: true, force: true });
        process.stdout.write(`  ${icons.check} Removed: ${chalk.dim(file)}\n`);
        removed++;
      } catch (err) {
        process.stdout.write(
          `  ${icons.cross} Failed:  ${chalk.red(file)} — ${err instanceof Error ? err.message : String(err)}\n`
        );
        failed++;
      }
    }

    process.stdout.write("\n");
    if (failed === 0) {
      process.stdout.write(`  ${icons.check} Removed ${removed} file(s)\n`);
    } else {
      process.stdout.write(`  ${icons.warning} Removed ${removed} file(s), ${failed} failed\n`);
    }
  });

/**
 * repo template reset - Reset files from template
 */
templateCommand
  .command("reset")
  .description("Reset documentation from template")
  .option("--dry-run", "Show what would be reset without making changes")
  .option("--overwrite", "Overwrite existing files (default: copy all)")
  .option("-y, --yes", "Skip confirmation prompts")
  .option("-p, --pattern <glob>", "Only reset files matching this glob (e.g. README.md, docs/**)")
  .action(
    async (options: { dryRun?: boolean; overwrite?: boolean; yes?: boolean; pattern?: string }) => {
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
        const meta = new ConfigService(repoPath).loadMetadata();
        if (meta?.repo?.type === "template") {
          spinner.stop();
          output.info("This repository is a template baseline — it has no parent template.");
          process.exit(0);
        }
        spinner.fail("No template detected for this repository");
        process.exit(1);
      }

      const result = templateService.reset(repoPath, detection.templatePath, {
        dryRun: options.dryRun,
        overwrite: options.overwrite,
        pattern: options.pattern,
      });

      if (!options.dryRun) {
        const settings = new ConfigService(repoPath);
        const currentMeta = settings.loadMetadata() ?? {};
        settings.saveMetadata({
          ...currentMeta,
          repo: {
            ...(currentMeta.repo ?? {}),
            template: detection.templateName,
            templateHash: await templateService.resolveTemplateHash(detection.templatePath),
          },
        });
      }

      spinner.stop();

      output.heading("Template Reset");
      process.stdout.write("\n");
      process.stdout.write(`  ${icons.bullet} Template: ${detection.templateName}\n`);
      process.stdout.write("\n");

      if (options.dryRun) {
        output.info("Dry-run mode: no changes made");
        process.stdout.write("\n");
      }

      if (result.resetFiles.length > 0) {
        process.stdout.write(
          `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would reset" : "Reset"} ${result.resetFiles.length} files:\n`
        );
        for (const file of result.resetFiles) {
          process.stdout.write(`    ${chalk.green("+")} ${file}\n`);
        }
      } else {
        process.stdout.write(`  ${icons.info} No files to reset\n`);
      }
    }
  );

/**
 * repo template update - Check for pending template updates (read-only, like apt update)
 */
templateCommand
  .command("update")
  .description("Check for pending template updates (no file writes)")
  .option("-b, --branch <branch>", "Check updates against a specific branch")
  .option("--diff", "Show a per-file summary and unified diff of the pending changes")
  .action(async (options: { branch?: string; diff?: boolean }) => {
    const spinner = ora("Checking for template updates...").start();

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
      const meta = new ConfigService(repoPath).loadMetadata();
      if (meta?.repo?.type === "template") {
        spinner.stop();
        output.info("This repository is a template baseline — it has no parent template.");
        process.exit(0);
      }
      spinner.fail("No template detected for this repository");
      process.exit(1);
    }

    const result = await templateService.checkUpdates(repoPath, detection.templatePath);
    spinner.succeed("Fetched remote template refs");

    output.heading("Template Update");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Template: ${detection.templateName}\n`);
    if (options.branch) {
      process.stdout.write(`  ${icons.bullet} Branch: ${chalk.cyan(options.branch)}\n`);
    }
    process.stdout.write("\n");

    const localShort = result.localHash ? result.localHash.slice(0, 12) : chalk.dim("(none)");
    const upstreamShort = result.upstreamHash
      ? result.upstreamHash.slice(0, 12)
      : chalk.dim("(none)");
    const hashesMatch =
      result.localHash && result.upstreamHash && result.localHash === result.upstreamHash;
    process.stdout.write(`  ${icons.bullet} Applied:  ${localShort}\n`);
    process.stdout.write(`  ${icons.bullet} Remote:   ${upstreamShort}\n`);
    process.stdout.write(
      `  ${hashesMatch ? icons.check : icons.info} Hashes:   ${hashesMatch ? chalk.green("match") : chalk.yellow("differ")}\n`
    );
    process.stdout.write("\n");

    if (!result.hasUpdates) {
      process.stdout.write(`  ${icons.check} No pending updates — repository is up to date\n`);
      return;
    }

    if (result.addableFiles.length > 0) {
      process.stdout.write(`  ${icons.info} New files (${result.addableFiles.length}):\n`);
      for (const file of result.addableFiles) {
        process.stdout.write(`    ${chalk.green("+")} ${file}\n`);
      }
      process.stdout.write("\n");
    }

    if (result.updatableFiles.length > 0) {
      process.stdout.write(`  ${icons.warning} Changed files (${result.updatableFiles.length}):\n`);
      for (const file of result.updatableFiles) {
        process.stdout.write(`    ${chalk.yellow("~")} ${file}\n`);
      }
      process.stdout.write("\n");
    }

    if (result.deletableFiles.length > 0) {
      process.stdout.write(`  ${icons.info} Removable files (${result.deletableFiles.length}):\n`);
      for (const file of result.deletableFiles) {
        process.stdout.write(`    ${chalk.red("-")} ${file}\n`);
      }
      process.stdout.write("\n");
    }

    if (options.diff) {
      // Compare against the upstream revision: the local template checkout is not pulled by `update`
      printTemplateChangeDiffs(
        await templateService.previewUpstreamUpgrade(
          repoPath,
          detection.templatePath,
          result.upstreamHash
        )
      );
    }

    output.dim("Run 'cmr repo template upgrade' to apply these changes.");
  });

/**
 * repo template upgrade - Apply template updates (like apt upgrade)
 */
templateCommand
  .command("upgrade")
  .description("Apply template updates to the repository")
  .option("-b, --branch <branch>", "Switch template to this branch before upgrading")
  .option("--dry-run", "Show what would be changed without making changes")
  .option(
    "--overwrite",
    "Discard local edits and take the template version (default: three-way merge)"
  )
  .option("-y, --yes", "Skip confirmation prompts")
  .option("-i, --interactive", "Confirm each file change individually")
  .option("--delete", "Also remove files no longer managed by the template")
  .option("-f, --force", "Apply even with uncommitted changes")
  .option("--diff", "Show a per-file summary and unified diff of the changes before applying them")
  .action(
    async (options: {
      branch?: string;
      dryRun?: boolean;
      overwrite?: boolean;
      yes?: boolean;
      interactive?: boolean;
      delete?: boolean;
      force?: boolean;
      diff?: boolean;
    }) => {
      const spinner = ora("Detecting template...").start();

      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath || !orgPath) {
        spinner.fail("Not in a valid repository");
        process.exit(1);
      }

      const git = new GitClient(repoPath);

      // Safety check: uncommitted changes
      // Allow dirty tree when all changes are in template-managed files (e.g. after docs fix)
      if (!options.force && !options.dryRun) {
        const hasChanges = await git.hasChanges();
        if (hasChanges) {
          const templateService0 = new TemplateService(orgPath);
          const detection0 = templateService0.detect(repoPath);
          let hasExternalChanges = true;
          if (detection0.templatePath) {
            const managedPaths = new Set(
              templateService0.listTemplateFiles(detection0.templatePath).map((f) => f.path)
            );
            const status = await git.getStatus();
            const allChanged = [
              ...status.modified,
              ...status.created,
              ...status.deleted,
              ...status.staged,
            ];
            hasExternalChanges = allChanged.some((f) => !managedPaths.has(f));
          }
          if (hasExternalChanges) {
            spinner.fail("Working tree has uncommitted changes. Use --force to proceed anyway.");
            process.exit(1);
          }
          // Only template-managed files are dirty — safe to proceed
          spinner.text = "Uncommitted changes are in template-managed files — proceeding...";
        }
      }

      const templateService = new TemplateService(orgPath);
      const detection = templateService.detect(repoPath);

      if (!detection.templateName || !detection.templatePath) {
        const meta = new ConfigService(repoPath).loadMetadata();
        if (meta?.repo?.type === "template") {
          spinner.stop();
          output.info("This repository is a template baseline — it has no parent template.");
          process.exit(0);
        }
        spinner.fail("No template detected for this repository");
        process.exit(1);
      }

      // Fetch + checkout + pull inside .chimera-lab/.template directly.
      // Works whether the directory is a registered git submodule or a plain clone,
      // and handles detached HEAD state (common in submodules after 'git submodule update').
      if (!options.dryRun) {
        const templateSubPath = join(repoPath, ".chimera-lab", ".template");
        if (detection.templatePath === templateSubPath && safeIsDirectory(templateSubPath)) {
          try {
            const templateGit = new GitClient(templateSubPath);
            if (await templateGit.isRepo()) {
              // Determine target branch: -b option → .gitmodules config → "main"
              const branch =
                options.branch ??
                (await git.getSubmoduleBranch(".chimera-lab/.template")) ??
                "main";

              spinner.text = `Fetching template (branch '${branch}')...`;
              await templateGit.getRawGit().fetch();

              // Checkout the branch (exits detached HEAD, creates local branch if needed)
              spinner.text = `Checking out template branch '${branch}'...`;
              await templateGit.checkout(branch);

              // Pull to advance to the latest remote commit
              spinner.text = `Pulling template branch '${branch}'...`;
              await templateGit.pull("origin", branch);

              spinner.succeed(`Template updated to latest '${branch}'`);
            }
          } catch (err) {
            spinner.warn(
              `Could not pull template (offline?): ${err instanceof Error ? err.message : String(err)}`
            );
          }
        }
      }

      spinner.text = "Computing pending changes...";

      if (options.diff) {
        // Shown before any confirmation prompt, so interactive mode sees the full picture first
        spinner.stop();
        printTemplateChangeDiffs(
          templateService.previewUpgrade(repoPath, detection.templatePath, {
            dryRun: options.dryRun,
            overwrite: options.overwrite,
            delete: options.delete,
          })
        );
      }

      // In interactive or delete mode, get the pending list first
      let acceptedFiles: string[] | undefined;

      if (options.interactive || options.delete) {
        const check = await templateService.checkUpdates(repoPath, detection.templatePath);
        spinner.stop();

        if (options.interactive) {
          const pendingFiles = [...check.addableFiles, ...check.updatableFiles];
          if (pendingFiles.length === 0 && check.deletableFiles.length === 0) {
            output.info("No pending changes — repository is up to date");
            return;
          }

          acceptedFiles = [];
          if (pendingFiles.length > 0) {
            process.stdout.write("\n");
            output.heading("Interactive Upgrade");
            process.stdout.write("\n");

            for (const file of pendingFiles) {
              const isNew = check.addableFiles.includes(file);
              const label = isNew ? chalk.green("+ new") : chalk.yellow("~ changed");
              const { accept } = await inquirer.prompt<{ accept: boolean }>([
                {
                  type: "confirm",
                  name: "accept",
                  message: `  [${label}] ${file}`,
                  default: true,
                },
              ]);
              if (accept) {
                acceptedFiles.push(file);
              }
            }
          }

          // Handle deletions in interactive mode
          if (options.delete && check.deletableFiles.length > 0) {
            process.stdout.write("\n");
            const deletionAccepted: string[] = [];
            for (const file of check.deletableFiles) {
              const { accept } = await inquirer.prompt<{ accept: boolean }>([
                {
                  type: "confirm",
                  name: "accept",
                  message: `  [${chalk.red("- remove")}] ${file}`,
                  default: false,
                },
              ]);
              if (accept) {
                deletionAccepted.push(file);
              }
            }
            // Set delete flag to only accepted deletions by filtering via accepted files
            // (upgrade will handle --delete based on the full managed set)
            if (deletionAccepted.length === 0) {
              options = { ...options, delete: false };
            }
          }
        } else if (options.delete && check.deletableFiles.length > 0 && !options.yes) {
          // Non-interactive delete: confirm before removing files
          spinner.stop();
          process.stdout.write("\n");
          process.stdout.write(`  ${icons.warning} The following files will be removed:\n`);
          for (const file of check.deletableFiles) {
            process.stdout.write(`    ${chalk.red("-")} ${file}\n`);
          }
          process.stdout.write("\n");

          const { confirmed } = await inquirer.prompt<{ confirmed: boolean }>([
            {
              type: "confirm",
              name: "confirmed",
              message: `Remove ${check.deletableFiles.length} file(s)?`,
              default: false,
            },
          ]);

          if (!confirmed) {
            output.warning("Deletion cancelled — running upgrade without --delete");
            options = { ...options, delete: false };
          }
        }
      } else {
        spinner.stop();
      }

      const result = templateService.upgrade(repoPath, detection.templatePath, {
        dryRun: options.dryRun,
        overwrite: options.overwrite,
        delete: options.delete,
        files: acceptedFiles,
      });

      if (!options.dryRun) {
        const settings = new ConfigService(repoPath);
        const currentMeta = settings.loadMetadata() ?? {};
        settings.saveMetadata({
          ...currentMeta,
          repo: {
            ...(currentMeta.repo ?? {}),
            template: detection.templateName,
            templateHash: await templateService.resolveTemplateHash(detection.templatePath),
          },
        });
      }

      output.heading("Template Upgrade");
      process.stdout.write("\n");
      process.stdout.write(`  ${icons.bullet} Template: ${detection.templateName}\n`);
      if (options.branch) {
        process.stdout.write(`  ${icons.bullet} Branch: ${chalk.cyan(options.branch)}\n`);
      }
      process.stdout.write("\n");

      if (options.dryRun) {
        output.info("Dry-run mode: no changes made");
        process.stdout.write("\n");
      }

      if (result.addedFiles.length > 0) {
        process.stdout.write(
          `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would add" : "Added"} ${result.addedFiles.length} files:\n`
        );
        for (const file of result.addedFiles) {
          process.stdout.write(`    ${chalk.green("+")} ${file}\n`);
        }
        process.stdout.write("\n");
      }

      if (result.updatedFiles.length > 0) {
        process.stdout.write(
          `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would update" : "Updated"} ${result.updatedFiles.length} files:\n`
        );
        for (const file of result.updatedFiles) {
          process.stdout.write(`    ${chalk.cyan("~")} ${file}\n`);
        }
        process.stdout.write("\n");
      }

      if (result.conflictedFiles.length > 0) {
        process.stdout.write(
          `  ${icons.warning} ${result.conflictedFiles.length} files have merge conflicts:\n`
        );
        for (const file of result.conflictedFiles) {
          process.stdout.write(`    ${chalk.red("!")} ${file}\n`);
        }
        output.dim("Resolve the <<<<<<< / ======= / >>>>>>> markers, then commit.");
        process.stdout.write("\n");
      }

      if (result.skippedFiles.length > 0) {
        process.stdout.write(
          `  ${icons.info} Skipped ${result.skippedFiles.length} locally modified files\n`
        );
        output.dim("Use --overwrite to take the template version instead.");
        process.stdout.write("\n");
      }

      if (result.deletedFiles.length > 0) {
        process.stdout.write(
          `  ${options.dryRun ? icons.info : icons.check} ${options.dryRun ? "Would remove" : "Removed"} ${result.deletedFiles.length} files:\n`
        );
        for (const file of result.deletedFiles) {
          process.stdout.write(`    ${chalk.red("-")} ${file}\n`);
        }
        process.stdout.write("\n");
      }

      if (
        result.addedFiles.length === 0 &&
        result.updatedFiles.length === 0 &&
        result.deletedFiles.length === 0 &&
        result.conflictedFiles.length === 0
      ) {
        process.stdout.write(`  ${icons.info} No changes — repository is up to date\n`);
      }
    }
  );

templateCommand
  .command("repair-origin")
  .description(
    "Repair GitHub template origin for a repository created without a template.\n\n" +
      "Creates a local backup, archives the old remote repo, creates a new repo from\n" +
      "the correct template, and pushes the existing history to the new repo."
  )
  .option("--dry-run", "Show preflight results and checkpoint plan without making any changes")
  .option(
    "--template <name>",
    "Explicit template name to use (e.g. org.template) — overrides auto-detection"
  )
  .option(
    "--backup-dir <path>",
    "Directory for local backups (default: ~/.chimera-lab/backups/<date>)"
  )
  .option("--skip-backup", "Skip local backup step (requires --force)")
  .option("--force", "Skip safety guards (required for --skip-backup)")
  .option("-y, --yes", "Skip interactive confirmation prompts")
  .action(
    async (options: {
      dryRun?: boolean;
      template?: string;
      backupDir?: string;
      skipBackup?: boolean;
      force?: boolean;
      yes?: boolean;
    }) => {
      if (options.skipBackup && !options.force) {
        output.error("--skip-backup requires --force");
        process.exit(1);
      }

      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      // ── Preflight ──────────────────────────────────────────────────────────
      const spinner = ora("Running preflight checks...").start();
      const service = new RepairOriginService(orgPath ?? repoPath);
      const preflight = await service.runPreflight(repoPath, options.template);
      spinner.stop();

      output.heading("Repair Origin — Preflight");
      process.stdout.write("\n");
      process.stdout.write(
        `  ${preflight.workingTreeClean ? icons.check : icons.cross} Working tree: ${preflight.workingTreeClean ? chalk.green("clean") : chalk.red("dirty")}\n`
      );
      process.stdout.write(
        `  ${preflight.remoteReachable ? icons.check : icons.cross} GitHub remote: ${preflight.remoteReachable ? chalk.green("reachable") : chalk.red("unreachable")}\n`
      );
      process.stdout.write(
        `  ${preflight.githubTemplateMissing ? icons.check : icons.warning} Template origin: ${preflight.githubTemplateMissing ? chalk.green("missing (repair needed)") : chalk.yellow("already set")}\n`
      );
      if (preflight.owner && preflight.repoName) {
        process.stdout.write(
          `  ${icons.bullet} Repository: ${chalk.cyan(`${preflight.owner}/${preflight.repoName}`)}\n`
        );
      }
      if (preflight.templateName) {
        process.stdout.write(`  ${icons.bullet} Template: ${chalk.cyan(preflight.templateName)}\n`);
      }
      process.stdout.write("\n");

      if (preflight.issues.length > 0) {
        output.warning("Preflight issues found:");
        for (const issue of preflight.issues) {
          process.stdout.write(`  ${icons.cross} ${chalk.red(issue)}\n`);
        }
        process.stdout.write("\n");
      }

      if (!preflight.canProceed) {
        output.error("Preflight failed — resolve issues above before retrying");
        process.exit(1);
      }

      // ── Checkpoint plan (dry-run) ──────────────────────────────────────────
      const plan = service.buildCheckpointPlan(preflight);

      if (options.dryRun) {
        output.info("Dry-run mode: no changes will be made");
        process.stdout.write("\n");
        output.heading("Execution Plan");
        process.stdout.write("\n");
        for (let i = 0; i < plan.length; i++) {
          process.stdout.write(`  ${chalk.dim(`${i + 1}.`)} ${plan[i]!.label}\n`);
        }
        process.stdout.write("\n");
        return;
      }

      // ── Confirmation ───────────────────────────────────────────────────────
      if (!options.yes) {
        process.stdout.write(
          chalk.yellow(
            `  ${icons.warning} This operation will archive the remote repo and create a new one.`
          ) + "\n"
        );
        process.stdout.write(
          chalk.dim(`     A local backup will be created before any remote changes are made.`) +
            "\n"
        );
        process.stdout.write("\n");

        const { confirmed } = await inquirer.prompt<{ confirmed: boolean }>([
          {
            type: "confirm",
            name: "confirmed",
            message: `Proceed with repair-origin for ${preflight.owner}/${preflight.repoName}?`,
            default: false,
          },
        ]);

        if (!confirmed) {
          output.warning("Cancelled by user");
          process.exit(0);
        }
        process.stdout.write("\n");
      }

      // ── Execute checkpoints ────────────────────────────────────────────────
      output.heading("Repair Origin — Executing");
      process.stdout.write("\n");

      const checkpointSpinners = new Map<string, ReturnType<typeof ora>>();
      for (const cp of plan) {
        const s = ora(`  ${cp.label}`).start();
        checkpointSpinners.set(cp.id, s);
        s.stop(); // we'll manage state via result
      }

      // Run with single overall spinner (ora doesn't support multi-line well)
      const execSpinner = ora("Starting...").start();

      const result = await service.execute(repoPath, preflight, {
        backupDir: options.backupDir,
        skipBackup: options.skipBackup,
        force: options.force,
        dryRun: false,
      });

      execSpinner.stop();
      process.stdout.write("\n");

      // Print checkpoint results
      for (const cp of result.checkpoints) {
        const statusIcon =
          cp.status === "done"
            ? icons.check
            : cp.status === "skipped"
              ? icons.info
              : cp.status === "failed"
                ? icons.cross
                : icons.bullet;
        const statusColor =
          cp.status === "done"
            ? chalk.green
            : cp.status === "skipped"
              ? chalk.dim
              : cp.status === "failed"
                ? chalk.red
                : chalk.white;
        process.stdout.write(`  ${statusIcon} ${statusColor(cp.label)}\n`);
        if (cp.error) {
          process.stdout.write(`    ${chalk.red(cp.error)}\n`);
        }
      }
      process.stdout.write("\n");

      if (!result.success) {
        output.error(result.error ?? "Repair failed");
        process.stdout.write("\n");
        process.stdout.write(
          chalk.yellow("  Rollback instructions are included in the error message above.") + "\n"
        );
        if (result.backupBundlePath) {
          process.stdout.write(
            `  ${icons.bullet} Local backup bundle: ${chalk.cyan(result.backupBundlePath)}\n`
          );
        }
        if (result.backupMirrorPath) {
          process.stdout.write(
            `  ${icons.bullet} Local mirror backup: ${chalk.cyan(result.backupMirrorPath)}\n`
          );
        }
        process.exit(1);
      }

      // ── Success summary ───────────────────────────────────────────────────
      output.success("Repair complete!");
      process.stdout.write("\n");
      if (result.archivedRepoName) {
        process.stdout.write(
          `  ${icons.bullet} Archived old repo as: ${chalk.dim(result.archivedRepoName)}\n`
        );
      }
      if (result.newRemoteUrl) {
        process.stdout.write(
          `  ${icons.check} New remote URL: ${chalk.cyan(result.newRemoteUrl)}\n`
        );
      }
      if (result.backupBundlePath) {
        process.stdout.write(
          `  ${icons.bullet} Bundle backup: ${chalk.cyan(result.backupBundlePath)}\n`
        );
      }
      if (result.backupMirrorPath) {
        process.stdout.write(
          `  ${icons.bullet} Mirror backup: ${chalk.cyan(result.backupMirrorPath)}\n`
        );
      }
      process.stdout.write("\n");
    }
  );

repoCommand.addCommand(templateCommand);

function relativePathFromRepo(repoPath: string, targetPath: string): string {
  if (targetPath.startsWith(repoPath)) {
    return targetPath.slice(repoPath.length + 1);
  }

  return targetPath;
}

function safeIsDirectory(path: string): boolean {
  try {
    return statSync(path).isDirectory();
  } catch {
    return false;
  }
}

/**
 * Remove the git modules cache for .chimera-lab/.template.
 *
 * Resolves the real git dir via `git rev-parse --git-dir` so this works
 * both for normal repos and for repos that are themselves submodules (where
 * `.git` is a file pointing to the parent's `.git/modules/<name>` dir).
 *
 * Also handles the edge case where `.git/modules/.chimera-lab` is a file
 * rather than a directory (partial crash from a previous uninstall).
 */
async function cleanGitModulesCache(repoPath: string): Promise<void> {
  let gitDir: string;
  try {
    const raw = new GitClient(repoPath).getRawGit();
    const result = (await raw.revparse(["--git-dir"])).trim();
    // result is either an absolute path or relative to repoPath
    gitDir = result.startsWith("/") ? result : join(repoPath, result);
  } catch {
    // Fallback: assume conventional .git directory
    gitDir = join(repoPath, ".git");
  }

  const gitModulesPath = join(gitDir, "modules", ".chimera-lab", ".template");
  const gitModulesParent = dirname(gitModulesPath); // <gitDir>/modules/.chimera-lab
  try {
    rmSync(gitModulesPath, { recursive: true, force: true });
  } catch {
    // gitModulesPath is unreachable — likely because the parent .chimera-lab entry
    // is a file rather than a directory. Remove the parent file instead.
    try {
      if (existsSync(gitModulesParent) && !statSync(gitModulesParent).isDirectory()) {
        unlinkSync(gitModulesParent);
      }
    } catch {
      /* best effort */
    }
  }
}

function buildTemplateRemoteUrl(templateName: string): string {
  return `git@github.com:chimera-lab/${templateName}.git`;
}

async function installTemplateSubmodule(
  repoPath: string,
  remoteUrl: string,
  templateRefPath: string
): Promise<{ added: boolean; replaced?: boolean; reason?: string }> {
  const git = new GitClient(repoPath).getRawGit();
  const relativeTemplatePath = ".chimera-lab/.template";

  const wasReplacing = safeIsDirectory(templateRefPath);

  if (wasReplacing) {
    // Check if the existing directory already points to the same remote
    try {
      const templateGit = new GitClient(templateRefPath);
      if (await templateGit.isRepo()) {
        const existingRemote = await templateGit.getRemoteUrl("origin");
        if (existingRemote && existingRemote.trim() === remoteUrl.trim()) {
          return { added: false, reason: "already exists" };
        }
      }
    } catch {
      // Can't read remote — fall through to full removal and re-add
    }

    // Remote differs (or unreadable) — run full uninstall before re-adding
    const removed = await uninstallTemplateSubmodule(repoPath);
    if (!removed) {
      return { added: false, reason: "failed to remove existing submodule" };
    }
  } else {
    // Working tree directory doesn't exist, but a stale .git/modules cache
    // may remain (e.g. from a previously crashed uninstall). Clear it now
    // so git submodule add does not reuse the old cached repo.
    await cleanGitModulesCache(repoPath);
  }

  if (existsSync(templateRefPath)) {
    unlinkSync(templateRefPath);
  }

  try {
    await git.raw(["submodule", "add", remoteUrl, relativeTemplatePath]);
    await git.raw(["submodule", "update", "--init", relativeTemplatePath]);
    return { added: true, replaced: wasReplacing };
  } catch (error) {
    return {
      added: false,
      reason: error instanceof Error ? error.message : "failed to add submodule",
    };
  }
}

async function uninstallTemplateSubmodule(repoPath: string): Promise<boolean> {
  const git = new GitClient(repoPath).getRawGit();
  const relativeTemplatePath = ".chimera-lab/.template";
  const templateRefPath = join(repoPath, relativeTemplatePath);

  try {
    await git.raw(["submodule", "deinit", "-f", relativeTemplatePath]);
  } catch {
    // Best effort.
  }

  try {
    await git.raw(["rm", "-f", relativeTemplatePath]);
  } catch {
    try {
      rmSync(templateRefPath, { recursive: true, force: true });
    } catch {
      return false;
    }
  }

  await cleanGitModulesCache(repoPath);
  return true;
}
