/**
 * Docs command group
 *
 * Commands: list, check, fix, headers, templates, i18n, llm
 */

import { Command } from "commander";
import { readFileSync, existsSync, readdirSync } from "node:fs";
import { resolve, join, basename } from "node:path";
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
  ALL_TYPED_HEADERS,
  findI18nDirectives,
  normalizeToShortcodes,
  renderEmojiText,
} from "@chimera-lab/core";
import {
  I18nResolver,
  ContextBuilder,
  getConfigResolver,
  GitClient,
  SettingsService,
  getPathResolver,
  getLLMBackend,
  getLLMBackendStatus,
} from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";
import { getIgnorePatterns, getSubmodulePaths } from "../utils/submodules.js";
import { renderMarkdownToTerminal } from "../utils/markdown-renderer.js";

export const docsCommand = new Command("docs").description(
  "Documentation validation and management"
);

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function interpolateTemplateVariables(
  content: string,
  variables: Record<string, string>
): string {
  return content.replace(/\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}/g, (full, key) => {
    const value = variables[key];
    return value !== undefined ? value : full;
  });
}

async function resolveRenderVariables(repoRoot: string): Promise<Record<string, string>> {
  const vars: Record<string, string> = {};

  try {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();
    const repoPath = (await resolver.getRepoPath()) ?? repoRoot;

    vars["org.name"] = orgPath ? basename(orgPath) : basename(repoRoot);
    vars["repo.name"] = basename(repoPath);

    const settingsService = new SettingsService(repoPath);
    const metadata = settingsService.loadMetadata();
    if (metadata?.repo?.name) {
      vars["repo.name"] = metadata.repo.name;
    }
    if (metadata?.repo?.type) {
      vars["repo.type"] = metadata.repo.type;
    }

    // Custom variables from settings.json → metadata section
    const settings = settingsService.loadSettings();
    if (settings?.metadata) {
      for (const [key, value] of Object.entries(settings.metadata)) {
        if (value !== null && value !== undefined) {
          vars[`var.${key}`] = String(value);
        }
      }
    }

  } catch {
    // Keep render resilient: unresolved vars stay as {{var}}
  }

  return vars;
}

async function resolveDocsValidationConfig(): Promise<{
  processorConfig: Record<string, unknown>;
  disabledRules: Set<string>;
}> {
  try {
    const resolvedConfig = await getConfigResolver().resolve();
    const validation = resolvedConfig.effective.validation;
    const ruleConfig = asRecord(validation?.ruleConfig);
    const disabledRules = new Set(validation?.disabledRules ?? []);

    return {
      // Keep rule settings available in both top-level and validation namespace
      // so rule processors can read either shape consistently.
      processorConfig: {
        ...ruleConfig,
        validation: ruleConfig,
      },
      disabledRules,
    };
  } catch {
    return {
      processorConfig: {},
      disabledRules: new Set<string>(),
    };
  }
}

/**
 * Extract a section from markdown content by header name
 */
function extractSection(content: string, headerName: string): string | null {
  const lines = content.split("\n");
  const normalizedTarget = headerName.toLowerCase().trim();
  let startLine = -1;
  let startLevel = 0;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    const headerMatch = line.match(/^(#{1,6})\s+(.+)$/);
    if (!headerMatch) continue;

    const level = headerMatch[1]!.length;
    const text = headerMatch[2]!.trim();

    // Strip emoji shortcodes for matching
    const cleanText = text.replace(/:[a-z0-9_+-]+:/gi, "").trim().toLowerCase();

    if (startLine === -1) {
      // Looking for start
      if (cleanText === normalizedTarget || cleanText.includes(normalizedTarget)) {
        startLine = i;
        startLevel = level;
      }
    } else {
      // Found start, looking for end (same or higher level header)
      if (level <= startLevel) {
        return lines.slice(startLine, i).join("\n");
      }
    }
  }

  if (startLine !== -1) {
    return lines.slice(startLine).join("\n");
  }

  return null;
}

export interface RenderLLMOptions {
  overwriteApplied?: boolean;
  headerPrompts?: Record<string, string>;
  onUnresolved?: (message: string, error?: string) => void;
}

export interface RenderLLMResult {
  content: string;
  hasUnresolved: boolean;
}

export async function renderLLMDirectives(
  input: string,
  cwd: string,
  options: RenderLLMOptions = {}
): Promise<RenderLLMResult> {
  const { findLLMDirectives, buildAppliedLLMDirective } = await import("@chimera-lab/core");
  const directives = findLLMDirectives(input);

  if (directives.length === 0) {
    return { content: input, hasUnresolved: false };
  }

  let backend;
  try {
    backend = await getLLMBackend();
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : String(error);
    options.onUnresolved?.("LLM backend unavailable", errorMessage);
    return {
      content: input,
      hasUnresolved: true,
    };
  }

  const builder = new ContextBuilder(cwd);
  let content = input;
  let hasUnresolved = false;

  for (const directive of directives) {
    if (directive.applied && !options.overwriteApplied) {
      continue;
    }

    // Resolve header prompt from settings if the prompt matches a typed header name
    let effectivePrompt = directive.prompt;
    if (options.headerPrompts) {
      const headerPrompt = options.headerPrompts[directive.prompt];
      if (headerPrompt) {
        effectivePrompt = headerPrompt;
      }
    }

    const context = builder.buildContext({ ...directive, prompt: effectivePrompt });
    const result = await backend.complete({
      prompt: effectivePrompt,
      context: context.combinedContext,
    });

    if (result.success && result.content) {
      const appliedDirective = buildAppliedLLMDirective(directive.prompt);
      const replacement = `${appliedDirective}\n\n${result.content}`;
      content = content.replace(directive.raw, replacement);
      continue;
    }

    hasUnresolved = true;
    options.onUnresolved?.(
      `Unresolved LLM directive: ${directive.raw.slice(0, 60)}`,
      result.error
    );
  }

  return { content, hasUnresolved };
}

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
 * docs show - Render markdown file with styled terminal output
 */
docsCommand
  .command("show")
  .description("Render a markdown file with styled terminal output")
  .argument("<file>", "Markdown file to display")
  .option("--raw", "Output plain markdown (no ANSI, pipeable)")
  .option("--section <header>", "Show specific section only")
  .option("--no-directives", "Hide directive highlights")
  .action(
    async (
      file: string,
      options: {
        raw?: boolean;
        section?: string;
        directives?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const filePath = resolve(cwd, file);

      if (!existsSync(filePath)) {
        output.error(`File not found: ${file}`);
        process.exit(1);
      }

      let content = readFileSync(filePath, "utf-8");

      // Extract section if requested
      if (options.section) {
        const section = extractSection(content, options.section);
        if (!section) {
          output.error(`Section not found: ${options.section}`);
          process.exit(1);
        }
        content = section;
      }

      if (options.raw) {
        console.log(content);
        return;
      }

      const settingsService = new SettingsService(process.cwd());
      const displayColors = settingsService.getDisplayColors();

      const rendered = renderMarkdownToTerminal(content, {
        showDirectives: options.directives !== false,
        colors: displayColors,
      });
      console.log(rendered);
    }
  );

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
  .option("--tags", "Check tag generation directives across submodules")
  .action(
    async (
      files: string[],
      options: {
        rule?: string[];
        exclude?: string[];
        json?: boolean;
        verbose?: boolean;
        tags?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Validating documentation...").start();

      // --- tags mode: report tag directive status per submodule ---
      if (options.tags) {
        spinner.text = "Reading submodules...";
        const submodulePaths = await getSubmodulePaths(cwd);

        if (submodulePaths.length === 0) {
          spinner.warn("No submodules found");
          return;
        }

        const { findLLMDirectives, isTagDirective } = await import("@chimera-lab/core");

        const rows: string[][] = [];
        let missingCount = 0;
        let pendingCount = 0;

        for (const subPath of submodulePaths) {
          const name = subPath.split("/").pop() ?? subPath;
          const readmePath = join(cwd, subPath, "README.md");
          const relReadme = join(subPath, "README.md");

          if (!existsSync(readmePath)) {
            rows.push([name, relReadme, chalk.dim("no readme")]);
            continue;
          }

          const content = readFileSync(readmePath, "utf-8");
          const tagDirectives = findLLMDirectives(content).filter(isTagDirective);

          if (tagDirectives.length === 0) {
            rows.push([name, relReadme, chalk.yellow("missing")]);
            missingCount++;
          } else if (tagDirectives.every((d) => d.applied)) {
            rows.push([name, relReadme, chalk.green("applied")]);
          } else {
            rows.push([name, relReadme, chalk.yellow("pending")]);
            pendingCount++;
          }
        }

        spinner.stop();
        console.log();
        output.heading("Tag Directive Status");
        console.log();
        printTable(["submodule", "file", "status"], rows);
        console.log();

        if (missingCount > 0 || pendingCount > 0) {
          output.info("Run 'cmr docs fix --tags' to generate missing/pending tags");
          if (missingCount > 0) process.exit(1);
        } else {
          output.success("All submodules have applied tag directives");
        }
        return;
      }
      // --- end tags mode ---

      const ignore = await getIgnorePatterns(cwd);
      const { processorConfig, disabledRules } = await resolveDocsValidationConfig();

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
        rules = createRulesExcept([
          ...options.exclude,
          ...Array.from(disabledRules),
        ]);
      } else {
        rules = createAllRules().filter((rule) => !disabledRules.has(rule.name));
      }

      // Process files
      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: processorConfig,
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
          console.log(
            `  ${icon} ${chalk.dim(`[${issue.rule}]`)}${line} ${renderEmojiText(issue.message)}`
          );
        }
        console.log();
      }

      // Check for pending tag directives (<!-- tag<...> -->)
      const { findPendingTocDirectives } = await import("@chimera-lab/core");
      let pendingTagCount = 0;

      for (const filePath of targetFiles) {
        const fileContent = readFileSync(filePath, "utf-8");
        const pendingTocs = findPendingTocDirectives(fileContent);
        if (pendingTocs.length > 0) {
          const relativePath = filePath.replace(cwd + "/", "");
          console.log(chalk.bold(relativePath));
          for (const toc of pendingTocs) {
            console.log(
              `  ${icons.warning} ${chalk.dim("[toc]")}${chalk.dim(`:${toc.line}`)} Pending toc directive: <!-- toc -->`
            );
          }
          console.log();
          pendingTagCount += pendingTocs.length;
        }
      }

      if (pendingTagCount > 0) {
        output.info(
          `${pendingTagCount} pending toc directive(s). Run 'cmr docs render <file>' to resolve.`
        );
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
  .option("--emoji", "Write markdown with rendered emoji")
  .option("--emoji-shortcode", "Write markdown with shortcode emoji")
  .option("--tags", "Generate tag directives for submodules")
  .option("--overwrite", "Overwrite already-applied tag directives (use with --tags)")
  .action(
    async (
      files: string[],
      options: {
        dryRun?: boolean;
        rule?: string[];
        emoji?: boolean;
        emojiShortcode?: boolean;
        tags?: boolean;
        overwrite?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Finding fixable issues...").start();

      // --- tags mode: generate and apply tag directives per submodule ---
      if (options.tags) {
        spinner.text = "Reading submodules...";
        const submodulePaths = await getSubmodulePaths(cwd);

        if (submodulePaths.length === 0) {
          spinner.warn("No submodules found");
          return;
        }

        const {
          findLLMDirectives,
          isTagDirective,
          buildAppliedLLMDirective,
        } = await import("@chimera-lab/core");
        const { SubmoduleTagGenerator } = await import("@chimera-lab/services");
        const { writeFileSync } = await import("node:fs");

        const generator = new SubmoduleTagGenerator(cwd);
        let appliedCount = 0;
        let skippedCount = 0;

        for (const subPath of submodulePaths) {
          const name = subPath.split("/").pop() ?? subPath;
          const readmePath = join(cwd, subPath, "README.md");

          if (!existsSync(readmePath)) {
            output.warning(`No README.md in submodule: ${name}`);
            continue;
          }

          let content = readFileSync(readmePath, "utf-8");
          const tagDirectives = findLLMDirectives(content).filter(isTagDirective);
          const relReadme = join(subPath, "README.md");

          const allApplied =
            tagDirectives.length > 0 && tagDirectives.every((d) => d.applied);

          if (allApplied && !options.overwrite) {
            skippedCount++;
            continue;
          }

          // Generate fresh tag content for this submodule
          const tagResult = generator.generate(subPath, name);
          const appliedDirective = buildAppliedLLMDirective(`tags:${name}`);
          const newBlock = `${appliedDirective}\n\n${tagResult.content}`;

          if (allApplied && options.overwrite) {
            // Replace the existing applied directive + tag list with fresh content
            const applied = tagDirectives.find((d) => d.applied)!;
            const escapedRaw = applied.raw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
            const blockPattern = new RegExp(
              `${escapedRaw}(?:\\n+(?:- [^\\n]*\\n?)*)?`
            );
            content = content.replace(blockPattern, newBlock);
          } else if (tagDirectives.length > 0) {
            // Pending directive: mark as applied and insert content after it
            const pending = tagDirectives.find((d) => !d.applied)!;
            content = content.replace(pending.raw, newBlock);
          } else {
            // Missing: append directive block to end of file
            content = content.trimEnd() + `\n\n${newBlock}\n`;
          }

          if (options.dryRun) {
            console.log(renderEmojiText(`Would apply tags: ${relReadme}`));
          } else {
            writeFileSync(readmePath, content);
            console.log(renderEmojiText(`Applied tags: ${relReadme}`));
          }
          appliedCount++;
        }

        spinner.stop();
        console.log();

        if (appliedCount === 0 && skippedCount > 0) {
          output.success(
            `All submodule tags already applied (${skippedCount} skipped)`
          );
          output.info("Use --overwrite to regenerate existing tags");
        } else if (options.dryRun) {
          output.info(`Would apply tags to ${appliedCount} submodule(s)`);
        } else {
          output.success(`Applied tags to ${appliedCount} submodule(s)`);
          if (skippedCount > 0) {
            output.info(
              `${skippedCount} already applied (use --overwrite to regenerate)`
            );
          }
        }
        return;
      }
      // --- end tags mode ---

      const ignore = await getIgnorePatterns(cwd);
      const { processorConfig, disabledRules } = await resolveDocsValidationConfig();

      if (options.emoji && options.emojiShortcode) {
        spinner.fail("Choose only one format option: --emoji or --emoji-shortcode");
        process.exit(1);
      }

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
      } else {
        rules = rules.filter((rule) => !disabledRules.has(rule.name));
      }

      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: processorConfig,
        fix: true,
      });

      let fixedCount = 0;

      for (const file of targetFiles) {
        const original = readFileSync(file, "utf-8");
        const fixed = processor.fixFile(file);
        let outputContent = fixed ?? original;

        if (options.emojiShortcode) {
          outputContent = normalizeToShortcodes(outputContent);
        } else if (options.emoji) {
          outputContent = renderEmojiText(outputContent, "emoji");
        }

        if (outputContent !== original) {
          const relativePath = file.replace(cwd + "/", "");
          if (options.dryRun) {
            console.log(renderEmojiText(`Would fix: ${relativePath}`));
          } else {
            const { writeFileSync } = await import("node:fs");
            writeFileSync(file, outputContent);
            console.log(renderEmojiText(`Fixed: ${relativePath}`));
          }
          fixedCount += 1;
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

    const { processorConfig, disabledRules } = await resolveDocsValidationConfig();

    const rules = createAllRules().filter(
      (r) => r.name.includes("header") && !disabledRules.has(r.name)
    );
    const processor = new DocumentProcessor(rules, {
      repoRoot: cwd,
      config: processorConfig,
    });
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
        console.log(`  ${icon} ${renderEmojiText(issue.message)}`);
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

    const typedHeaders = Object.values(ALL_TYPED_HEADERS).sort((a, b) =>
      a.name.localeCompare(b.name)
    );

    for (const header of typedHeaders) {
      const emoji = renderEmojiText(header.emoji, "emoji");
      const variableSuffix = header.variable ? " (variable)" : "";
      console.log(`  ${emoji} ${header.name}${variableSuffix}`);
    }
  });

docsCommand.addCommand(headersCommand);

/**
 * docs i18n - Internationalization commands
 */
const i18nCommand = new Command("i18n").description(
  "Internationalization (i18n) operations"
);

i18nCommand
  .command("list")
  .description("List i18n directives in markdown files")
  .argument("[files...]", "Files to check (default: all .md files)")
  .option("--json", "Output as JSON")
  .action(async (files: string[], options: { json?: boolean }) => {
    const cwd = process.cwd();
    const spinner = ora("Finding i18n directives...").start();
    const ignore = await getIgnorePatterns(cwd);

    let targetFiles = files;
    if (targetFiles.length === 0) {
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    } else {
      targetFiles = targetFiles.map((f) => resolve(cwd, f));
    }

    targetFiles = targetFiles.filter((f) => existsSync(f));

    const results: Array<{
      file: string;
      directives: Array<{ locale: string; file: string; key: string; line: number }>;
    }> = [];

    for (const file of targetFiles) {
      const content = readFileSync(file, "utf-8");
      const directives = findI18nDirectives(content);

      if (directives.length > 0) {
        results.push({
          file: file.replace(cwd + "/", ""),
          directives: directives.map((d) => ({
            locale: d.parsed!.locale,
            file: d.parsed!.file,
            key: d.parsed!.key,
            line: d.line,
          })),
        });
      }
    }

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify(results, null, 2));
      return;
    }

    if (results.length === 0) {
      output.info("No i18n directives found");
      return;
    }

    output.heading(`I18n Directives (${results.reduce((acc, r) => acc + r.directives.length, 0)} total)`);
    console.log();

    for (const result of results) {
      console.log(chalk.bold(result.file));
      for (const d of result.directives) {
        console.log(`  ${icons.bullet} ${chalk.cyan(`${d.locale}.${d.file}.${d.key}`)} ${chalk.dim(`:${d.line}`)}`);
      }
      console.log();
    }
  });

i18nCommand
  .command("check")
  .description("Check if all i18n references are resolved")
  .argument("[files...]", "Files to check")
  .option("--json", "Output as JSON")
  .action(async (files: string[], options: { json?: boolean }) => {
    const cwd = process.cwd();
    const spinner = ora("Checking i18n references...").start();
    const ignore = await getIgnorePatterns(cwd);

    let targetFiles = files;
    if (targetFiles.length === 0) {
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    } else {
      targetFiles = targetFiles.map((f) => resolve(cwd, f));
    }

    targetFiles = targetFiles.filter((f) => existsSync(f));

    const resolver = new I18nResolver(cwd);
    const errors: Array<{ file: string; directive: string; line: number; error: string }> = [];
    let totalDirectives = 0;

    for (const file of targetFiles) {
      const content = readFileSync(file, "utf-8");
      const directives = findI18nDirectives(content);
      totalDirectives += directives.length;

      for (const directive of directives) {
        const result = resolver.resolve(directive);
        if (!result.success) {
          errors.push({
            file: file.replace(cwd + "/", ""),
            directive: `${directive.parsed!.locale}.${directive.parsed!.file}.${directive.parsed!.key}`,
            line: directive.line,
            error: result.error!,
          });
        }
      }
    }

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify({ totalDirectives, errors }, null, 2));
      return;
    }

    if (errors.length === 0) {
      output.success(`All ${totalDirectives} i18n references resolved successfully`);
      return;
    }

    output.heading(`I18n Check Results`);
    console.log();
    console.log(`  ${icons.bullet} Total directives: ${chalk.bold(totalDirectives)}`);
    console.log(`  ${icons.cross} Unresolved: ${chalk.bold.red(errors.length)}`);
    console.log();

    for (const err of errors) {
      console.log(`${chalk.bold(err.file)}${chalk.dim(`:${err.line}`)}`);
      console.log(`  ${icons.cross} ${chalk.cyan(err.directive)}: ${err.error}`);
    }

    process.exit(1);
  });

i18nCommand
  .command("locales")
  .description("List available locales")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const cwd = process.cwd();
    const resolver = new I18nResolver(cwd);
    const locales = resolver.getLocales();

    if (options.json) {
      console.log(JSON.stringify(locales, null, 2));
      return;
    }

    if (locales.length === 0) {
      output.info("No locales found in docs/lang/");
      return;
    }

    output.heading("Available Locales");
    for (const locale of locales) {
      console.log(`  ${icons.bullet} ${chalk.bold(locale.code)} (${locale.files.length} files)`);
      for (const file of locale.files) {
        console.log(`      ${chalk.dim(file)}`);
      }
    }
  });

docsCommand.addCommand(i18nCommand);

/**
 * docs llm - LLM context commands
 */
const llmCommand = new Command("llm").description(
  "LLM context building operations"
);

llmCommand
  .command("list")
  .description("List LLM directives in markdown files")
  .argument("[files...]", "Files to check")
  .option("--json", "Output as JSON")
  .action(async (files: string[], options: { json?: boolean }) => {
    const cwd = process.cwd();
    const spinner = ora("Finding LLM directives...").start();
    const ignore = await getIgnorePatterns(cwd);
    const { findLLMDirectives } = await import("@chimera-lab/core");

    let targetFiles = files;
    if (targetFiles.length === 0) {
      targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
    } else {
      targetFiles = targetFiles.map((f) => resolve(cwd, f));
    }

    targetFiles = targetFiles.filter((f) => existsSync(f));

    const results: Array<{
      file: string;
      directives: Array<{ prompt: string; line: number }>;
    }> = [];

    for (const file of targetFiles) {
      const content = readFileSync(file, "utf-8");
      const directives = findLLMDirectives(content);

      if (directives.length > 0) {
        results.push({
          file: file.replace(cwd + "/", ""),
          directives: directives.map((d) => ({
            prompt: d.prompt.substring(0, 50) + (d.prompt.length > 50 ? "..." : ""),
            line: d.line,
          })),
        });
      }
    }

    spinner.stop();

    if (options.json) {
      console.log(JSON.stringify(results, null, 2));
      return;
    }

    if (results.length === 0) {
      output.info("No LLM directives found");
      return;
    }

    output.heading(`LLM Directives (${results.reduce((acc, r) => acc + r.directives.length, 0)} total)`);
    console.log();

    for (const result of results) {
      console.log(chalk.bold(result.file));
      for (const d of result.directives) {
        console.log(`  ${icons.bullet} ${chalk.dim(`:${d.line}`)} ${chalk.cyan(d.prompt)}`);
      }
      console.log();
    }
  });

llmCommand
  .command("context")
  .description("Build context for an LLM directive")
  .argument("<file>", "File containing the directive")
  .option("-l, --line <line>", "Line number of directive", parseInt)
  .option("--json", "Output as JSON")
  .action(async (file: string, options: { line?: number; json?: boolean }) => {
    const cwd = process.cwd();
    const filePath = resolve(cwd, file);
    const { findLLMDirectives } = await import("@chimera-lab/core");

    if (!existsSync(filePath)) {
      output.error(`File not found: ${file}`);
      process.exit(1);
    }

    const content = readFileSync(filePath, "utf-8");
    const directives = findLLMDirectives(content);

    if (directives.length === 0) {
      output.info("No LLM directives found in file");
      return;
    }

    // Select directive
    let directive = directives[0]!;
    if (options.line) {
      const found = directives.find((d) => d.line === options.line);
      if (!found) {
        output.error(`No LLM directive found at line ${options.line}`);
        process.exit(1);
      }
      directive = found;
    }

    // Build context
    const builder = new ContextBuilder(cwd);
    const context = builder.buildContext(directive);

    if (options.json) {
      console.log(JSON.stringify(context, null, 2));
      return;
    }

    output.heading("LLM Context");
    console.log();
    console.log(chalk.bold("Prompt:"));
    console.log(chalk.dim(directive.prompt));
    console.log();
    console.log(chalk.bold("References:"));
    for (const ref of context.references) {
      const item = context.context.find((c) => c.reference.raw === ref.raw);
      const icon = item?.success ? icons.check : icons.cross;
      console.log(`  ${icon} ${chalk.cyan(ref.raw)} (${ref.type})`);
    }
    console.log();

    if (context.combinedContext) {
      console.log(chalk.bold("Combined Context:"));
      console.log(chalk.dim("---"));
      console.log(context.combinedContext.substring(0, 1000) + (context.combinedContext.length > 1000 ? "..." : ""));
    }
  });

llmCommand
  .command("export")
  .description("Export LLM context to file")
  .argument("<file>", "File containing the directive")
  .option("-o, --output <file>", "Output file", "context.md")
  .option("-l, --line <line>", "Line number of directive", parseInt)
  .action(async (file: string, options: { output: string; line?: number }) => {
    const cwd = process.cwd();
    const filePath = resolve(cwd, file);
    const { findLLMDirectives } = await import("@chimera-lab/core");
    const { writeFileSync } = await import("node:fs");

    if (!existsSync(filePath)) {
      output.error(`File not found: ${file}`);
      process.exit(1);
    }

    const content = readFileSync(filePath, "utf-8");
    const directives = findLLMDirectives(content);

    if (directives.length === 0) {
      output.info("No LLM directives found in file");
      return;
    }

    let directive = directives[0]!;
    if (options.line) {
      const found = directives.find((d) => d.line === options.line);
      if (!found) {
        output.error(`No LLM directive found at line ${options.line}`);
        process.exit(1);
      }
      directive = found;
    }

    const builder = new ContextBuilder(cwd);
    const context = builder.buildContext(directive);

    const outputContent = [
      `# LLM Context`,
      "",
      `## Prompt`,
      "",
      directive.prompt,
      "",
      `## Context`,
      "",
      context.combinedContext,
    ].join("\n");

    writeFileSync(resolve(cwd, options.output), outputContent);
    output.success(`Context exported to ${options.output}`);
  });

llmCommand
  .command("status")
  .description("Check LLM backend availability")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const status = await getLLMBackendStatus();

    if (options.json) {
      console.log(JSON.stringify(status, null, 2));
      return;
    }

    output.heading("LLM Backend Status");
    console.log();

    if (status.available) {
      console.log(`  ${icons.check} Provider: ${chalk.green(status.provider)}`);
    } else {
      console.log(`  ${icons.cross} Not available`);
      console.log(`  ${icons.bullet} ${chalk.dim(status.error)}`);
    }
  });

llmCommand
  .command("run")
  .description("Run LLM on a directive and show result")
  .argument("<file>", "File containing the directive")
  .option("-l, --line <line>", "Line number of directive", parseInt)
  .option("--apply", "Apply result back to file (replace directive)")
  .option("--json", "Output as JSON")
  .action(
    async (
      file: string,
      options: { line?: number; apply?: boolean; json?: boolean }
    ) => {
      const cwd = process.cwd();
      const filePath = resolve(cwd, file);
      const { findLLMDirectives, findPendingLLMDirectives } = await import("@chimera-lab/core");

      if (!existsSync(filePath)) {
        output.error(`File not found: ${file}`);
        process.exit(1);
      }

      // Check LLM backend
      const spinner = ora("Checking LLM backend...").start();
      let backend;
      try {
        backend = await getLLMBackend();
      } catch (error) {
        spinner.fail("LLM backend not available");
        output.error(error instanceof Error ? error.message : String(error));
        process.exit(1);
      }
      spinner.text = `Using ${backend.name}`;

      // Find directive
      const content = readFileSync(filePath, "utf-8");

      let directive;
      if (options.line) {
        // If line specified, allow any directive (including already applied)
        const directives = findLLMDirectives(content);
        directive = directives.find((d) => d.line === options.line);
        if (!directive) {
          spinner.fail(`No LLM directive found at line ${options.line}`);
          process.exit(1);
        }
      } else {
        // Otherwise, only find pending (not yet applied) directives
        const pendingDirectives = findPendingLLMDirectives(content);
        if (pendingDirectives.length === 0) {
          spinner.info("No pending LLM directives found (all applied)");
          return;
        }
        directive = pendingDirectives[0]!;
      }

      // Build context
      spinner.text = "Building context...";
      const builder = new ContextBuilder(cwd);
      const context = builder.buildContext(directive);

      // Run LLM
      spinner.text = "Calling LLM...";
      const result = await backend.complete({
        prompt: directive.prompt,
        context: context.combinedContext,
      });

      spinner.stop();

      if (!result.success) {
        output.error(`LLM error: ${result.error}`);
        process.exit(1);
      }

      if (options.json) {
        console.log(
          JSON.stringify(
            {
              prompt: directive.prompt,
              references: context.references,
              result: result.content,
            },
            null,
            2
          )
        );
        return;
      }

      // Show result
      output.heading("LLM Result");
      console.log();
      console.log(chalk.bold("Prompt:"));
      console.log(chalk.dim(directive.prompt));
      console.log();
      console.log(chalk.bold("Response:"));
      console.log(result.content);
      console.log();

      // Apply if requested
      if (options.apply && result.content) {
        const { writeFileSync } = await import("node:fs");
        const { buildAppliedLLMDirective } = await import("@chimera-lab/core");

        // Keep directive marked as applied, add result after it
        const appliedDirective = buildAppliedLLMDirective(directive.prompt);
        const replacement = `${appliedDirective}\n\n${result.content}`;
        const newContent = content.replace(directive.raw, replacement);
        writeFileSync(filePath, newContent);
        output.success(`Applied result to ${file}`);
      }
    }
  );

docsCommand.addCommand(llmCommand);

/**
 * docs render - Render markdown with resolved directives
 */
docsCommand
  .command("render")
  .description("Render markdown with resolved directives (i18n, fragments, llm)")
  .argument("<file>", "Markdown file to render")
  .option("-o, --output <file>", "Output file (defaults to stdout)")
  .option("--fragments", "Resolve fragment directives", true)
  .option("--i18n", "Resolve i18n directives", true)
  .option("--llm", "Resolve LLM directives", true)
  .option(
    "--llm-overwrite",
    "Re-run already applied LLM directives and replace generated content"
  )
  .option("--no-cmr", "Skip CMR directive resolution")
  .option(
    "--cmr-overwrite",
    "Re-run already applied CMR directives and replace generated content"
  )
  .option("--no-toc", "Skip TOC directive resolution")
  .option(
    "--toc-overwrite",
    "Re-run already applied TOC directives and replace generated content"
  )
  .option("-l, --locale <locale>", "Default locale for i18n", "en")
  .option("--fail-on-unresolved", "Exit with error if any directive cannot be resolved")
  .action(
    async (
      file: string,
      options: {
        output?: string;
        fragments?: boolean;
        i18n?: boolean;
        llm?: boolean;
        llmOverwrite?: boolean;
        cmr?: boolean;
        cmrOverwrite?: boolean;
        toc?: boolean;
        tocOverwrite?: boolean;
        locale?: string;
        failOnUnresolved?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const settingsService = new SettingsService(cwd);
      const headerPrompts = settingsService.loadSettings()?.llm?.headerPrompts;
      const filePath = resolve(cwd, file);
      const { findFragments } = await import("@chimera-lab/core");
      const { FragmentResolver } = await import("@chimera-lab/services");

      if (!existsSync(filePath)) {
        output.error(`File not found: ${file}`);
        process.exit(1);
      }

      const spinner = ora("Rendering document...").start();
      let content = readFileSync(filePath, "utf-8");
      let hasUnresolved = false;

      // Resolve template variables from current org/repo context
      const renderVariables = await resolveRenderVariables(cwd);
      content = interpolateTemplateVariables(content, renderVariables);

      // Resolve i18n directives
      if (options.i18n !== false) {
        const directives = findI18nDirectives(content);
        if (directives.length > 0) {
          const resolver = new I18nResolver(cwd);

          for (const directive of directives) {
            const result = resolver.resolve(directive);
            if (result.success && result.content) {
              // Replace directive with content
              content = content.replace(directive.raw, result.content);
            } else {
              hasUnresolved = true;
              spinner.stop();
              output.warning(`Unresolved i18n directive: ${directive.raw.slice(0, 60)}`);
              if (result.error) output.warning(`  └─ ${result.error}`);
              spinner.start();
            }
          }
        }
      }

      // Resolve fragment directives
      if (options.fragments !== false) {
        const directives = findFragments(content);
        if (directives.length > 0) {
          const git = new GitClient(cwd);
          const submoduleState = await git.submoduleStatus();
          const previouslyUninitialized = submoduleState
            .filter((submodule) => !submodule.initialized)
            .map((submodule) => submodule.path);
          let attemptedInit = false;

          if (previouslyUninitialized.length > 0) {
            spinner.text = "Initializing submodules for fragment resolution...";
            attemptedInit = true;
            try {
              await git.initSubmodules(previouslyUninitialized, true);
            } catch (error) {
              spinner.stop();
              output.warning("Failed to initialize some submodules for fragment resolution");
              output.warning(
                `  └─ ${error instanceof Error ? error.message : String(error)}`
              );
              output.warning("Continuing render with currently available submodules");
              spinner.start();
            }
          }

          try {
            const resolver = new FragmentResolver(cwd);

            for (const directive of directives) {
              const result = await resolver.resolve(directive);
              if (result.success && result.content) {
                // Replace directive with content
                content = content.replace(directive.raw, result.content);
              } else {
                hasUnresolved = true;
                spinner.stop();
                output.warning(`Unresolved fragment directive: ${directive.raw.slice(0, 60)}`);
                if (result.error) output.warning(`  └─ ${result.error}`);
                spinner.start();
              }
            }
          } finally {
            if (attemptedInit && previouslyUninitialized.length > 0) {
              spinner.text = "Restoring submodule state...";
              try {
                await git.deinitSubmodules(previouslyUninitialized);
              } catch (error) {
                spinner.stop();
                output.warning("Failed to restore some submodules to previous state");
                output.warning(
                  `  └─ ${error instanceof Error ? error.message : String(error)}`
                );
                spinner.start();
              }
            }
          }
        }
      }

      // Resolve LLM directives
      if (options.llm !== false) {
        const llmResult = await renderLLMDirectives(content, cwd, {
          overwriteApplied: options.llmOverwrite,
          headerPrompts,
          onUnresolved: (message, error) => {
            spinner.stop();
            output.warning(message);
            if (error) output.warning(`  └─ ${error}`);
            spinner.start();
          },
        });
        content = llmResult.content;
        hasUnresolved = hasUnresolved || llmResult.hasUnresolved;
      }

      // Resolve CMR directives (5th pass)
      if (options.cmr !== false) {
        const { findCmrDirectives, buildAppliedCmrDirective } = await import("@chimera-lab/core");
        const { CmrDirectiveResolver } = await import("@chimera-lab/services");
        const cmrDirectives = findCmrDirectives(content);

        if (cmrDirectives.length > 0) {
          const cmrResolver = new CmrDirectiveResolver();
          for (const directive of cmrDirectives) {
            if (directive.applied && !options.cmrOverwrite) {
              continue;
            }

            const result = await cmrResolver.resolve(directive);
            if (result.success && result.content) {
              const appliedTag = buildAppliedCmrDirective(directive.command);
              const replacement = `${appliedTag}\n\n${result.content}`;
              content = content.replace(directive.raw, replacement);
            } else {
              hasUnresolved = true;
              spinner.stop();
              output.warning(`Unresolved cmr directive: ${directive.raw.slice(0, 60)}`);
              if (result.error) output.warning(`  └─ ${result.error}`);
              spinner.start();
            }
          }
        }
      }

      // Resolve toc directives (6th pass — last, since TOC needs final headers)
      if (options.toc !== false) {
        const { findTocDirectives, buildAppliedTocDirective, replaceAppliedTocBlock } = await import("@chimera-lab/core");
        const { TocDirectiveResolver } = await import("@chimera-lab/services");
        const tocDirectives = findTocDirectives(content);

        if (tocDirectives.length > 0) {
          const tocResolver = new TocDirectiveResolver();
          for (const directive of tocDirectives) {
            if (directive.applied && !options.tocOverwrite) {
              continue;
            }

            const result = tocResolver.resolve(directive, content);
            if (result.success && result.content) {
              const appliedTag = buildAppliedTocDirective();
              const replacement = `${appliedTag}\n\n${result.content}`;

              if (directive.applied) {
                // Overwrite: replace toc + old content block
                content = replaceAppliedTocBlock(content, directive, replacement);
              } else {
                content = content.replace(directive.raw, replacement);
              }
            } else {
              hasUnresolved = true;
              spinner.stop();
              output.warning(`Unresolved toc directive: ${directive.raw.slice(0, 60)}`);
              if (result.error) output.warning(`  └─ ${result.error}`);
              spinner.start();
            }
          }
        }
      }

      spinner.stop();

      // Output result
      if (options.output) {
        const { writeFileSync } = await import("node:fs");
        writeFileSync(resolve(cwd, options.output), content);
        output.success(`Rendered to ${options.output}`);
      } else {
        console.log(content);
      }

      if (hasUnresolved && options.failOnUnresolved) {
        output.error("Render failed: unresolved directives found");
        process.exit(1);
      }
    }
  );
