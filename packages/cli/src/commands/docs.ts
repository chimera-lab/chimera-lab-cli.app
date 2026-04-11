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
import {
  extractDirectives,
  getFragmentUrl,
  type FragmentDirective,
  type LlmDirective,
  type IgnoreDirective,
} from "@chimera-lab/core";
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

/**
 * docs headers - Headers validation subgroup
 */
const headersCommand = new Command("headers").description(
  "Header validation commands"
);

headersCommand
  .command("validate")
  .description("Validate headers in markdown files")
  .argument("[file]", "File to validate")
  .option("--show-valid", "Show valid headers too")
  .action(async (file: string | undefined, options: { showValid?: boolean }) => {
    const cwd = process.cwd();
    const spinner = ora("Validating headers...").start();

    let targetFiles: string[];
    if (file) {
      targetFiles = [resolve(cwd, file)];
    } else {
      const ignore = await getIgnorePatterns(cwd);
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    }

    targetFiles = targetFiles.filter((f) => existsSync(f));

    const rules = createAllRules().filter((r) => r.name.includes("header"));
    const processor = new DocumentProcessor(rules, { repoRoot: cwd, config: {} });
    const result = processor.processFiles(targetFiles);

    spinner.stop();

    if (result.totalErrors === 0 && result.totalWarnings === 0) {
      output.success("All headers are valid");
      return;
    }

    output.heading("Header Validation Issues");
    console.log();

    for (const fileResult of result.results) {
      const issues = fileResult.issues.filter(
        (i) => i.rule.includes("header") || i.rule.includes("toc")
      );
      if (issues.length === 0 && !options.showValid) continue;

      const relativePath = fileResult.filePath.replace(cwd + "/", "");
      console.log(chalk.bold(relativePath));

      for (const issue of issues) {
        const icon =
          issue.severity === "error"
            ? icons.cross
            : issue.severity === "warning"
              ? icons.warning
              : icons.check;
        console.log(`  ${icon} ${issue.message}`);
      }
      console.log();
    }
  });

headersCommand
  .command("list-typed")
  .description("List all typed (standard) headers")
  .action(() => {
    output.heading("Typed Headers");
    console.log();

    // Standard H2 headers from the typed header system
    const typedHeaders = [
      { emoji: "🔭", name: "Overview" },
      { emoji: "⚠️", name: "Requirements" },
      { emoji: "📦", name: "Installation" },
      { emoji: "🔧", name: "Configuration" },
      { emoji: "📖", name: "Usage" },
      { emoji: "🌍", name: "Examples" },
      { emoji: "📚", name: "References" },
      { emoji: "📝", name: "Changelog" },
      { emoji: "📄", name: "License" },
      { emoji: "🗺️", name: "Guides" },
      { emoji: "🛠️", name: "Tools" },
      { emoji: "🧪", name: "Testing" },
    ];

    for (const h of typedHeaders) {
      console.log(`  ${h.emoji} ${h.name}`);
    }
  });

docsCommand.addCommand(headersCommand);

/**
 * docs templates - Template operations subgroup
 */
const templatesCommand = new Command("templates").description(
  "Template-based documentation operations"
);

templatesCommand
  .command("format")
  .description("Format documentation according to template standards")
  .argument("[files...]", "Files to format")
  .option("--dry-run", "Show what would be formatted")
  .action(async (files: string[], options: { dryRun?: boolean }) => {
    const cwd = process.cwd();
    const spinner = ora("Formatting documentation...").start();
    const ignore = await getIgnorePatterns(cwd);

    let targetFiles = files;
    if (targetFiles.length === 0) {
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    } else {
      targetFiles = targetFiles.map((f) => resolve(cwd, f));
    }

    spinner.stop();

    if (options.dryRun) {
      output.heading("Files to format (dry-run)");
      output.list(targetFiles.map((f) => f.replace(cwd + "/", "")));
    } else {
      output.info(`Would format ${targetFiles.length} files`);
      output.warning("Template formatting not yet implemented");
    }
  });

templatesCommand
  .command("preview")
  .description("Preview how a file would look after template application")
  .argument("<file>", "File to preview")
  .action(async (file: string) => {
    const cwd = process.cwd();
    const filePath = resolve(cwd, file);

    if (!existsSync(filePath)) {
      output.error(`File not found: ${file}`);
      process.exit(1);
    }

    const content = readFileSync(filePath, "utf-8");
    output.heading(`Preview: ${file}`);
    console.log();
    console.log(chalk.dim("(Template preview not yet implemented)"));
    console.log();
    console.log(content.substring(0, 500) + "...");
  });

templatesCommand
  .command("validate")
  .description("Validate files against template requirements")
  .argument("[files...]", "Files to validate")
  .action(async (files: string[]) => {
    const cwd = process.cwd();
    const spinner = ora("Validating against template...").start();
    const ignore = await getIgnorePatterns(cwd);

    let targetFiles = files;
    if (targetFiles.length === 0) {
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    } else {
      targetFiles = targetFiles.map((f) => resolve(cwd, f));
    }

    spinner.stop();
    output.info(`Checked ${targetFiles.length} files against template`);
    output.warning("Template validation not yet fully implemented");
  });

templatesCommand
  .command("apply-rules")
  .description("Apply template rules to documentation")
  .option("--dry-run", "Show what would be changed")
  .action(async (options: { dryRun?: boolean }) => {
    output.heading("Apply Template Rules");
    if (options.dryRun) {
      output.info("Dry-run mode: no changes will be made");
    }
    output.warning("Template rule application not yet implemented");
  });

docsCommand.addCommand(templatesCommand);

/**
 * docs directives - Template directives subgroup
 */
const directivesCommand = new Command("directives").description(
  "View and manage template directives (fragments, LLM tags, ignores)"
);

directivesCommand
  .command("list")
  .description("List all directives in a file or directory")
  .argument("[path]", "File or directory to scan", ".")
  .option("-t, --type <type>", "Filter by directive type (fragment, llm, ignore)")
  .option("--json", "Output as JSON")
  .action(async (pathArg: string, options: { type?: string; json?: boolean }) => {
    const cwd = process.cwd();
    const targetPath = resolve(cwd, pathArg);

    let targetFiles: string[];
    const stat = await import("node:fs").then((fs) => fs.statSync(targetPath));

    if (stat.isDirectory()) {
      const ignore = await getIgnorePatterns(cwd);
      targetFiles = globSync("**/*.md", { cwd: targetPath, ignore, absolute: true });
    } else {
      targetFiles = [targetPath];
    }

    interface DirectiveInfo {
      file: string;
      type: string;
      line: number;
      details: string;
    }

    const allDirectives: DirectiveInfo[] = [];

    for (const file of targetFiles) {
      if (!existsSync(file)) continue;
      const content = readFileSync(file, "utf-8");
      const directives = extractDirectives(content);

      for (const directive of directives) {
        // Filter by type if specified
        if (options.type && directive.type !== options.type) continue;

        const relativePath = file.replace(cwd + "/", "");
        let details = "";

        if (directive.type === "fragment") {
          const f = directive as FragmentDirective;
          details = f.provider === "github"
            ? `github@${f.owner}/${f.repo}/${f.path}${f.anchor ? "#" + f.anchor : ""}`
            : `local@${f.path}${f.anchor ? "#" + f.anchor : ""}`;
        } else if (directive.type === "llm") {
          const l = directive as LlmDirective;
          details = l.prompt.length > 50 ? l.prompt.substring(0, 50) + "..." : l.prompt;
        } else if (directive.type === "ignore") {
          const i = directive as IgnoreDirective;
          details = i.rules.length > 0 ? i.rules.join(", ") : "(all rules)";
        }

        allDirectives.push({
          file: relativePath,
          type: directive.type,
          line: directive.line,
          details,
        });
      }
    }

    if (options.json) {
      console.log(JSON.stringify(allDirectives, null, 2));
      return;
    }

    if (allDirectives.length === 0) {
      output.info("No directives found");
      return;
    }

    output.heading(`Directives (${allDirectives.length})`);
    console.log();

    const headers = ["File", "Type", "Line", "Details"];
    const rows = allDirectives.map((d) => [d.file, d.type, String(d.line), d.details]);

    printTable(headers, rows, [40, 10, 6, 50]);
  });

directivesCommand
  .command("fragments")
  .description("List all fragment includes in documentation")
  .argument("[path]", "File or directory to scan", ".")
  .option("--resolve", "Attempt to resolve fragment URLs")
  .action(async (pathArg: string, options: { resolve?: boolean }) => {
    const cwd = process.cwd();
    const targetPath = resolve(cwd, pathArg);

    let targetFiles: string[];
    const stat = await import("node:fs").then((fs) => fs.statSync(targetPath));

    if (stat.isDirectory()) {
      const ignore = await getIgnorePatterns(cwd);
      targetFiles = globSync("**/*.md", { cwd: targetPath, ignore, absolute: true });
    } else {
      targetFiles = [targetPath];
    }

    const fragments: Array<{ file: string; fragment: FragmentDirective; url: string | null }> = [];

    for (const file of targetFiles) {
      if (!existsSync(file)) continue;
      const content = readFileSync(file, "utf-8");
      const directives = extractDirectives(content);

      for (const directive of directives) {
        if (directive.type !== "fragment") continue;
        const fragment = directive as FragmentDirective;
        const url = getFragmentUrl(fragment);
        const relativePath = file.replace(cwd + "/", "");
        fragments.push({ file: relativePath, fragment, url });
      }
    }

    if (fragments.length === 0) {
      output.info("No fragments found");
      return;
    }

    output.heading(`Fragments (${fragments.length})`);
    console.log();

    for (const { file, fragment, url } of fragments) {
      console.log(`${chalk.bold(file)}:${fragment.line}`);
      if (fragment.provider === "github") {
        console.log(`  ${icons.bullet} ${chalk.cyan(`github@${fragment.owner}/${fragment.repo}`)}`);
        console.log(`  ${icons.bullet} Path: ${fragment.path}`);
        if (fragment.anchor) {
          console.log(`  ${icons.bullet} Anchor: #${fragment.anchor}`);
        }
        if (options.resolve && url) {
          console.log(`  ${icons.arrow} ${chalk.dim(url)}`);
        }
      } else {
        console.log(`  ${icons.bullet} Local: ${fragment.path}`);
        if (fragment.anchor) {
          console.log(`  ${icons.bullet} Anchor: #${fragment.anchor}`);
        }
      }
      console.log();
    }
  });

directivesCommand
  .command("llm")
  .description("List all LLM/AI placeholders in documentation")
  .argument("[path]", "File or directory to scan", ".")
  .action(async (pathArg: string) => {
    const cwd = process.cwd();
    const targetPath = resolve(cwd, pathArg);

    let targetFiles: string[];
    const stat = await import("node:fs").then((fs) => fs.statSync(targetPath));

    if (stat.isDirectory()) {
      const ignore = await getIgnorePatterns(cwd);
      targetFiles = globSync("**/*.md", { cwd: targetPath, ignore, absolute: true });
    } else {
      targetFiles = [targetPath];
    }

    const llmDirs: Array<{ file: string; directive: LlmDirective }> = [];

    for (const file of targetFiles) {
      if (!existsSync(file)) continue;
      const content = readFileSync(file, "utf-8");
      const directives = extractDirectives(content);

      for (const directive of directives) {
        if (directive.type !== "llm") continue;
        const relativePath = file.replace(cwd + "/", "");
        llmDirs.push({ file: relativePath, directive: directive as LlmDirective });
      }
    }

    if (llmDirs.length === 0) {
      output.info("No LLM directives found");
      return;
    }

    output.heading(`LLM Placeholders (${llmDirs.length})`);
    console.log();

    for (const { file, directive } of llmDirs) {
      console.log(`${chalk.bold(file)}:${directive.line}`);
      console.log(`  ${icons.bullet} Prompt: ${directive.prompt}`);
      if (directive.contextRefs.length > 0) {
        console.log(`  ${icons.bullet} Context: ${directive.contextRefs.map((r) => "#" + r).join(", ")}`);
      }
      console.log();
    }
  });

docsCommand.addCommand(directivesCommand);
