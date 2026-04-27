/**
 * Template command group
 *
 * Commands: sync-directives
 */

import { Command } from "commander";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join, basename, resolve } from "node:path";
import chalk from "chalk";
import {
  getTypeDefinition,
  inferRepoType,
  buildPendingCmrDirective,
} from "@chimera-lab/core";
import { getPathResolver } from "@chimera-lab/services";
import { output, icons } from "../utils/console.js";

// ---------------------------------------------------------------------------
// Core logic (exported for testing)
// ---------------------------------------------------------------------------

export interface SyncDirectivesOptions {
  /** Override README path (absolute). Defaults to README.md in repoPath. */
  readmePath?: string;
  /** When true, do not write to disk — only report what would change. */
  dryRun?: boolean;
}

export interface SyncDirectivesResult {
  /** Type suffix without leading dot, e.g. "topic" */
  repoType: string;
  /** Directives already present in the README */
  alreadyPresent: string[];
  /** Directives that were (or would be) injected */
  injected: string[];
  /** Updated content (identical to original when nothing changed) */
  content: string;
}

/**
 * Inject missing requiredDirectives into a README.
 *
 * @param repoPath  Absolute path to the repository root.
 * @param opts      Optional overrides and flags.
 * @returns         Summary of what was (or would be) changed, plus updated content.
 * @throws          On unresolvable repo type or missing README.
 */
export function syncDirectives(
  repoPath: string,
  opts: SyncDirectivesOptions = {}
): SyncDirectivesResult {
  const metaPath = join(repoPath, ".chimera-lab", "meta.json");
  let metaType: string | undefined;
  if (existsSync(metaPath)) {
    try {
      const raw = JSON.parse(readFileSync(metaPath, "utf-8")) as Record<string, unknown>;
      const repo = raw["repo"] as Record<string, unknown> | undefined;
      if (typeof repo?.["type"] === "string") metaType = repo["type"];
    } catch {
      // ignore parse errors — fall back to name inference
    }
  }

  const repoName = basename(repoPath);
  const repoType = inferRepoType(repoName, metaType);

  const definition = repoType ? getTypeDefinition(repoType) : undefined;

  const resolvedReadme = opts.readmePath ?? join(repoPath, "README.md");

  if (!existsSync(resolvedReadme)) {
    throw new Error(`README not found: ${resolvedReadme}`);
  }

  const original = readFileSync(resolvedReadme, "utf-8");

  // No required directives → nothing to do
  if (!definition || definition.requiredDirectives.length === 0) {
    return { repoType, alreadyPresent: [], injected: [], content: original };
  }

  let content = original;
  const alreadyPresent: string[] = [];
  const injected: string[] = [];

  for (const directive of definition.requiredDirectives) {
    const marker = `<!-- <cmr cmd="${directive}"`;
    if (content.includes(marker)) {
      alreadyPresent.push(directive);
      continue;
    }

    const block = buildPendingCmrDirective(directive);
    const llmClose = "<!-- </llm> -->";
    const lastLlmIdx = content.lastIndexOf(llmClose);

    if (lastLlmIdx !== -1) {
      content =
        content.slice(0, lastLlmIdx) +
        block +
        "\n\n" +
        content.slice(lastLlmIdx);
    } else {
      if (!content.endsWith("\n")) content += "\n";
      content += "\n" + block + "\n";
    }

    injected.push(directive);
  }

  if (!opts.dryRun && injected.length > 0) {
    writeFileSync(resolvedReadme, content, "utf-8");
  }

  return { repoType, alreadyPresent, injected, content };
}

// ---------------------------------------------------------------------------
// Commander wiring
// ---------------------------------------------------------------------------

export const templateCommand = new Command("template").description(
  "Template management"
);

/**
 * template sync-directives — inject missing requiredDirectives into README
 */
templateCommand
  .command("sync-directives")
  .description(
    "Inject missing required CMR directives into the repository README"
  )
  .option("--path <readme-path>", "Path to the README file (defaults to README.md in repo root)")
  .option("--dry-run", "Preview changes without writing to disk")
  .action(
    async (options: { path?: string; dryRun?: boolean }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      let result: SyncDirectivesResult;
      try {
        result = syncDirectives(repoPath, {
          readmePath: options.path ? resolve(options.path) : undefined,
          dryRun: options.dryRun,
        });
      } catch (err) {
        output.error(err instanceof Error ? err.message : String(err));
        process.exit(1);
      }

      const { repoType, alreadyPresent, injected } = result;

      if (!repoType) {
        output.error(`Unable to determine repository type for: ${basename(repoPath)}`);
        process.exit(1);
      }

      if (!getTypeDefinition(repoType) || result.alreadyPresent.length + result.injected.length === 0) {
        console.log(`${icons.bullet} Nothing to sync (no requiredDirectives for type ".${repoType}")`);
        return;
      }

      output.heading(`Template sync-directives (type: .${repoType})`);
      console.log();

      for (const d of alreadyPresent) {
        console.log(`  ${chalk.green(icons.bullet)} already present: ${chalk.dim(d)}`);
      }

      for (const d of injected) {
        if (options.dryRun) {
          console.log(`  ${chalk.yellow(icons.bullet)} would inject:    ${chalk.cyan(d)}`);
        } else {
          console.log(`  ${chalk.blue(icons.bullet)} injected:         ${chalk.cyan(d)}`);
        }
      }

      console.log();

      if (injected.length === 0) {
        console.log(`  All required directives already present. Nothing to do.`);
        return;
      }

      if (options.dryRun) {
        console.log(
          `  ${chalk.yellow("Dry-run:")} ${injected.length} directive(s) would be injected. No files written.`
        );
        return;
      }

      console.log(
        `  ${chalk.green("✔")} Wrote ${injected.length} directive(s) to README`
      );
    }
  );
