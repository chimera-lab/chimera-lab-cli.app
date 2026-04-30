/**
 * Docs command group
 *
 * Commands: list, check, render, fix, headers, templates, i18n, llm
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
  findCmrDirectives,
  isVarDirectiveInUrl,
  replaceDirectiveContent,
  normalizeToShortcodes,
  renderEmojiText,
  parseAllDirectives,
  parseCodeDirectives,
  varsToRecord,
} from "@chimera-lab/core";
import type {
  VarDirective,
  I18nDirective,
  FragmentDirective,
  CmrDirective,
  TocDirective,
  BadgesDirective,
  VarNode,
  I18nNode,
  FragmentNode,
  FlatCmrNode,
  TocNode,
  BadgesNode,
} from "@chimera-lab/core";
import {
  I18nResolver,
  FragmentResolver,
  CmrDirectiveResolver,
  TocDirectiveResolver,
  LayoutDirectiveResolver,
  ContextBuilder,
  getConfigResolver,
  GitClient,
  SettingsService,
  getPathResolver,
  getLLMBackend,
  getLLMBackendStatus,
  killAllActiveProcesses,
  BadgesResolver,
  resolveCodeDirectives,
} from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";
import { getIgnorePatterns, getSubmodulePaths } from "../utils/submodules.js";
import { renderMarkdownToTerminal } from "../utils/markdown-renderer.js";
import { warnMissingMetadata } from "../utils/metadata-prompt.js";
import { maybeWarnMissingSetting } from "../utils/settings-prompt.js";

export const docsCommand = new Command("docs").description(
  "Documentation validation and management"
).enablePositionalOptions();

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

/**
 * Parse a GitHub remote URL (SSH or HTTPS) into its owner/repo parts.
 * Strips the trailing `.git` suffix and ignores any trailing slash.
 * Returns `null` when the URL is not a recognisable GitHub remote.
 */
export function parseGitHubRemote(url: string): { owner: string; repo: string } | null {
  const match = url.match(
    /^(?:git@github\.com:|https?:\/\/github\.com\/)([^/]+)\/(.+?)(?:\.git)?\/?$/i
  );
  if (!match) return null;
  return { owner: match[1]!, repo: match[2]! };
}

export async function resolveRenderVariables(repoRoot: string): Promise<Record<string, string>> {
  const vars: Record<string, string> = {};

  try {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();
    const repoPath = (await resolver.getRepoPath()) ?? repoRoot;

    vars["org.name"] = orgPath ? basename(orgPath) : basename(repoRoot);
    vars["repo.name"] = basename(repoPath);

    const settingsService = new SettingsService(repoPath);
    const metadata = settingsService.loadMetadata();

    // org.year: prefer founding year from createdAt, fall back to current year
    const metaAny = metadata as Record<string, unknown> | null;
    const createdAt = metaAny?.["createdAt"];
    const foundedYear =
      typeof createdAt === "string" && createdAt.length > 0
        ? new Date(createdAt).getFullYear()
        : NaN;
    vars["org.year"] = String(Number.isFinite(foundedYear) ? foundedYear : new Date().getFullYear());

    if (metadata?.repo?.name) {
      vars["repo.name"] = metadata.repo.name;
    }
    if (metadata?.repo?.type) {
      vars["repo.type"] = metadata.repo.type;
    }
    if (typeof metadata?.description === "string") {
      const description = metadata.description.trim();
      if (description.length > 0) {
        vars["repo.description"] = description;
      } else {
        warnMissingMetadata("description", { source: "rendering" });
      }
    } else {
      warnMissingMetadata("description", { source: "rendering" });
    }
    if (Array.isArray(metadata?.tags) && metadata.tags.length > 0) {
      const tagline = metadata.tags.slice(0, 3).join(" · ");
      if (tagline.length > 0) {
        vars["repo.tagline"] = tagline;
      }
    } else {
      warnMissingMetadata("tags", { source: "rendering" });
    }
    // org.name may live in the passthrough org field of meta.json
    const metaRaw = metadata as Record<string, unknown>;
    const orgMeta = metaRaw?.["org"] as Record<string, unknown> | undefined;
    if (typeof orgMeta?.["name"] === "string") {
      vars["org.name"] = orgMeta["name"];
    }

    // If still using the raw basename, try reading org-level meta.json for org.name
    if (orgPath && vars["org.name"] === basename(orgPath)) {
      try {
        const orgMeta = new SettingsService(orgPath).loadMetadata() as Record<string, unknown> | null;
        const orgNameFromMeta = (orgMeta?.["org"] as Record<string, unknown> | undefined)?.["name"];
        if (typeof orgNameFromMeta === "string") {
          vars["org.name"] = orgNameFromMeta;
        }
      } catch { /* ignore */ }
    }

    // org.name and org.slogan from config.json (org level, then repo override)
    // Priority: repo config > org config > meta.json > basename
    if (orgPath) {
      try {
        const orgSettings = new SettingsService(orgPath).loadSettings();
        if (typeof orgSettings?.org?.name === "string") vars["org.name"] = orgSettings.org.name;
        if (typeof orgSettings?.org?.slogan === "string") vars["org.slogan"] = orgSettings.org.slogan;
      } catch { /* ignore */ }
    }
    // Repo-level config can override org identity fields
    const repoSettings = settingsService.loadSettings();
    if (typeof repoSettings?.org?.name === "string") vars["org.name"] = repoSettings.org.name;
    if (typeof repoSettings?.org?.slogan === "string") vars["org.slogan"] = repoSettings.org.slogan;

    // Resolve git remote URL for var<repo.remote>
    try {
      const git = new GitClient(repoPath);
      const remoteUrl = await git.getRemoteUrl();
      if (remoteUrl) {
        vars["repo.remote"] = remoteUrl;
        const parsed = parseGitHubRemote(remoteUrl);
        if (parsed) {
          vars["repo.owner"] = parsed.owner;
          vars["repo.url"] = `https://github.com/${parsed.owner}/${parsed.repo}`;
        }
      }
    } catch { /* no remote — leave unresolved */ }

    // Custom variables from settings.json → vars section
    // These map as var.<key> AND as dotted paths for org.contacts.* etc.
    const settings = settingsService.loadSettings();
    if (settings?.vars && settings.vars.length > 0) {
      const settingsVars = varsToRecord(settings.vars);
      for (const [key, value] of Object.entries(settingsVars)) {
        if (value !== null && value !== undefined) {
          vars[`var.${key}`] = String(value);
        }
      }
    }

    // Allow flat vars keys to satisfy dotted var directives like
    // <!-- var<org.contacts.email.security> --> via settings.vars["org.contacts.email.security"]
    // (already covered above as var.org.contacts.email.security — also expose direct key)
    if (settings?.vars && settings.vars.length > 0) {
      const settingsVars = varsToRecord(settings.vars);
      for (const [key, value] of Object.entries(settingsVars)) {
        if (value !== null && value !== undefined && key.includes(".")) {
          vars[key] = String(value);
        }
      }
    }

  } catch {
    // Keep render resilient: unresolved directives stay pending.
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
  onStart?: (prompt: string) => void;
  onComplete?: (prompt: string) => void;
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
  const { findLLMDirectives } = await import("@chimera-lab/core");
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

    // Build a tight single-instruction prompt so the model outputs raw content
    // without agent commentary, tool-call logs, or multiple draft iterations.
    options.onStart?.(directive.prompt);

    const generationPrompt = [
      `Write the markdown body for the "${effectivePrompt}" section of this software repository documentation.`,
      `Output ONLY the raw markdown text. No section heading. No preamble. No explanation. No tool calls. No meta-commentary.`,
      `Start immediately with the content. Be concise, accurate, and professional.`,
    ].join("\n");

    const result = await backend.complete({
      prompt: generationPrompt,
      context: context.combinedContext || undefined,
    });

    if (result.success && result.content) {
      content = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, {
        markApplied: true,
      });
      options.onComplete?.(directive.prompt);
      continue;
    }

    hasUnresolved = true;
    options.onUnresolved?.(
      `Unresolved LLM directive: ${directive.rawOpen.slice(0, 60)}`,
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
  .option("--strict", "Exit 1 on warnings in addition to errors")
  .option("--tags", "Check tag generation directives across submodules")
  .action(
    async (
      files: string[],
      options: {
        rule?: string[];
        exclude?: string[];
        json?: boolean;
        verbose?: boolean;
        strict?: boolean;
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

        const { findCmrDirectives, isTagDirective } = await import("@chimera-lab/core");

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
          const tagDirectives = findCmrDirectives(content).filter(isTagDirective);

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

      // Exit 1 on errors always; exit 1 on warnings only when --strict
      if (result.totalErrors > 0 || (options.strict && result.totalWarnings > 0)) {
        process.exit(1);
      }
    }
  );

/**
 * docs render - Resolve template variables and directives in-place
 */
const renderCommand = docsCommand
  .command("render")
  .description("Resolve template variables and directives in markdown files")
  .enablePositionalOptions()
  .argument("[files...]", "Files to render (default: all .md files)")
  .option("--apply", "Write rendered output to files (default: dry-run only)")
  .option("--overwrite", "Re-render already-applied directives (llm, cmr, toc)").option("--concurrency <n>", "Number of files to process in parallel", "4")
  .option("--skip <types...>", "Skip directive types: badges, vars, i18n, fragment, cmr, llm, toc, layout")
  .option("--force", "Allow rendering inside a template repository")
  .option("--output", "Print rendered content to stdout instead of writing to files")
  .action(
    async (
      files: string[],
      options: {
        apply?: boolean;
        overwrite?: boolean;
        concurrency?: string;
        skip?: string[];
        force?: boolean;
        output?: boolean;
      }
    ) => {
      const cwd = process.cwd();

      if (options.output && options.apply) {
        output.error("--output and --apply are mutually exclusive");
        process.exit(1);
      }

      // Skip execution inside a template repository unless --force
      try {
        const settingsService = new SettingsService(cwd);
        const metaResult = settingsService.loadMetadataWithValidation();
        const raw = metaResult.raw as Record<string, unknown> | undefined;
        if (raw?.["is_template"] === true && !options.force) {
          output.warning("Template repository — skipping render. Use '--force' to render anyway.");
          return;
        }
      } catch { /* ignore — non-fatal */ }

      const skip = new Set(options.skip ?? []);
      const concurrency = Math.max(1, parseInt(options.concurrency ?? "4", 10));
      const ignore = await getIgnorePatterns(cwd);

      // Find files
      let targetFiles = files;
      if (targetFiles.length === 0) {
        targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
      } else {
        targetFiles = targetFiles.map((f) => resolve(cwd, f));
      }
      targetFiles = targetFiles.filter((f) => existsSync(f));

      if (targetFiles.length === 0) {
        output.warning("No markdown files found");
        return;
      }

      // Resolve shared resources once (reused across all parallel workers)
      const vars = skip.has("vars") ? {} : await resolveRenderVariables(cwd);
      const i18nResolver = skip.has("i18n") ? null : new I18nResolver(cwd);
      const fragmentResolver = skip.has("fragment") ? null : new FragmentResolver(cwd);
      const cmrResolver = skip.has("cmr") ? null : new CmrDirectiveResolver();
      const tocResolver = skip.has("toc") ? null : new TocDirectiveResolver();
      const layoutResolver = skip.has("layout") ? null : new LayoutDirectiveResolver();

      const total = targetFiles.length;
      let done = 0;
      let inFlight = 0;
      let renderedCount = 0;
      let unresolvedCount = 0;
      let aborted = false;

      const useSpinner = !options.output;
      const spinner = useSpinner
        ? ora(chalk.dim(`[0/${total}]`) + " Rendering…").start()
        : { start: () => { }, stop: () => { }, text: "" } as unknown as ReturnType<typeof ora>;

      const refreshSpinner = () => {
        spinner.text = chalk.dim(`[${done}/${total}]`) + " Rendering…" +
          (inFlight > 0 ? chalk.dim(` · ${inFlight} in flight`) : "");
      };

      // Print a completed-file block without corrupting the spinner line
      const printBlock = (lines: string[]) => {
        spinner.stop();
        console.log(lines.join("\n"));
        spinner.start();
        refreshSpinner();
      };

      // Worker pool queue
      const queue = targetFiles.map((file, i) => ({ file, i }));

      // Graceful abort: kill all subprocesses and exit cleanly
      const cleanup = (): void => {
        aborted = true;
        queue.length = 0;
        killAllActiveProcesses();
        spinner.stop();
        process.stdout.write(chalk.yellow("\nInterrupted.\n"));
        process.exit(130);
      };
      process.once("SIGINT", cleanup);
      process.once("SIGTERM", cleanup);

      async function processFile(file: string): Promise<void> {
        const relativePath = file.replace(cwd + "/", "");
        const logs: string[] = [];
        const fileLog = (line: string) => logs.push(line);

        const original = readFileSync(file, "utf-8");
        let content = original;

        // Parse the document once to build the full directive AST.
        // All phases below iterate the cached nodes instead of re-scanning.
        const nodes = parseAllDirectives(content);

        // 0. Layout directives: <!-- <list ...> --> / <!-- <table ...> -->
        if (layoutResolver) {
          const layoutNodes = nodes.filter(
            (n) => (n.type === "list" || n.type === "table") && (options.overwrite || !n.applied)
          );
          if (layoutNodes.length > 0) {
            const layoutResult = await layoutResolver.resolve(content, {
              cwd,
              overwrite: options.overwrite,
            });
            if (layoutResult.rendered > 0) {
              content = layoutResult.content;
              fileLog(`  ${icons.check} ${chalk.dim("layout")} ${chalk.dim(`(${layoutResult.rendered})`)}`);
            }
          }
        }

        // 0b. Badges directives: <!-- <badges> -->
        if (!skip.has("badges")) {
          const badgesResolver = new BadgesResolver(cwd);
          const badgesDirectives = nodes
            .filter((n): n is BadgesNode => n.type === "badges" && (options.overwrite || !n.applied));
          let resolved = 0;
          for (const node of badgesDirectives) {
            const directive: BadgesDirective = {
              type: "badges",
              provider: node.provider,
              name: node.name,
              layout: node.layout,
              overrides: node.overrides,
              applied: node.applied,
              line: 0,
              rawOpen: node.rawOpen,
              rawClose: node.rawClose,
              innerContent: node.innerContent,
            };
            const result = await badgesResolver.resolve(directive, vars);
            if (result !== null) {
              content = replaceDirectiveContent(content, directive, `\n\n${result.markdown}\n\n`, { markApplied: true });
              resolved++;
              if (result.missing.length > 0) {
                fileLog(`  ${icons.warning} ${chalk.dim("badges")} ${chalk.yellow(`missing: ${result.missing.join(", ")}`)}`);
              }
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("badges")} ${chalk.dim(`(${resolved})`)}`);
        }

        // 1. Var directives: <!-- <var key="x"> --> / <!-- <var key="x" applied> -->
        if (!skip.has("vars")) {
          let resolved = 0;
          const varDirectives = nodes
            .filter((n): n is VarNode => n.type === "var" && (options.overwrite || !n.applied))
            .map((n) => n as unknown as VarDirective);
          for (const directive of varDirectives) {
            const value = vars[directive.key];
            if (value !== undefined) {
              const inUrl = isVarDirectiveInUrl(content, directive);
              content = replaceDirectiveContent(content, directive, value, {
                markApplied: !inUrl,
                stripWrapper: inUrl,
              });
              resolved++;
            } else {
              // Nudge user once per missing important settings key.
              maybeWarnMissingSetting(directive.key, { source: "rendering" });
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("var")} ${chalk.dim(`(${resolved})`)}`);
        }

        // 1.5. <code> directive resolution
        if (!skip.has("code")) {
          const codeNodes = parseCodeDirectives(content);
          if (codeNodes.length > 0) {
            content = resolveCodeDirectives(codeNodes, vars, content);
            fileLog(`  ${icons.check} ${chalk.dim("code")} ${chalk.dim(`(${codeNodes.length})`)}`);
          }
        }

        // 2. i18n directives
        if (i18nResolver) {
          let resolved = 0;
          const i18nDirectives = nodes
            .filter((n): n is I18nNode => n.type === "i18n")
            .map((n) => n as unknown as I18nDirective);
          for (const directive of i18nDirectives) {
            const result = i18nResolver.resolve(directive);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, result.content, { markApplied: true });
              resolved++;
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("i18n")} ${chalk.dim(`(${resolved})`)}`);
        }

        // 3. Fragment directives
        if (fragmentResolver) {
          let resolved = 0;
          const fragmentDirectives = nodes
            .filter((n): n is FragmentNode => n.type === "fragment")
            .map((n) => n as unknown as FragmentDirective);
          for (const directive of fragmentDirectives) {
            const result = await fragmentResolver.resolve(directive);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, { markApplied: true });
              resolved++;
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("fragment")} ${chalk.dim(`(${resolved})`)}`);
        }

        // 4. CMR directives
        if (cmrResolver) {
          let resolved = 0;
          // Layout nodes own inner <cmr> children — skip flat-cmr nodes whose
          // source range falls inside a layout (table/list) node so they are
          // not double-rendered by both the layout pass and this flat pass.
          const layoutRanges = nodes
            .filter((n) => n.type === "list" || n.type === "table")
            .map((n) => n.range);
          const isInsideLayout = (n: FlatCmrNode) =>
            layoutRanges.some((r) => n.range.start >= r.start && n.range.end <= r.end);

          const cmrDirectives = nodes
            .filter((n): n is FlatCmrNode =>
              n.type === "flat-cmr" && (options.overwrite || !n.applied) && !isInsideLayout(n)
            )
            .map((n) => n as unknown as CmrDirective);
          for (const directive of cmrDirectives) {
            const result = await cmrResolver.resolve(directive);
            if (result.success && result.content !== undefined) {
              // When a handler returns omit:true, render an empty body (no
              // placeholder) and leave the surrounding H3 heading in place.
              const body = result.omit ? "" : `\n\n${result.content}\n\n`;
              content = replaceDirectiveContent(content, directive, body, { markApplied: true });
              resolved++;
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("cmr")} ${chalk.dim(`(${resolved})`)}`);
        }

        // 5. LLM directives
        if (!skip.has("llm")) {
          const llmResult = await renderLLMDirectives(content, cwd, {
            overwriteApplied: options.overwrite,
            onStart: (prompt) => {
              spinner.text = chalk.dim(`[${done}/${total}]`) + ` ${chalk.bold(relativePath)}` +
                chalk.dim(` · llm<${prompt}>…`);
            },
            onComplete: (prompt) => {
              fileLog(`  ${icons.check} ${chalk.dim(`llm<${prompt}>`)}`);
              refreshSpinner();
            },
            onUnresolved: (msg) => {
              fileLog(`  ${icons.cross} ${chalk.dim("llm")} ${chalk.red(msg)}`);
              refreshSpinner();
            },
          });
          content = llmResult.content;
          if (llmResult.hasUnresolved) unresolvedCount++;
        }

        // 6. TOC directives
        if (tocResolver) {
          let resolved = 0;
          const tocDirectives = nodes
            .filter((n): n is TocNode => n.type === "toc" && (options.overwrite || !n.applied))
            .map((n) => n as unknown as TocDirective);
          for (const directive of tocDirectives) {
            const result = tocResolver.resolve(directive, content);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, { markApplied: true });
              resolved++;
            }
          }
          if (resolved > 0) fileLog(`  ${icons.check} ${chalk.dim("toc")} ${chalk.dim(`(${resolved})`)}`);
        }

        if (!aborted && content !== original) {
          if (options.output) {
            if (renderedCount > 0) process.stdout.write("\n");
            process.stdout.write(`--- ${relativePath} ---\n`);
            process.stdout.write(content);
          } else if (options.apply) {
            const { writeFileSync } = await import("node:fs");
            writeFileSync(file, content);
            printBlock([`${icons.check} ${chalk.bold(relativePath)}`, ...logs, ""]);
          } else {
            printBlock([`${chalk.dim("dry-run")} ${icons.check} ${chalk.bold(relativePath)}`, ...logs, ""]);
          }
          renderedCount++;
        }
      }

      async function worker(): Promise<void> {
        while (!aborted && queue.length > 0) {
          const task = queue.shift()!;
          inFlight++;
          refreshSpinner();
          await processFile(task.file);
          inFlight--;
          done++;
          refreshSpinner();
        }
      }

      await Promise.all(
        Array.from({ length: Math.min(concurrency, total) }, worker)
      );

      process.off("SIGINT", cleanup);
      process.off("SIGTERM", cleanup);
      spinner.stop();

      if (!options.output) {
        if (renderedCount === 0) {
          output.success("No pending directives found");
        } else if (options.apply) {
          output.success(`Rendered ${renderedCount} file(s)`);
        } else {
          output.info(`Would render ${renderedCount} file(s) (use --apply to write)`);
        }
      }

      if (unresolvedCount > 0) {
        output.error(`${unresolvedCount} unresolved LLM directive(s)`);
        process.exit(1);
      }
    }
  );

/**
 * docs render clear - Clear generated content from applied directives
 */
renderCommand
  .command("clear")
  .description("Clear generated content from applied directives, restoring them to pending state with a placeholder")
  .argument("[files...]", "Files to clear (default: all .md files)")
  .option("--apply", "Write cleared output to files (default: dry-run only)")
  .option("--output", "Print cleared content to stdout instead of writing to files")
  .option("--concurrency <n>", "Number of files to process in parallel", "4")
  .option("--types <types...>", "Directive types to clear: badges, llm, flat-cmr, fragment, toc (default: all)")
  .action(
    async (
      files: string[],
      options: {
        apply?: boolean;
        output?: boolean;
        concurrency?: string;
        types?: string[];
      }
    ) => {
      const cwd = process.cwd();

      if (options.output && options.apply) {
        output.error("--output and --apply are mutually exclusive");
        process.exit(1);
      }

      const clearTypes = new Set(options.types ?? ["badges", "llm", "flat-cmr", "fragment", "toc"]);
      const concurrency = Math.max(1, parseInt(options.concurrency ?? "4", 10));
      const ignore = await getIgnorePatterns(cwd);

      let targetFiles = files;
      if (targetFiles.length === 0) {
        targetFiles = globSync("**/*.md", { cwd, ignore, absolute: true });
      } else {
        targetFiles = targetFiles.map((f) => resolve(cwd, f));
      }
      targetFiles = targetFiles.filter((f) => existsSync(f));

      if (targetFiles.length === 0) {
        output.warning("No markdown files found");
        return;
      }

      const total = targetFiles.length;
      let done = 0;
      let inFlight = 0;
      let clearedCount = 0;

      const useSpinner = !options.output;
      const spinner = useSpinner
        ? ora(chalk.dim(`[0/${total}]`) + " Clearing…").start()
        : { start: () => { }, stop: () => { }, text: "" } as unknown as ReturnType<typeof ora>;

      const refreshSpinner = () => {
        if (!useSpinner) return;
        spinner.text =
          chalk.dim(`[${done}/${total}]`) +
          " Clearing…" +
          (inFlight > 0 ? chalk.dim(` · ${inFlight} in flight`) : "");
      };

      const printBlock = (lines: string[]) => {
        if (useSpinner) spinner.stop();
        console.log(lines.join("\n"));
        if (useSpinner) { spinner.start(); refreshSpinner(); }
      };

      /** Strip `applied` from a raw open tag and return the cleaned tag. */
      function removeApplied(rawOpen: string): string {
        return rawOpen.replace(/\s+applied\b/, "");
      }

      /** Extract the inner tag text (between `<!-- ` and ` -->`) without `applied`. */
      function innerTag(rawOpen: string): string {
        return removeApplied(rawOpen)
          .replace(/^<!--\s*/, "")
          .replace(/\s*-->\s*$/, "")
          .trim();
      }

      /**
       * Replace an applied directive's body with an inline-code placeholder
       * and remove the `applied` attribute from the opening tag.
       */
      function clearDirective(
        content: string,
        directive: { rawOpen: string; rawClose: string }
      ): string {
        const { rawOpen, rawClose } = directive;
        const openIdx = content.indexOf(rawOpen);
        if (openIdx < 0) return content;
        const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
        if (closeIdx < 0) return content;

        const newOpen = removeApplied(rawOpen);
        const tag = innerTag(rawOpen);
        const placeholder = `\n\n\`directive: ${tag}\`\n\n`;

        return (
          content.slice(0, openIdx) +
          newOpen +
          placeholder +
          rawClose +
          content.slice(closeIdx + rawClose.length)
        );
      }

      const queue = targetFiles.map((file, i) => ({ file, i }));

      async function processFile(file: string): Promise<void> {
        const relativePath = file.replace(cwd + "/", "");
        const logs: string[] = [];

        const original = readFileSync(file, "utf-8");
        let content = original;

        const nodes = parseAllDirectives(content);
        let cleared = 0;

        for (const node of nodes) {
          if (!clearTypes.has(node.type)) continue;
          if (!node.applied && node.innerContent.trim().length > 0 && !/^\s*`directive:\s/.test(node.innerContent)) continue;
          if (/^\s*`directive:\s/.test(node.innerContent)) continue;

          const before = content;
          content = clearDirective(content, { rawOpen: node.rawOpen, rawClose: node.rawClose });
          if (content !== before) {
            const tag = innerTag(node.rawOpen);
            logs.push(`  ${icons.check} ${chalk.dim("clear")} ${chalk.dim(tag)}`);
            cleared++;
          }
        }

        if (content !== original) {
          if (options.output) {
            if (clearedCount > 0) process.stdout.write("\n");
            process.stdout.write(`--- ${relativePath} ---\n`);
            process.stdout.write(content);
          } else if (options.apply) {
            const { writeFileSync } = await import("node:fs");
            writeFileSync(file, content);
            printBlock([`${icons.check} ${chalk.bold(relativePath)} ${chalk.dim(`(${cleared})`)}`, ...logs, ""]);
          } else {
            printBlock([`${chalk.dim("dry-run")} ${icons.check} ${chalk.bold(relativePath)} ${chalk.dim(`(${cleared})`)}`, ...logs, ""]);
          }
          clearedCount++;
        }
      }

      async function worker(): Promise<void> {
        while (queue.length > 0) {
          const task = queue.shift()!;
          inFlight++;
          refreshSpinner();
          await processFile(task.file);
          inFlight--;
          done++;
          refreshSpinner();
        }
      }

      await Promise.all(
        Array.from({ length: Math.min(concurrency, total) }, worker)
      );

      spinner.stop();

      if (clearedCount === 0) {
        output.success("No directives found to clear");
      } else if (!options.output) {
        if (options.apply) {
          output.success(`Cleared ${clearedCount} file(s)`);
        } else {
          output.info(`Would clear ${clearedCount} file(s) (use --apply to write)`);
        }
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
          findCmrDirectives,
          isTagDirective,
          buildAppliedCmrBlock,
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
          const tagDirectives = findCmrDirectives(content).filter(isTagDirective);
          const relReadme = join(subPath, "README.md");

          const allApplied =
            tagDirectives.length > 0 && tagDirectives.every((d) => d.applied);

          if (allApplied && !options.overwrite) {
            skippedCount++;
            continue;
          }

          // Generate fresh tag content for this submodule
          const tagResult = generator.generate(subPath, name);
          const newBlock = buildAppliedCmrBlock(`repo.tags[name=${name}]`, tagResult.content);

          if (allApplied && options.overwrite) {
            // Replace the existing applied directive block with fresh content
            const applied = tagDirectives.find((d) => d.applied)!;
            content = replaceDirectiveContent(content, applied, `\n\n${tagResult.content}\n\n`, { markApplied: true });
          } else if (tagDirectives.length > 0) {
            // Pending directive: mark as applied and insert content after it
            const pending = tagDirectives.find((d) => !d.applied)!;
            content = replaceDirectiveContent(content, pending, `\n\n${tagResult.content}\n\n`, { markApplied: true });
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
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const typedHeaders = Object.values(ALL_TYPED_HEADERS).sort((a, b) =>
      a.name.localeCompare(b.name)
    );

    if (options.json) {
      const items = typedHeaders.map((h) => ({
        name: h.name,
        emoji: h.emoji,
        category: h.category ?? "",
        description: h.description ?? "",
        examples: h.examples ?? [],
        variable: !!h.variable,
      }));
      console.log(JSON.stringify({ items }, null, 2));
      return;
    }

    output.heading("Typed Headers");
    console.log();

    for (const header of typedHeaders) {
      const emoji = renderEmojiText(header.emoji, "emoji");
      const variableSuffix = header.variable ? chalk.dim(" (variable)") : "";
      const category = header.category
        ? chalk.cyan(`[${header.category}]`)
        : "";
      console.log(
        `  ${emoji} ${chalk.bold(header.name)}${variableSuffix} ${category}`
      );
      if (header.description) {
        console.log(`      ${chalk.dim(header.description)}`);
      }
      if (header.examples && header.examples.length > 0) {
        console.log(
          `      ${chalk.dim("e.g.")} ${chalk.dim(header.examples.join(", "))}`
        );
      }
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

        // Keep directive marked as applied, add result after it
        const newContent = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, { markApplied: true });
        writeFileSync(filePath, newContent);
        output.success(`Applied result to ${file}`);
      }
    }
  );

docsCommand.addCommand(llmCommand);

