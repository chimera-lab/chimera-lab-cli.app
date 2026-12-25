/**
 * Docs command group
 *
 * Commands: list, check, render, fix, headers, templates, i18n, llm
 */

import { Command } from "commander";
import { readFileSync, existsSync } from "node:fs";
import { resolve, basename } from "node:path";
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
  isVarDirectiveInUrl,
  replaceDirectiveContent,
  normalizeToShortcodes,
  renderEmojiText,
  parseAllDirectives,
  parseCodeDirectives,
  parseLinkDirectives,
  asRecord,
  inferRepoType,
  resolveRepoTypePolicy,
  stripGeneratedVarDeclarations,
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
  ConfigService,
  VarResolver,
  getLLMBackend,
  getLLMBackendStatus,
  killAllActiveProcesses,
  BadgesResolver,
  resolveCodeDirectives,
  resolveLinkDirectives,
  defaultRegistry,
  type LLMBackend,
} from "@chimera-lab/services";
import { output, icons } from "../utils/console.js";
import { getIgnorePatterns } from "../utils/submodules.js";
import { renderMarkdownToTerminal } from "../utils/markdown-renderer.js";
import { warnMissingMetadata } from "../utils/metadata-prompt.js";
import { maybeWarnMissingSetting } from "../utils/config-prompt.js";

export const docsCommand = new Command("docs")
  .description("Documentation validation and management")
  .enablePositionalOptions();

export async function resolveRenderVariables(repoRoot: string): Promise<Record<string, string>> {
  let resolvedConfig: Awaited<ReturnType<ReturnType<typeof getConfigResolver>["resolve"]>>;
  try {
    resolvedConfig = await getConfigResolver().resolve();
  } catch {
    return {};
  }

  const repoPath = resolvedConfig.repoPath ?? repoRoot;
  const orgPath = resolvedConfig.orgPath;
  const meta = new ConfigService(repoPath).loadMetadata();

  let orgMeta = null;
  if (orgPath) {
    try {
      orgMeta = new ConfigService(orgPath).loadMetadata();
    } catch {
      /* ignore */
    }
  }

  let remoteUrl: string | null = null;
  try {
    remoteUrl = await new GitClient(repoPath).getRemoteUrl();
  } catch {
    /* no remote — leave unresolved */
  }

  return new VarResolver(
    repoPath,
    resolvedConfig,
    meta,
    orgMeta,
    remoteUrl,
    warnMissingMetadata
  ).resolve();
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
    const cleanText = text
      .replace(/:[a-z0-9_+-]+:/gi, "")
      .trim()
      .toLowerCase();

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
  /**
   * Pre-created backend. Used only in the direct (per-file) call path —
   * the global batch path acquires its own backend instance.
   */
  backend?: LLMBackend;
  /**
   * Pre-computed block results from the global batch call.
   * - `undefined`: use the direct backend call path (testing / programmatic use)
   * - `null`: global batch was attempted but failed → report unresolved, no backend call
   * - `Record`: batch succeeded → use these results directly, skip backend call
   */
  precomputedResults?: Record<string, string> | null;
  overwriteApplied?: boolean;
  headerPrompts?: Record<string, string>;
  onStart?: (prompts: string[]) => void;
  onComplete?: (prompts: string[]) => void;
  onUnresolved?: (message: string, error?: string) => void;
}

export interface RenderLLMResult {
  content: string;
  hasUnresolved: boolean;
}

/**
 * Fix literal CR/LF characters inside JSON string values so the document
 * can be parsed even when the model emits bare newlines within strings.
 */
function normalizeJsonNewlines(raw: string): string {
  let result = "";
  let inString = false;
  let escape = false;
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i]!;
    if (escape) {
      result += ch;
      escape = false;
      continue;
    }
    if (ch === "\\") {
      result += ch;
      if (inString) escape = true;
      continue;
    }
    if (ch === '"') {
      inString = !inString;
      result += ch;
      continue;
    }
    if (inString && ch === "\n") {
      result += "\\n";
      continue;
    }
    if (inString && ch === "\r") {
      result += "\\r";
      continue;
    }
    result += ch;
  }
  return result;
}

/**
 * Extract a JSON object from LLM output that may include prose, code fences, or trailing text.
 * Returns null when no valid JSON object is found.
 */
function extractJsonFromLLMOutput(raw: string): Record<string, string> | null {
  const normalized = normalizeJsonNewlines(raw.trim());

  // Try direct parse first (model output is already clean JSON)
  try {
    const parsed = JSON.parse(normalized) as unknown;
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as Record<string, string>;
    }
  } catch {
    /* fall through */
  }

  // Extract from a fenced code block ```json ... ``` or ``` ... ```
  const fenced = raw.match(/```(?:json)?\s*\n([\s\S]*?)```/);
  if (fenced?.[1]) {
    try {
      const parsed = JSON.parse(normalizeJsonNewlines(fenced[1].trim())) as unknown;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, string>;
      }
    } catch {
      /* fall through */
    }
  }

  // Find the first `{` and matching `}` in the normalized output
  const start = normalized.indexOf("{");
  const end = normalized.lastIndexOf("}");
  if (start !== -1 && end > start) {
    try {
      const parsed = JSON.parse(normalized.slice(start, end + 1)) as unknown;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, string>;
      }
    } catch {
      /* give up */
    }
  }

  return null;
}

/**
 * Build the batch generation prompt following the cmr-docs-render-llm prompt spec.
 *
 * The model receives:
 *  - the full file content (for coherence across sections)
 *  - a JSON map of block-index → section-prompt
 *
 * It must return a JSON map of block-index → generated markdown body.
 */
function buildBatchGenerationPrompt(fileContent: string, blocks: Record<string, string>): string {
  const blocksJson = JSON.stringify(blocks, null, 2);
  return [
    `You are filling documentation sections for a software project repository.`,
    `Use #codebase to inspect the repository structure and key files before writing.`,
    ``,
    `## Full document`,
    ``,
    `The following is the complete document. Blocks marked with <!-- <llm ...> --><!-- </llm> --> are where you must generate content.`,
    ``,
    "```markdown",
    fileContent,
    "```",
    ``,
    `## Blocks to fill`,
    ``,
    `Each key is a block index. Each value is the section prompt:`,
    ``,
    "```json",
    blocksJson,
    "```",
    ``,
    `## Requirements`,
    ``,
    `- Write markdown body content only — no section headings, no preamble, no meta-commentary.`,
    `- Ensure all sections flow naturally when the document is read from start to finish.`,
    `- Match the tone, style, and detail level already present in the document.`,
    `- Be concise, accurate, and professional.`,
    `- Do not repeat information already visible in the surrounding sections.`,
    ``,
    `Respond with ONLY a valid JSON object mapping each block index to its generated markdown body.`,
    `No explanation. No code fences. No other text. No prose before or after the JSON.`,
    `IMPORTANT: Escape all newlines inside JSON string values as \\n — do NOT emit literal newlines inside strings.`,
    ``,
    `Example response format:`,
    `{"0":"First paragraph.\\n\\nSecond paragraph.","1":"content for block 1"}`,
    ``,
    `Your entire response must be a single line starting with { and ending with }.`,
  ].join("\n");
}

/**
 * Describes LLM work for one file within the session-based execution.
 */
interface LLMFileTask {
  filePath: string;
  /** Original file content — used as document context in the prompt. */
  content: string;
  /** blockIndex → effective prompt string */
  blocks: Record<string, string>;
}

/**
 * Build the setup prompt for the first turn of a multi-turn LLM session.
 * Establishes the JSON response format and includes the first file to generate.
 */
function buildSessionSetupPrompt(task: LLMFileTask, cwd: string): string {
  const rel = task.filePath.startsWith(cwd + "/")
    ? task.filePath.slice(cwd.length + 1)
    : task.filePath;
  return [
    "You are filling documentation sections for a software project repository.",
    "Use #codebase to inspect the repository structure and key files before writing.",
    "",
    "For each file I send you, respond with ONLY a JSON object mapping block indices to generated markdown content.",
    "Requirements:",
    "- Write markdown body content only — no section headings, no preamble, no meta-commentary",
    "- Ensure all sections flow naturally when the document is read from start to finish",
    "- Match the tone, style, and detail level already present in each document",
    "- Be concise, accurate, and professional",
    "- Do not repeat information already visible in surrounding sections",
    "- Escape all newlines inside JSON string values as \\n — do NOT emit literal newlines inside strings",
    "- Your entire response must be a single line starting with { and ending with }",
    "- No code fences, no explanation, no other text before or after the JSON",
    "",
    `Example: {"0":"First paragraph.\\n\\nSecond paragraph.","1":"content for block 1"}`,
    "",
    ...buildFileSectionLines(task, rel),
  ].join("\n");
}

/**
 * Build a continuation prompt for subsequent files in the same session.
 * The session already has context and format instructions from the setup turn.
 */
function buildFileResumePrompt(task: LLMFileTask, cwd: string): string {
  const rel = task.filePath.startsWith(cwd + "/")
    ? task.filePath.slice(cwd.length + 1)
    : task.filePath;
  return buildFileSectionLines(task, rel).join("\n");
}

function buildFileSectionLines(task: LLMFileTask, rel: string): string[] {
  return [
    `## File: ${rel}`,
    "",
    "```markdown",
    task.content,
    "```",
    "",
    "## Blocks to fill:",
    "",
    JSON.stringify(task.blocks),
  ];
}

export async function renderLLMDirectives(
  input: string,
  cwd: string,
  options: RenderLLMOptions = {}
): Promise<RenderLLMResult> {
  const { findLLMDirectives } = await import("@chimera-lab/core");
  const allDirectives = findLLMDirectives(input);

  // Filter to pending only (skip applied unless overwrite requested)
  const pending = allDirectives.filter((d) => !d.applied || options.overwriteApplied);

  if (pending.length === 0) {
    return { content: input, hasUnresolved: false };
  }

  // Build blocks map — needed for onStart in both paths
  const blocks: Record<string, string> = {};
  for (let i = 0; i < pending.length; i++) {
    const directive = pending[i]!;
    let effectivePrompt = directive.prompt;
    if (options.headerPrompts?.[directive.prompt]) {
      effectivePrompt = options.headerPrompts[directive.prompt]!;
    }
    blocks[String(i)] = effectivePrompt;
  }

  const promptNames = pending.map((d) => d.prompt);
  options.onStart?.(promptNames);

  let responseBlocks: Record<string, string>;

  if (options.precomputedResults !== undefined) {
    // ── Global batch path ───────────────────────────────────────────────────
    // Results were pre-computed before the file loop by a single LLM call.
    if (options.precomputedResults === null) {
      options.onUnresolved?.("LLM batch generation failed");
      return { content: input, hasUnresolved: true };
    }
    responseBlocks = options.precomputedResults;
  } else {
    // ── Direct backend call path (tests / programmatic use) ─────────────────
    let backend: LLMBackend;
    if (options.backend) {
      backend = options.backend;
    } else {
      try {
        backend = await getLLMBackend();
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : String(error);
        options.onUnresolved?.("LLM backend unavailable", errorMessage);
        return { content: input, hasUnresolved: true };
      }
    }

    const builder = new ContextBuilder(cwd);
    const codebaseContext = builder.buildCodebaseContext();
    const batchPrompt = buildBatchGenerationPrompt(input, blocks);

    const result = await backend.complete({
      prompt: batchPrompt,
      context: codebaseContext || undefined,
    });

    if (!result.success || !result.content) {
      options.onUnresolved?.("LLM batch generation failed", result.error);
      return { content: input, hasUnresolved: true };
    }

    const extracted = extractJsonFromLLMOutput(result.content);
    if (!extracted) {
      options.onUnresolved?.("LLM response is not valid JSON", result.content.slice(0, 200));
      return { content: input, hasUnresolved: true };
    }
    responseBlocks = extracted;
  }

  let content = input;
  let hasUnresolved = false;
  const resolvedPrompts: string[] = [];

  for (let i = 0; i < pending.length; i++) {
    const directive = pending[i]!;
    const blockContent = responseBlocks[String(i)];

    if (typeof blockContent === "string" && blockContent.trim()) {
      content = replaceDirectiveContent(content, directive, `\n\n${blockContent}\n\n`, {
        markApplied: true,
      });
      resolvedPrompts.push(directive.prompt);
    } else {
      hasUnresolved = true;
      options.onUnresolved?.(
        `Unresolved LLM directive: ${directive.rawOpen.slice(0, 60)}`,
        `Block ${i} missing from LLM response`
      );
    }
  }

  if (resolvedPrompts.length > 0) {
    options.onComplete?.(resolvedPrompts);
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
      process.stdout.write(JSON.stringify(files, null, 2) + "\n");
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
        process.stdout.write(content + "\n");
        return;
      }

      const resolvedConfig = await getConfigResolver().resolve();
      const colors = resolvedConfig.effective.display?.colors ?? {};

      const rendered = renderMarkdownToTerminal(content, {
        showDirectives: options.directives !== false,
        colors,
      });
      process.stdout.write(rendered + "\n");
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
  .action(
    async (
      files: string[],
      options: {
        rule?: string[];
        exclude?: string[];
        json?: boolean;
        verbose?: boolean;
        strict?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Validating documentation...").start();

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
        rules = createRulesExcept([...options.exclude, ...Array.from(disabledRules)]);
      } else {
        rules = createAllRules().filter((rule) => !disabledRules.has(rule.name));
      }

      // Process files
      const repoType = inferRepoType(basename(cwd));
      // Merge repo-type policy disabled rules into the set
      const checkPolicy = resolveRepoTypePolicy(repoType ? `.${repoType}` : "");
      for (const r of checkPolicy.disabledRules ?? []) disabledRules.add(r);
      // Re-filter rules now that disabledRules may have grown
      if (!options.rule?.length) {
        rules = rules.filter((rule) => !disabledRules.has(rule.name));
      }
      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: processorConfig,
        repoType: repoType || undefined,
      });

      const result = processor.processFiles(targetFiles);

      spinner.stop();

      // Output results
      if (options.json) {
        process.stdout.write(JSON.stringify(result, null, 2) + "\n");
        return;
      }

      // Summary
      process.stdout.write("\n");
      output.heading("Validation Results");
      process.stdout.write("\n");

      process.stdout.write(
        `  ${icons.bullet} Files checked: ${chalk.bold(result.totalDocuments)}\n`
      );
      process.stdout.write(
        `  ${result.invalidDocuments > 0 ? icons.cross : icons.check} Valid: ${chalk.bold(result.validDocuments)}/${result.totalDocuments}\n`
      );
      process.stdout.write(
        `  ${result.totalErrors > 0 ? icons.cross : icons.check} Errors: ${chalk.bold.red(result.totalErrors)}\n`
      );
      process.stdout.write(
        `  ${result.totalWarnings > 0 ? icons.warning : icons.check} Warnings: ${chalk.bold.yellow(result.totalWarnings)}\n`
      );
      process.stdout.write("\n");

      // Show issues per file
      for (const fileResult of result.results) {
        if (fileResult.issues.length === 0) continue;

        // Filter by severity
        const issues = options.verbose
          ? fileResult.issues
          : fileResult.issues.filter((i) => i.severity !== "info");

        if (issues.length === 0) continue;

        const relativePath = fileResult.filePath.replace(cwd + "/", "");
        process.stdout.write(chalk.bold(relativePath) + "\n");

        for (const issue of issues) {
          const icon =
            issue.severity === "error"
              ? icons.cross
              : issue.severity === "warning"
                ? icons.warning
                : icons.info;
          const line = issue.line ? chalk.dim(`:${issue.line}`) : "";
          process.stdout.write(
            `  ${icon} ${chalk.dim(`[${issue.rule}]`)}${line} ${renderEmojiText(issue.message)}\n`
          );
        }
        process.stdout.write("\n");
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
  .option("--overwrite", "Re-render already-applied directives (llm, cmr, toc)")
  .option("--concurrency <n>", "Number of files to process in parallel", "4")
  .option(
    "--skip <types...>",
    "Skip directive types: badges, vars, i18n, fragment, cmr, llm, toc, layout"
  )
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

      // Resolve policy-based phase skipping (e.g. .template repos skip "llm")
      const repoType = inferRepoType(basename(cwd));
      const repoTypePolicy = resolveRepoTypePolicy(repoType ? `.${repoType}` : "");
      // Merge policy skipRenderPhases into the CLI --skip set.
      // Note: RenderPhase uses "var" but the skip-set convention uses "vars".
      // --force bypasses policy-level phase skips (e.g. to render inside a template repo).
      const skip = new Set(options.skip ?? []);
      if (!options.force) {
        for (const phase of repoTypePolicy.skipRenderPhases ?? []) {
          skip.add(phase === "var" ? "vars" : phase);
        }
      }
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

      // Global LLM results: populated before the worker pool by a single batch call.
      // filePath → blockIndex → content  |  null means batch was attempted but failed.
      const globalLLMResults = new Map<string, Record<string, string> | null>();

      const total = targetFiles.length;
      let done = 0;
      let inFlight = 0;
      let renderedCount = 0;
      let upToDateCount = 0;
      const unresolvedDirectives: Array<{ file: string; prompt: string; error?: string }> = [];
      let aborted = false;

      const useSpinner = !options.output;
      const spinner = useSpinner
        ? ora(chalk.dim(`[0/${total}]`) + " Rendering…").start()
        : ({ start: () => {}, stop: () => {}, text: "" } as unknown as ReturnType<typeof ora>);

      const refreshSpinner = (): void => {
        spinner.text =
          chalk.dim(`[${done}/${total}]`) +
          " Rendering…" +
          (inFlight > 0 ? chalk.dim(` · ${inFlight} in flight`) : "");
      };

      // Print a completed-file block without corrupting the spinner line
      const printBlock = (lines: string[]): void => {
        spinner.stop();
        process.stdout.write(lines.join("\n") + "\n");
        spinner.start();
        refreshSpinner();
      };

      // ── Global LLM pre-computation ─────────────────────────────────────────
      // Scan every target file for pending LLM directives.
      // Open a single named copilot session, send a setup message + one message
      // per file, and collect JSON results. Errors are reported per-file so a
      // single timeout does not kill the entire run.
      if (!skip.has("llm")) {
        const { findLLMDirectives: _scanLLM } = await import("@chimera-lab/core");
        const llmTasks: LLMFileTask[] = [];

        for (const filePath of targetFiles) {
          const fc = readFileSync(filePath, "utf-8");
          const pending = _scanLLM(fc).filter((d) => !d.applied || options.overwrite);
          if (pending.length === 0) continue;
          const blocks: Record<string, string> = {};
          for (let i = 0; i < pending.length; i++) {
            blocks[String(i)] = pending[i]!.prompt;
          }
          llmTasks.push({ filePath, content: fc, blocks });
        }

        if (llmTasks.length > 0) {
          // Initialise every task file as null (pending)
          for (const task of llmTasks) globalLLMResults.set(task.filePath, null);

          // Acquire backend once — errors here prevent all LLM work
          let llmBackend: LLMBackend | undefined;
          try {
            llmBackend = await getLLMBackend();
          } catch (err) {
            const errMsg = err instanceof Error ? err.message : String(err);
            spinner.stop();
            process.stdout.write(
              `${icons.cross} ${chalk.red("LLM backend unavailable:")} ${chalk.dim(errMsg)}\n`
            );
            spinner.start();
          }

          if (llmBackend) {
            // Unique session name for this run — all files share the same session
            const { randomUUID } = await import("node:crypto");
            const sessionName = `cmr-${randomUUID().slice(0, 8)}`;
            spinner.stop();
            process.stdout.write(
              `${icons.info} ${chalk.dim("LLM session")} ${chalk.cyan(sessionName)} · ${llmTasks.length} file(s)\n`
            );
            spinner.start();

            for (let fi = 0; fi < llmTasks.length; fi++) {
              const task = llmTasks[fi]!;
              const rel = task.filePath.startsWith(cwd + "/")
                ? task.filePath.slice(cwd.length + 1)
                : task.filePath;
              const blockCount = Object.keys(task.blocks).length;
              spinner.text =
                chalk.dim(`LLM [${fi + 1}/${llmTasks.length}]`) +
                ` ${chalk.bold(rel)}` +
                chalk.dim(` · ${blockCount} block${blockCount === 1 ? "" : "s"}…`);

              try {
                const result = await llmBackend.complete({
                  prompt:
                    fi === 0
                      ? buildSessionSetupPrompt(task, cwd)
                      : buildFileResumePrompt(task, cwd),
                  session: { name: sessionName, resume: fi > 0 },
                });

                if (result.success && result.content) {
                  const parsed = extractJsonFromLLMOutput(result.content);
                  if (parsed) {
                    globalLLMResults.set(task.filePath, parsed);
                  } else {
                    spinner.stop();
                    process.stdout.write(
                      `${icons.cross} ${chalk.red(`LLM ${rel}:`)} ${chalk.dim("response is not valid JSON")}\n`
                    );
                    spinner.start();
                  }
                } else {
                  const errMsg = result.error ?? "backend returned no content";
                  spinner.stop();
                  process.stdout.write(
                    `${icons.cross} ${chalk.red(`LLM ${rel}:`)} ${chalk.dim(errMsg)}\n`
                  );
                  spinner.start();
                }
              } catch (err) {
                const errMsg = err instanceof Error ? err.message : String(err);
                spinner.stop();
                process.stdout.write(
                  `${icons.cross} ${chalk.red(`LLM ${rel}:`)} ${chalk.dim(errMsg)}\n`
                );
                spinner.start();
              }
            }
          }

          refreshSpinner();
        }
      }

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
        const fileLog = (line: string): number => logs.push(line);

        const original = readFileSync(file, "utf-8");
        let content = original;

        // Parse the document once to build the full directive AST.
        // All phases below iterate the cached nodes instead of re-scanning.
        const nodes = parseAllDirectives(content);

        // 0. Layout directives: <!-- <list ...> --> / <!-- <table ...> -->
        if (layoutResolver) {
          const layoutNodes = nodes.filter(
            (n) =>
              (n.type === "list" || n.type === "table" || n.type === "card") &&
              (options.overwrite || !n.applied)
          );
          if (layoutNodes.length > 0) {
            const layoutResult = await layoutResolver.resolve(content, {
              cwd,
              overwrite: options.overwrite,
            });
            if (layoutResult.rendered > 0) {
              content = layoutResult.content;
              fileLog(
                `  ${icons.check} ${chalk.dim("layout")} ${chalk.dim(`(${layoutResult.rendered})`)}`
              );
            }
          }
        }

        // 0b. Badges directives: <!-- <badges> -->
        if (!skip.has("badges")) {
          const badgesResolver = new BadgesResolver(cwd);
          const badgesDirectives = nodes.filter(
            (n): n is BadgesNode => n.type === "badges" && (options.overwrite || !n.applied)
          );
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
              content = replaceDirectiveContent(content, directive, `\n\n${result.markdown}\n\n`, {
                markApplied: true,
              });
              fileLog(`  ${icons.check} ${chalk.dim("badges")} ${chalk.cyan(directive.name)}`);
              if (result.missing.length > 0) {
                fileLog(
                  `  ${icons.warning} ${chalk.dim("badges")} ${chalk.yellow(`missing: ${result.missing.join(", ")}`)}`
                );
              }
            }
          }
        }

        // 0.9. <link> directives
        if (!skip.has("link")) {
          const linkNodes = parseLinkDirectives(content);
          if (linkNodes.length > 0) {
            content = resolveLinkDirectives(linkNodes, vars, content);
            fileLog(`  ${icons.check} ${chalk.dim("link")} ${chalk.dim(`(${linkNodes.length})`)}`);
          }
        }

        // 1. Var directives: <!-- <var key="x"> --> / <!-- <var key="x" applied> -->
        if (!skip.has("vars")) {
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
              const preview = value.length > 48 ? value.slice(0, 47) + "\u2026" : value;
              fileLog(
                `  ${icons.check} ${chalk.dim("var")} ${chalk.cyan(directive.key)} ${chalk.dim("\u2192")} ${chalk.green(preview)}`
              );
            } else {
              // Nudge user once per missing important settings key.
              maybeWarnMissingSetting(directive.key, { source: "rendering" });
            }
          }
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
          const i18nDirectives = nodes
            .filter((n): n is I18nNode => n.type === "i18n")
            .map((n) => n as unknown as I18nDirective);
          for (const directive of i18nDirectives) {
            const result = i18nResolver.resolve(directive);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, result.content, {
                markApplied: true,
              });
              fileLog(`  ${icons.check} ${chalk.dim("i18n")} ${chalk.cyan(directive.reference)}`);
            }
          }
        }

        // 3. Fragment directives
        if (fragmentResolver) {
          const fragmentDirectives = nodes
            .filter((n): n is FragmentNode => n.type === "fragment")
            .map((n) => n as unknown as FragmentDirective);
          for (const directive of fragmentDirectives) {
            const result = await fragmentResolver.resolve(directive);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, {
                markApplied: true,
              });
              const src =
                directive.source.length > 50
                  ? directive.source.slice(0, 49) + "\u2026"
                  : directive.source;
              fileLog(`  ${icons.check} ${chalk.dim("fragment")} ${chalk.cyan(src)}`);
            }
          }
        }

        // 4. CMR directives
        if (cmrResolver) {
          // Layout nodes own inner <cmr> children — skip flat-cmr nodes whose
          // source range falls inside a layout (table/list) node so they are
          // not double-rendered by both the layout pass and this flat pass.
          const layoutRanges = nodes
            .filter((n) => n.type === "list" || n.type === "table" || n.type === "card")
            .map((n) => n.range);
          const isInsideLayout = (n: FlatCmrNode): boolean =>
            layoutRanges.some((r) => n.range.start >= r.start && n.range.end <= r.end);

          const cmrDirectives = nodes
            .filter(
              (n): n is FlatCmrNode =>
                n.type === "flat-cmr" && (options.overwrite || !n.applied) && !isInsideLayout(n)
            )
            .map((n) => n as unknown as CmrDirective);
          for (const directive of cmrDirectives) {
            const result = await cmrResolver.resolve(directive);
            if (!result.success) {
              // CMR directive failed: treat as fatal error
              fileLog(
                `  ${icons.cross} ${chalk.red("cmr")} ${chalk.cyan(directive.command)} ${chalk.red(result.error || "unknown error")}`
              );
              throw new Error(
                `CMR directive failed in ${relativePath}: ${directive.command}\n${result.error}`
              );
            }
            if (result.content !== undefined) {
              // When a handler returns omit:true, render an empty body (no
              // placeholder) and leave the surrounding H3 heading in place.
              const body = result.omit ? "" : `\n\n${result.content}\n\n`;
              content = replaceDirectiveContent(content, directive, body, { markApplied: true });
              fileLog(`  ${icons.check} ${chalk.dim("cmr")} ${chalk.cyan(directive.command)}`);
            }
          }
        }

        // 5. LLM directives (single batch call for all pending blocks)
        if (!skip.has("llm")) {
          const llmResult = await renderLLMDirectives(content, cwd, {
            precomputedResults: globalLLMResults.get(file),
            overwriteApplied: options.overwrite,
            onStart: (prompts) => {
              spinner.text =
                chalk.dim(`[${done}/${total}]`) +
                ` ${chalk.bold(relativePath)}` +
                chalk.dim(` · llm (${prompts.length} block${prompts.length === 1 ? "" : "s"})…`);
            },
            onComplete: (prompts) => {
              for (const prompt of prompts) {
                const preview = prompt.length > 50 ? prompt.slice(0, 49) + "\u2026" : prompt;
                fileLog(`  ${icons.check} ${chalk.dim("llm")} ${chalk.cyan(preview)}`);
              }
              refreshSpinner();
            },
            onUnresolved: (msg, error) => {
              const detail = error
                ? chalk.dim(`: ${error.length > 120 ? error.slice(0, 119) + "\u2026" : error}`)
                : "";
              fileLog(`  ${icons.cross} ${chalk.dim("llm")} ${chalk.red(msg)}${detail}`);
              // Extract prompt name from "Unresolved LLM directive: <!-- <llm prompt=\"...\"" pattern
              const promptMatch = msg.match(/llm prompt="([^"]+)"/);
              const promptName =
                promptMatch?.[1] ?? msg.replace(/^Unresolved LLM directive:\s*/i, "").slice(0, 60);
              unresolvedDirectives.push({ file: relativePath, prompt: promptName, error });
              refreshSpinner();
            },
          });
          content = llmResult.content;
        }

        // 6. TOC directives — re-parse from the fully-rendered content so that
        //    ranges are accurate after all other phases may have inserted content.
        //    Always overwrite the TOC when other phases changed content this run,
        //    because headers may have been added/removed by layout or CMR phases.
        if (tocResolver) {
          const contentChangedBeforeToc = content !== original;
          const freshNodes = parseAllDirectives(content);
          const tocDirectives = freshNodes
            .filter(
              (n): n is TocNode =>
                n.type === "toc" && (options.overwrite || contentChangedBeforeToc || !n.applied)
            )
            .map((n) => n as unknown as TocDirective);
          for (const directive of tocDirectives) {
            const result = tocResolver.resolve(directive, content);
            if (result.success && result.content !== undefined) {
              content = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, {
                markApplied: true,
              });
              const entryCount = result.content
                .split("\n")
                .filter((l) => l.trim().startsWith("- ")).length;
              fileLog(
                `  ${icons.check} ${chalk.dim("toc")} ${chalk.dim(`(${entryCount} entr${entryCount === 1 ? "y" : "ies"})`)}`
              );
            }
          }
        }

        const hasErrors = logs.some((l) => l.includes(icons.cross));
        const changed = content !== original;
        // Show block if: content changed, errors present, or --overwrite was used
        // and we actually processed some directives (logs exist) but values were unchanged.
        const upToDate = !changed && !hasErrors && logs.length > 0;
        if (!aborted && (changed || hasErrors || upToDate)) {
          if (options.output) {
            if (changed) {
              if (renderedCount > 0) process.stdout.write("\n");
              process.stdout.write(`--- ${relativePath} ---\n`);
              process.stdout.write(content);
            }
          } else if (options.apply) {
            if (changed) {
              const { writeFileSync } = await import("node:fs");
              writeFileSync(file, content);
            }
            const prefix = changed ? icons.check : hasErrors ? icons.cross : chalk.dim(icons.check);
            printBlock([`${prefix} ${chalk.bold(relativePath)}`, ...logs, ""]);
          } else {
            const prefix = changed
              ? `${chalk.dim("dry-run")} ${icons.check}`
              : hasErrors
                ? icons.cross
                : `${chalk.dim("dry-run")} ${chalk.dim(icons.check)}`;
            printBlock([`${prefix} ${chalk.bold(relativePath)}`, ...logs, ""]);
          }
          if (changed) renderedCount++;
          else if (upToDate) upToDateCount++;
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

      await Promise.all(Array.from({ length: Math.min(concurrency, total) }, worker));

      process.off("SIGINT", cleanup);
      process.off("SIGTERM", cleanup);
      spinner.stop();

      if (!options.output) {
        if (renderedCount === 0 && upToDateCount === 0 && unresolvedDirectives.length === 0) {
          output.success("No pending directives found");
        } else if (renderedCount > 0) {
          if (options.apply) {
            output.success(`Rendered ${renderedCount} file(s)`);
          } else {
            output.info(`Would render ${renderedCount} file(s) (use --apply to write)`);
          }
        } else if (upToDateCount > 0 && unresolvedDirectives.length === 0) {
          output.success(`${upToDateCount} file(s) already up to date`);
        }
      }

      if (unresolvedDirectives.length > 0) {
        process.stdout.write("\n");
        output.error(`${unresolvedDirectives.length} unresolved LLM directive(s):`);
        // Group by file
        const byFile = new Map<string, string[]>();
        for (const { file, prompt } of unresolvedDirectives) {
          if (!byFile.has(file)) byFile.set(file, []);
          byFile.get(file)!.push(prompt);
        }
        for (const [file, prompts] of byFile) {
          process.stdout.write(`  ${chalk.bold(file)}\n`);
          for (const p of prompts) {
            process.stdout.write(`    ${chalk.dim("•")} ${chalk.yellow(p)}\n`);
          }
        }
        process.stdout.write("\n");
        process.exit(1);
      }
    }
  );

/**
 * docs render clear - Clear generated content from applied directives
 */
renderCommand
  .command("clear")
  .description(
    "Clear generated content from applied directives, restoring them to pending state with a placeholder"
  )
  .argument("[files...]", "Files to clear (default: all .md files)")
  .option("--apply", "Write cleared output to files (default: dry-run only)")
  .option("--output", "Print cleared content to stdout instead of writing to files")
  .option("--concurrency <n>", "Number of files to process in parallel", "4")
  .option(
    "--types <types...>",
    "Directive types to clear: badges, llm, flat-cmr, fragment, toc, table, list, card, var, code (default: all)"
  )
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

      const clearTypes = new Set(
        options.types ?? [
          "badges",
          "llm",
          "flat-cmr",
          "fragment",
          "toc",
          "table",
          "list",
          "card",
          "var",
          "code",
        ]
      );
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
        : ({ start: () => {}, stop: () => {}, text: "" } as unknown as ReturnType<typeof ora>);

      const refreshSpinner = (): void => {
        if (!useSpinner) return;
        spinner.text =
          chalk.dim(`[${done}/${total}]`) +
          " Clearing…" +
          (inFlight > 0 ? chalk.dim(` · ${inFlight} in flight`) : "");
      };

      const printBlock = (lines: string[]): void => {
        if (useSpinner) spinner.stop();
        process.stdout.write(lines.join("\n") + "\n");
        if (useSpinner) {
          spinner.start();
          refreshSpinner();
        }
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
       * Clear a table/list directive: strip `applied` from opening tag, preserve
       * nested data/cmr structure, and remove only the rendered content that
       * appears after the last <!-- </data> --> close tag.
       */
      function clearTableDirective(
        content: string,
        directive: { rawOpen: string; rawClose: string }
      ): string {
        const { rawOpen, rawClose } = directive;
        const openIdx = content.indexOf(rawOpen);
        if (openIdx < 0) return content;
        const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
        if (closeIdx < 0) return content;

        const newOpen = removeApplied(rawOpen);
        const inner = content.slice(openIdx + rawOpen.length, closeIdx);

        const dataCloseTag = "<!-- </data> -->";
        const lastDataClose = inner.lastIndexOf(dataCloseTag);
        if (lastDataClose < 0) {
          // No data children — fall back to standard placeholder clear
          return clearDirective(content, directive);
        }

        const keptInner = inner.slice(0, lastDataClose + dataCloseTag.length);
        return (
          content.slice(0, openIdx) +
          newOpen +
          keptInner +
          "\n\n" +
          rawClose +
          content.slice(closeIdx + rawClose.length)
        );
      }

      /**
       * Clear a var directive: strip `applied` attribute and empty the content.
       * Var directives are inline — no block placeholder is inserted.
       */
      function clearVarDirective(
        content: string,
        directive: { rawOpen: string; rawClose: string }
      ): string {
        const { rawOpen, rawClose } = directive;
        const openIdx = content.indexOf(rawOpen);
        if (openIdx < 0) return content;
        const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
        if (closeIdx < 0) return content;
        const newOpen = removeApplied(rawOpen);
        return (
          content.slice(0, openIdx) + newOpen + rawClose + content.slice(closeIdx + rawClose.length)
        );
      }

      /**
       * Clear a code directive: strip `applied` from the opening tag and remove only the
       * cmr-generated declaration lines from the fenced block, keeping hand-written code.
       */
      function clearCodeDirective(
        content: string,
        directive: { rawOpen: string; rawClose: string }
      ): string {
        const { rawOpen, rawClose } = directive;
        const openIdx = content.indexOf(rawOpen);
        if (openIdx < 0) return content;
        const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
        if (closeIdx < 0) return content;

        const inner = content.slice(openIdx + rawOpen.length, closeIdx);
        const clearedInner = inner.replace(
          /```([\w.-]*)\n([\s\S]*?)```/,
          (_match, lang: string, body: string) =>
            "```" + lang + "\n" + stripGeneratedVarDeclarations(body) + "```"
        );
        return (
          content.slice(0, openIdx) +
          removeApplied(rawOpen) +
          clearedInner +
          content.slice(closeIdx)
        );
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
          // Already in placeholder state — skip
          if (/^\s*`directive:\s/.test(node.innerContent)) continue;

          // var is inline: only clear when applied; no block placeholder
          if (node.type === "var") {
            if (!node.applied) continue;
          }

          const before = content;
          if (node.type === "var") {
            content = clearVarDirective(content, {
              rawOpen: node.rawOpen,
              rawClose: node.rawClose,
            });
          } else if (node.type === "table" || node.type === "list" || node.type === "card") {
            content = clearTableDirective(content, {
              rawOpen: node.rawOpen,
              rawClose: node.rawClose,
            });
          } else if (node.type === "code") {
            content = clearCodeDirective(content, {
              rawOpen: node.rawOpen,
              rawClose: node.rawClose,
            });
          } else {
            content = clearDirective(content, { rawOpen: node.rawOpen, rawClose: node.rawClose });
          }
          if (content !== before) {
            const tag = innerTag(node.rawOpen);
            const oldVal = node.innerContent.trim();
            const snippet =
              oldVal.length > 0 && !/^\s*`directive:\s/.test(oldVal)
                ? chalk.dim(" \u2190 ") +
                  chalk.dim(
                    oldVal.replace(/\s*\n\s*/g, " ").slice(0, 60) +
                      (oldVal.replace(/\s*\n\s*/g, " ").length > 60 ? "\u2026" : "")
                  )
                : "";
            logs.push(`  ${icons.check} ${chalk.dim("clear")} ${chalk.dim(tag)}${snippet}`);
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
            printBlock([
              `${icons.check} ${chalk.bold(relativePath)} ${chalk.dim(`(${cleared})`)}`,
              ...logs,
              "",
            ]);
          } else {
            printBlock([
              `${chalk.dim("dry-run")} ${icons.check} ${chalk.bold(relativePath)} ${chalk.dim(`(${cleared})`)}`,
              ...logs,
              "",
            ]);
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

      await Promise.all(Array.from({ length: Math.min(concurrency, total) }, worker));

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
  .action(
    async (
      files: string[],
      options: {
        dryRun?: boolean;
        rule?: string[];
        emoji?: boolean;
        emojiShortcode?: boolean;
      }
    ) => {
      const cwd = process.cwd();
      const spinner = ora("Finding fixable issues...").start();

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

      const repoType = inferRepoType(basename(cwd));
      // Merge repo-type policy disabled rules into the set
      const fixPolicy = resolveRepoTypePolicy(repoType ? `.${repoType}` : "");
      for (const r of fixPolicy.disabledRules ?? []) disabledRules.add(r);
      rules = rules.filter((rule) => !disabledRules.has(rule.name));
      const processor = new DocumentProcessor(rules, {
        repoRoot: cwd,
        config: processorConfig,
        fix: true,
        repoType: repoType || undefined,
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
            process.stdout.write(renderEmojiText(`Would fix: ${relativePath}`) + "\n");
          } else {
            const { writeFileSync } = await import("node:fs");
            writeFileSync(file, outputContent);
            process.stdout.write(renderEmojiText(`Fixed: ${relativePath}`) + "\n");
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
const headersCommand = new Command("headers").description("Header validation commands");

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
    process.stdout.write("\n");

    for (const fileResult of result.results) {
      const issues = fileResult.issues.filter(
        (i) => i.rule.includes("header") || i.rule.includes("toc")
      );
      if (issues.length === 0 && !options.showValid) continue;

      const relativePath = fileResult.filePath.replace(cwd + "/", "");
      process.stdout.write(chalk.bold(relativePath) + "\n");

      for (const issue of issues) {
        const icon =
          issue.severity === "error"
            ? icons.cross
            : issue.severity === "warning"
              ? icons.warning
              : icons.check;
        process.stdout.write(`  ${icon} ${renderEmojiText(issue.message)}\n`);
      }
      process.stdout.write("\n");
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
      process.stdout.write(JSON.stringify({ items }, null, 2) + "\n");
      return;
    }

    output.heading("Typed Headers");
    process.stdout.write("\n");

    for (const header of typedHeaders) {
      const emoji = renderEmojiText(header.emoji, "emoji");
      const variableSuffix = header.variable ? chalk.dim(" (variable)") : "";
      const category = header.category ? chalk.cyan(`[${header.category}]`) : "";
      process.stdout.write(`  ${emoji} ${chalk.bold(header.name)}${variableSuffix} ${category}\n`);
      if (header.description) {
        process.stdout.write(`      ${chalk.dim(header.description)}\n`);
      }
      if (header.examples && header.examples.length > 0) {
        process.stdout.write(
          `      ${chalk.dim("e.g.")} ${chalk.dim(header.examples.join(", "))}\n`
        );
      }
    }
  });

docsCommand.addCommand(headersCommand);

/**
 * docs directives - Directive registry commands
 */
const directivesCommand = new Command("directives").description("Directive registry commands");

directivesCommand
  .command("list")
  .description("List all registered CMR directive handlers")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const handlers = defaultRegistry.list().sort((a, b) => {
      const ka = `${a.group}.${a.subcommand}`;
      const kb = `${b.group}.${b.subcommand}`;
      return ka.localeCompare(kb);
    });

    if (options.json) {
      const items = handlers.map((h) => ({
        cmd: `${h.group}.${h.subcommand}`,
        description: h.description ?? "",
        allowedTypes: h.allowedTypes ?? [],
      }));
      process.stdout.write(JSON.stringify({ items }, null, 2) + "\n");
      return;
    }

    if (handlers.length === 0) {
      output.info("No handlers registered.");
      return;
    }

    output.heading(`Registered CMR Directive Handlers (${handlers.length})`);
    process.stdout.write("\n");
    for (const handler of handlers) {
      const cmd = `${handler.group}.${handler.subcommand}`;
      const types =
        (handler.allowedTypes ?? []).length > 0
          ? chalk.dim(` [${handler.allowedTypes!.join(", ")}]`)
          : "";
      process.stdout.write(`  ${icons.bullet} ${chalk.cyan(cmd)}${types}\n`);
      if (handler.description) {
        process.stdout.write(`      ${chalk.dim(handler.description)}\n`);
      }
    }
  });

docsCommand.addCommand(directivesCommand);

/**
 * docs mappings - LLM header prompt mapping commands
 */
const mappingsCommand = new Command("mappings").description("LLM header prompt mapping commands");

mappingsCommand
  .command("list")
  .description("List all LLM header prompt mappings from .chimera-lab/config.json")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const cwd = process.cwd();
    let repoPath = cwd;
    try {
      const resolvedConfig = await getConfigResolver().resolve();
      repoPath = resolvedConfig.repoPath ?? cwd;
    } catch {
      /* fallback to cwd */
    }

    const settings = new ConfigService(repoPath).loadConfig();
    const prompts = settings?.llm?.headerPrompts ?? {};
    const entries = Object.entries(prompts).sort(([a], [b]) => a.localeCompare(b));

    if (options.json) {
      const items = entries.map(([key, prompt]) => ({ key, prompt }));
      process.stdout.write(JSON.stringify({ items }, null, 2) + "\n");
      return;
    }

    if (entries.length === 0) {
      output.info("No LLM header prompts configured.");
      return;
    }

    output.heading(`LLM Header Prompt Mappings (${entries.length})`);
    process.stdout.write("\n");
    for (const [key, prompt] of entries) {
      process.stdout.write(`  ${icons.bullet} ${chalk.cyan(key)}\n`);
      process.stdout.write(`      ${chalk.dim(String(prompt))}\n`);
    }
  });

docsCommand.addCommand(mappingsCommand);
const i18nCommand = new Command("i18n").description("Internationalization (i18n) operations");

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
            locale: d.parsed.locale,
            file: d.parsed.file,
            key: d.parsed.key,
            line: d.line,
          })),
        });
      }
    }

    spinner.stop();

    if (options.json) {
      process.stdout.write(JSON.stringify(results, null, 2) + "\n");
      return;
    }

    if (results.length === 0) {
      output.info("No i18n directives found");
      return;
    }

    output.heading(
      `I18n Directives (${results.reduce((acc, r) => acc + r.directives.length, 0)} total)`
    );
    process.stdout.write("\n");

    for (const result of results) {
      process.stdout.write(chalk.bold(result.file) + "\n");
      for (const d of result.directives) {
        process.stdout.write(
          `  ${icons.bullet} ${chalk.cyan(`${d.locale}.${d.file}.${d.key}`)} ${chalk.dim(`:${d.line}`)}\n`
        );
      }
      process.stdout.write("\n");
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
            directive: `${directive.parsed.locale}.${directive.parsed.file}.${directive.parsed.key}`,
            line: directive.line,
            error: result.error!,
          });
        }
      }
    }

    spinner.stop();

    if (options.json) {
      process.stdout.write(JSON.stringify({ totalDirectives, errors }, null, 2) + "\n");
      return;
    }

    if (errors.length === 0) {
      output.success(`All ${totalDirectives} i18n references resolved successfully`);
      return;
    }

    output.heading(`I18n Check Results`);
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Total directives: ${chalk.bold(totalDirectives)}\n`);
    process.stdout.write(`  ${icons.cross} Unresolved: ${chalk.bold.red(errors.length)}\n`);
    process.stdout.write("\n");

    for (const err of errors) {
      process.stdout.write(`${chalk.bold(err.file)}${chalk.dim(`:${err.line}`)}\n`);
      process.stdout.write(`  ${icons.cross} ${chalk.cyan(err.directive)}: ${err.error}\n`);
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
      process.stdout.write(JSON.stringify(locales, null, 2) + "\n");
      return;
    }

    if (locales.length === 0) {
      output.info("No locales found in docs/lang/");
      return;
    }

    output.heading("Available Locales");
    for (const locale of locales) {
      process.stdout.write(
        `  ${icons.bullet} ${chalk.bold(locale.code)} (${locale.files.length} files)\n`
      );
      for (const file of locale.files) {
        process.stdout.write(`      ${chalk.dim(file)}\n`);
      }
    }
  });

docsCommand.addCommand(i18nCommand);

/**
 * docs llm - LLM context commands
 */
const llmCommand = new Command("llm").description("LLM context building operations");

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
      process.stdout.write(JSON.stringify(results, null, 2) + "\n");
      return;
    }

    if (results.length === 0) {
      output.info("No LLM directives found");
      return;
    }

    output.heading(
      `LLM Directives (${results.reduce((acc, r) => acc + r.directives.length, 0)} total)`
    );
    process.stdout.write("\n");

    for (const result of results) {
      process.stdout.write(chalk.bold(result.file) + "\n");
      for (const d of result.directives) {
        process.stdout.write(
          `  ${icons.bullet} ${chalk.dim(`:${d.line}`)} ${chalk.cyan(d.prompt)}\n`
        );
      }
      process.stdout.write("\n");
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
      process.stdout.write(JSON.stringify(context, null, 2) + "\n");
      return;
    }

    output.heading("LLM Context");
    process.stdout.write("\n");
    process.stdout.write(chalk.bold("Prompt:") + "\n");
    process.stdout.write(chalk.dim(directive.prompt) + "\n");
    process.stdout.write("\n");
    process.stdout.write(chalk.bold("References:") + "\n");
    for (const ref of context.references) {
      const item = context.context.find((c) => c.reference.raw === ref.raw);
      const icon = item?.success ? icons.check : icons.cross;
      process.stdout.write(`  ${icon} ${chalk.cyan(ref.raw)} (${ref.type})\n`);
    }
    process.stdout.write("\n");

    if (context.combinedContext) {
      process.stdout.write(chalk.bold("Combined Context:") + "\n");
      process.stdout.write(chalk.dim("---") + "\n");
      process.stdout.write(
        context.combinedContext.substring(0, 1000) +
          (context.combinedContext.length > 1000 ? "..." : "") +
          "\n"
      );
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
      process.stdout.write(JSON.stringify(status, null, 2) + "\n");
      return;
    }

    output.heading("LLM Backend Status");
    process.stdout.write("\n");

    if (status.available) {
      process.stdout.write(`  ${icons.check} Provider: ${chalk.green(status.provider)}\n`);
    } else {
      process.stdout.write(`  ${icons.cross} Not available\n`);
      process.stdout.write(`  ${icons.bullet} ${chalk.dim(status.error)}\n`);
    }
  });

llmCommand
  .command("run")
  .description("Run LLM on a directive and show result")
  .argument("<file>", "File containing the directive")
  .option("-l, --line <line>", "Line number of directive", parseInt)
  .option("--apply", "Apply result back to file (replace directive)")
  .option("--json", "Output as JSON")
  .action(async (file: string, options: { line?: number; apply?: boolean; json?: boolean }) => {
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
      process.stdout.write(
        JSON.stringify(
          { prompt: directive.prompt, references: context.references, result: result.content },
          null,
          2
        ) + "\n"
      );
      return;
    }

    // Show result
    output.heading("LLM Result");
    process.stdout.write("\n");
    process.stdout.write(chalk.bold("Prompt:") + "\n");
    process.stdout.write(chalk.dim(directive.prompt) + "\n");
    process.stdout.write("\n");
    process.stdout.write(chalk.bold("Response:") + "\n");
    process.stdout.write(result.content + "\n");
    process.stdout.write("\n");

    // Apply if requested
    if (options.apply && result.content) {
      const { writeFileSync } = await import("node:fs");

      // Keep directive marked as applied, add result after it
      const newContent = replaceDirectiveContent(content, directive, `\n\n${result.content}\n\n`, {
        markApplied: true,
      });
      writeFileSync(filePath, newContent);
      output.success(`Applied result to ${file}`);
    }
  });

docsCommand.addCommand(llmCommand);
