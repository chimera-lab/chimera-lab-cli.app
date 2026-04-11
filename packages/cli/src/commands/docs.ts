/**
 * Docs command group
 *
 * Commands: list, check, fix
 */

import { Command } from "commander";
import { readFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";
import { globSync } from "glob";
import ora from "ora";
import chalk from "chalk";
import {
  createAllRules,
  createRulesExcept,
  DocumentProcessor,
  type DocumentRule,
} from "@chimera-lab/rules";
import { output, printTable, icons } from "../utils/console.js";
import { getIgnorePatterns } from "../utils/submodules.js";

export const docsCommand = new Command("docs").description(
  "Documentation validation and management"
);

/**
 * docs list - List markdown files
 */
docsCommand
  .command("list")
  .description("List all markdown files in repository")
  .option("-p, --pattern <pattern>", "Glob pattern", "**/*.md")
  .option("--json", "Output as JSON")
  .action(async (options: { pattern: string; json?: boolean }) => {
    const cwd = process.cwd();
    const pattern = options.pattern;
    const ignore = await getIgnorePatterns(cwd);

    const files = globSync(pattern, {
      cwd,
      ignore,
    });

    if (options.json) {
      console.log(JSON.stringify(files, null, 2));
      return;
    }

    output.heading(`Markdown files (${files.length})`);
    output.list(files);
  });

/**
 * docs check - Validate documentation
 */
docsCommand
  .command("check")
  .description("Validate markdown documentation")
  .argument("[files...]", "Files to check (default: all .md files)")
  .option("-r, --rule <rules...>", "Run only specific rules")
  .option("-x, --exclude <rules...>", "Exclude specific rules")
  .option("--json", "Output as JSON")
  .option("-v, --verbose", "Show all issues including info")
  .action(
    async (
      files: string[],
      options: {
        rule?: string[];
        exclude?: string[];
        json?: boolean;
        verbose?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Validating documentation...").start();
      const ignore = await getIgnorePatterns(cwd);

      // Find files to check
      let targetFiles = files;
      if (targetFiles.length === 0) {
        targetFiles = globSync("**/*.md", {
          cwd,
          ignore,
          absolute: true,
        });
      } else {
        targetFiles = targetFiles.map((f) => resolve(cwd, f));
      }

      // Filter existing files
      targetFiles = targetFiles.filter((f) => existsSync(f));

      if (targetFiles.length === 0) {
        spinner.warn("No markdown files found");
        return;
      }

      // Create rules
      let rules: DocumentRule[];
      if (options.rule?.length) {
        rules = createAllRules().filter((r) => options.rule!.includes(r.name));
      } else if (options.exclude?.length) {
        rules = createRulesExcept(options.exclude);
      } else {
        rules = createAllRules();
      }

      // Process files
      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: {},
      });

      const result = processor.processFiles(targetFiles);

      spinner.stop();

      // Output results
      if (options.json) {
        console.log(JSON.stringify(result, null, 2));
        return;
      }

      // Summary
      console.log();
      output.heading("Validation Results");
      console.log();

      console.log(
        `  ${icons.bullet} Files checked: ${chalk.bold(result.totalDocuments)}`
      );
      console.log(
        `  ${result.invalidDocuments > 0 ? icons.cross : icons.check} Valid: ${chalk.bold(result.validDocuments)}/${result.totalDocuments}`
      );
      console.log(
        `  ${result.totalErrors > 0 ? icons.cross : icons.check} Errors: ${chalk.bold.red(result.totalErrors)}`
      );
      console.log(
        `  ${result.totalWarnings > 0 ? icons.warning : icons.check} Warnings: ${chalk.bold.yellow(result.totalWarnings)}`
      );
      console.log();

      // Show issues per file
      for (const fileResult of result.results) {
        if (fileResult.issues.length === 0) continue;

        // Filter by severity
        const issues = options.verbose
          ? fileResult.issues
          : fileResult.issues.filter((i) => i.severity !== "info");

        if (issues.length === 0) continue;

        const relativePath = fileResult.filePath.replace(cwd + "/", "");
        console.log(chalk.bold(relativePath));

        for (const issue of issues) {
          const icon =
            issue.severity === "error"
              ? icons.cross
              : issue.severity === "warning"
                ? icons.warning
                : icons.info;
          const line = issue.line ? chalk.dim(`:${issue.line}`) : "";
          console.log(`  ${icon} ${chalk.dim(`[${issue.rule}]`)}${line} ${issue.message}`);
        }
        console.log();
      }

      // Exit with error code if issues found
      if (result.totalErrors > 0) {
        process.exit(1);
      }
    }
  );

/**
 * docs fix - Fix documentation issues
 */
docsCommand
  .command("fix")
  .description("Fix documentation issues")
  .argument("[files...]", "Files to fix (default: all .md files)")
  .option("--dry-run", "Show what would be fixed without making changes")
  .option("-r, --rule <rules...>", "Run only specific rules")
  .action(
    async (
      files: string[],
      options: { dryRun?: boolean; rule?: string[] }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Finding fixable issues...").start();
      const ignore = await getIgnorePatterns(cwd);

      // Find files
      let targetFiles = files;
      if (targetFiles.length === 0) {
        targetFiles = globSync("**/*.md", {
          cwd,
          ignore,
          absolute: true,
        });
      } else {
        targetFiles = targetFiles.map((f) => resolve(cwd, f));
      }

      targetFiles = targetFiles.filter((f) => existsSync(f));

      if (targetFiles.length === 0) {
        spinner.warn("No markdown files found");
        return;
      }

      // Create rules with fix capability
      let rules = createAllRules().filter((r) => r.fix !== undefined);
      if (options.rule?.length) {
        rules = rules.filter((r) => options.rule!.includes(r.name));
      }

      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: {},
        fix: true,
      });

      let fixedCount = 0;

      for (const file of targetFiles) {
        const fixed = processor.fixFile(file);
        if (fixed !== null) {
          const relativePath = file.replace(cwd + "/", "");
          if (options.dryRun) {
            console.log(`Would fix: ${relativePath}`);
          } else {
            const { writeFileSync } = await import("node:fs");
            writeFileSync(file, fixed);
            console.log(`Fixed: ${relativePath}`);
          }
          fixedCount++;
        }
      }

      spinner.stop();

      if (fixedCount === 0) {
        output.success("No fixable issues found");
      } else if (options.dryRun) {
        output.info(`Would fix ${fixedCount} file(s)`);
      } else {
        output.success(`Fixed ${fixedCount} file(s)`);
      }
    }
  );
