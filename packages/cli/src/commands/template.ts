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
// Directive section metadata
// ---------------------------------------------------------------------------

/**
 * Per-directive section configuration.
 *
 * When `sync-directives` injects a missing directive it wraps it in a H3
 * sub-heading under the typed H2 `parentSection`.  That makes the injected
 * header immune to `typed-header-content` (which only validates H2) while
 * letting `header-inheritance` auto-correct the emoji via `cmr docs fix`.
 */
interface DirectiveSectionConfig {
  /** Human-readable title used as the H3 heading (e.g. "Knowledge Domains") */
  title: string;
  /**
   * Exact text of the typed H2 parent (without emoji) to inject under.
   * The injector will search for `## …: {parentSection}` in the file.
   * Falls back to end-of-file when the section is absent.
   */
  parentSection: string;
}

/**
 * Known section configs keyed by directive command string.
 * Extend this map when new directives are added to the registry.
 */
const DIRECTIVE_SECTIONS: Readonly<Record<string, DirectiveSectionConfig>> = {
  // .org required directives
  "org.topic":       { title: "Knowledge Domains",   parentSection: "Overview"   },
  "project.list":    { title: "Projects",             parentSection: "Overview"   },
  "org.stats":       { title: "Statistics",           parentSection: "Structure"  },
  "org.types":       { title: "Repository Types",     parentSection: "Structure"  },
  "org.inheritance": { title: "Template Hierarchy",   parentSection: "Structure"  },
  // .org recommended directives (injected only when explicitly listed as required)
  "org.popular":     { title: "Popular Repositories", parentSection: "Structure"  },
  "org.pinned":      { title: "Pinned",               parentSection: "Structure"  },
  "org.recent":      { title: "Recently Updated",     parentSection: "Structure"  },
  // .topic required directives
  "org.submodules":  { title: "Submodules",           parentSection: "Overview"   },
  // .project required directives
  "project.tree":    { title: "Project Tree",         parentSection: "Structure"  },
};

/**
 * Find the end of a H2 section whose text (without emoji) matches `sectionText`.
 *
 * Returns the index (in `lines`) of the last line belonging to that section,
 * i.e. the line just before the next H2 (or end of file if none follows).
 * Returns -1 if the section is not found.
 */
function findSectionEnd(lines: string[], sectionText: string): number {
  const normalise = (s: string) =>
    s.replace(/^#+\s+/, "").replace(/:[a-z0-9_+-]+:/g, "").trim().toLowerCase();

  let inSection = false;
  let lastLineInSection = -1;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i] ?? "";
    if (/^##\s/.test(line)) {
      if (inSection) {
        // Hit the next H2 — section ended at the previous line
        return lastLineInSection;
      }
      if (normalise(line) === sectionText.toLowerCase()) {
        inSection = true;
        lastLineInSection = i;
      }
    } else if (inSection) {
      lastLineInSection = i;
    }
  }

  return inSection ? lastLineInSection : -1;
}

/**
 * Build a H3 section block for a directive.
 *
 * Uses a placeholder emoji (`:small_blue_diamond:`) so that `header-inheritance`
 * detects the mismatch and `cmr docs fix` replaces it with the parent's emoji.
 */
function buildDirectiveSection(directive: string, cfg: DirectiveSectionConfig): string {
  const block = buildPendingCmrDirective(directive);
  // Placeholder emoji — header-inheritance will fix it to match the parent H2
  return `### :small_blue_diamond: ${cfg.title}\n\n${block}`;
}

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

    const sectionCfg = DIRECTIVE_SECTIONS[directive];
    const fragment = sectionCfg
      ? buildDirectiveSection(directive, sectionCfg)
      : buildPendingCmrDirective(directive);

    if (sectionCfg) {
      // Inject at the end of the typed parent section so the H3 is a proper child
      const lines = content.split("\n");
      const endIdx = findSectionEnd(lines, sectionCfg.parentSection);

      if (endIdx !== -1) {
        // Find the last non-blank line in the section to avoid double blank lines
        let insertAt = endIdx;
        while (insertAt > 0 && (lines[insertAt] ?? "").trim() === "") {
          insertAt--;
        }
        lines.splice(insertAt + 1, 0, "", fragment);
        content = lines.join("\n");
      } else {
        // Parent section H2 not found — fall back to injecting before last </llm>
        const llmClose = "<!-- </llm> -->";
        const lastLlmIdx = content.lastIndexOf(llmClose);
        if (lastLlmIdx !== -1) {
          content =
            content.slice(0, lastLlmIdx) +
            fragment +
            "\n\n" +
            content.slice(lastLlmIdx);
        } else {
          if (!content.endsWith("\n")) content += "\n";
          content += "\n" + fragment + "\n";
        }
      }
    } else {
      // No section config — legacy fallback: inject before last </llm>
      const llmClose = "<!-- </llm> -->";
      const lastLlmIdx = content.lastIndexOf(llmClose);
      if (lastLlmIdx !== -1) {
        content =
          content.slice(0, lastLlmIdx) +
          fragment +
          "\n\n" +
          content.slice(lastLlmIdx);
      } else {
        if (!content.endsWith("\n")) content += "\n";
        content += "\n" + fragment + "\n";
      }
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
