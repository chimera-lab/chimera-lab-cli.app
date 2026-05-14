/**
 * Graph command group
 *
 * Assembles all graph subcommands:
 *   graph agents relation [agent]  — PlantUML agents relation diagram
 *   graph agents structure         — List actual .agent.md files
 *   graph template relation        — Template usage relationships
 *   graph repo hierarchy           — Repository hierarchy (with --filter)
 *   graph docs structure           — Documentation files grouped by directory
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { mkdirSync, existsSync, readFileSync } from "node:fs";
import { join, relative, basename, resolve } from "node:path";
import { globSync } from "glob";
import { getOrgService, getPathResolver, GitClient } from "@chimera-lab/services";
import { discoverAgents } from "@chimera-lab/documents";
import { GraphvizGenerator, getASTParser, isTypedHeader, matchVariableHeader, renderEmojiText } from "@chimera-lab/core";
import type { RenderFormat } from "@chimera-lab/core";
import { output } from "../../utils/console.js";
import { agentsRelationCommand } from "./agents-relation.js";

export { agentsRelationCommand };

// ============================================================================
// Shared helpers
// ============================================================================

/** Ensure output directory exists and return the resolved output path. */
function resolveOutputPath(
  repoRoot: string,
  filename: string,
  format: string,
  userPath?: string,
): string | undefined {
  if (format === "tree") return undefined;
  if (userPath) return userPath;
  const dir = join(repoRoot, "docs", "diagrams");
  mkdirSync(dir, { recursive: true });
  return join(dir, `${filename}.${format}`);
}

/** Check graphviz is available; print error and exit if not. */
function ensureGraphviz(): void {
  if (!GraphvizGenerator.checkAvailable()) {
    output.error(
      "graphviz `dot` binary not found. Install graphviz and ensure `dot` is in PATH.",
    );
    process.exit(1);
  }
}

// ============================================================================
// graph agents
// ============================================================================

const graphAgentsCommand = new Command("agents").description(
  "Agent relationship graphs",
);

graphAgentsCommand.addCommand(agentsRelationCommand);

// ── graph agents structure ──────────────────────────────────────────────────

graphAgentsCommand
  .command("structure")
  .description("Show actual .agent.md files in .github/agents/")
  .option("-f, --format <format>", "Output format (tree, dot, png, svg)", "tree")
  .option("-o, --output-file <path>", "Output file path")
  .option("--repo <path>", "Repository path (default: repo root or cwd)")
  .action(
    async (options: { format: string; outputFile?: string; repo?: string }) => {
      const spinner = ora("Discovering agents...").start();

      try {
        const resolver = getPathResolver();
        const repoRoot =
          options.repo ?? (await resolver.getRepoPath()) ?? process.cwd();

        spinner.stop();

        const agents = discoverAgents(repoRoot);
        const agentsDir = join(repoRoot, ".github", "agents");

        if (!existsSync(agentsDir)) {
          output.warning("No .github/agents/ directory found");
          return;
        }

        if (options.format === "tree") {
          // ── tree view ──
          const dirLabel = chalk.cyan(".github/agents/");
          const count = chalk.dim(`(${agents.length} agents)`);
          process.stdout.write(`  ${dirLabel} ${count}\n`);
          for (const agent of agents.sort((a, b) =>
            a.name.localeCompare(b.name),
          )) {
            process.stdout.write(`    └── ${chalk.magenta(basename(agent.path))}\n`);
          }
        } else {
          // ── graphviz ──
          ensureGraphviz();
          const outPath = resolveOutputPath(
            repoRoot,
            "agents-structure",
            options.format,
            options.outputFile,
          );

          const graph = GraphvizGenerator.createDigraph(
            "agents_structure",
            "Agent Structure Graph",
          );

          GraphvizGenerator.addNode(
            graph,
            ".github/agents/",
            ".github/agents/",
            "topic",
          );

          for (const agent of agents) {
            const fileId = basename(agent.path).replace(/\./g, "_");
            GraphvizGenerator.addNode(
              graph,
              fileId,
              basename(agent.path),
              "default",
              "note",
            );
            GraphvizGenerator.addEdge(
              graph,
              ".github/agents/",
              fileId,
              undefined,
              "dependency",
            );
          }

          GraphvizGenerator.render(graph, options.format as RenderFormat, outPath);
          if (outPath) {
            output.success(`Graph saved to: ${outPath}`);
          }
        }
      } catch (err) {
        spinner.stop();
        output.error(String(err));
        process.exit(1);
      }
    },
  );

// ============================================================================
// graph template
// ============================================================================

const graphTemplateCommand = new Command("template").description(
  "Template relationship graphs",
);

// ── graph template relation ─────────────────────────────────────────────────

graphTemplateCommand
  .command("relation")
  .description("Show template→repository relationships")
  .option("-f, --format <format>", "Output format (tree, dot, png, svg)", "tree")
  .option("-o, --output-file <path>", "Output file path")
  .action(async (options: { format: string; outputFile?: string }) => {
    const spinner = ora("Loading repositories...").start();

    try {
      const service = getOrgService();
      const repos = await service.getAllRepos();
      const resolver = getPathResolver();
      const repoRoot = (await resolver.getRepoPath()) ?? process.cwd();

      spinner.stop();

      if (options.format === "tree") {
        // ── tree view ──
        for (const repo of [...repos].sort((a, b) =>
          a.name.localeCompare(b.name),
        )) {
          const repoLabel = chalk.cyan(repo.name);
          const tplLabel = chalk.magenta(repo.template ?? "(no template)");
          const role = repo.isTemplate
            ? chalk.green("template")
            : chalk.dim("uses");
          process.stdout.write(`  ${repoLabel}\n`);
          process.stdout.write(`    └── ${tplLabel}\n`);
          process.stdout.write(`          └── ${role}\n`);
        }
      } else {
        // ── graphviz ──
        ensureGraphviz();
        const outPath = resolveOutputPath(
          repoRoot,
          "template-relation",
          options.format,
          options.outputFile,
        );

        const graph = GraphvizGenerator.createDigraph(
          "template_usage",
          "Template Usage Graph",
        );

        // Repo nodes
        for (const repo of repos) {
          const styleType = GraphvizGenerator.getRepoStyleType(
            repo.template ?? "",
          );
          const label = `${repo.name}\\n(${repo.template ?? "none"})`;
          GraphvizGenerator.addNode(graph, repo.name, label, styleType);
        }

        // Template nodes + repo → template edges
        const seen = new Set<string>();
        for (const repo of repos) {
          const tpl = repo.template;
          if (!tpl || tpl === "None") continue;
          if (!seen.has(tpl)) {
            GraphvizGenerator.addNode(graph, tpl, tpl, "template");
            seen.add(tpl);
          }
          GraphvizGenerator.addEdge(graph, repo.name, tpl, "uses", "template");
        }

        GraphvizGenerator.render(graph, options.format as RenderFormat, outPath);
        if (outPath) {
          output.success(`Graph saved to: ${outPath}`);
        }
      }
    } catch (err) {
      spinner.stop();
      output.error(String(err));
      process.exit(1);
    }
  });

// ============================================================================
// graph repo
// ============================================================================

const graphRepoCommand = new Command("repo").description(
  "Repository relationship graphs",
);

// ── graph repo hierarchy ────────────────────────────────────────────────────

graphRepoCommand
  .command("hierarchy")
  .description("Generate repository hierarchy graph")
  .option("-F, --format <format>", "Output format (tree, dot, png, svg)", "tree")
  .option("-f, --filter <filter>", "Filter by suffix (e.g. .topic) or name pattern")
  .option("-o, --output-file <path>", "Output file path")
  .action(
    async (options: {
      format: string;
      filter?: string;
      outputFile?: string;
    }) => {
      const spinner = ora("Loading repositories...").start();

      try {
        const service = getOrgService();
        const resolver = getPathResolver();
        const repoRoot = (await resolver.getRepoPath()) ?? process.cwd();

        let repos = await service.getAllRepos();

        // Apply filter
        if (options.filter) {
          const f = options.filter;
          if (f.startsWith(".")) {
            // suffix filter (e.g. .topic)
            repos = repos.filter((r) => r.suffix === f);
          } else {
            // pattern filter
            const regex = new RegExp(f);
            repos = repos.filter((r) => regex.test(r.name));
          }
        }

        spinner.stop();

        if (options.format === "tree") {
          // ── tree view — indent by level, color by template type ──
          for (const repo of repos) {
            const indent = "  ".repeat(repo.level + 1);
            const tpl = repo.template ?? "";
            let emoji: string;
            let color: (s: string) => string;
            if (tpl.includes("template")) {
              emoji = "📄";
              color = chalk.blue;
            } else if (tpl.includes("topic")) {
              emoji = "📚";
              color = chalk.cyan;
            } else if (tpl.includes("project")) {
              emoji = "🚀";
              color = chalk.green;
            } else {
              emoji = "📦";
              color = chalk.yellow;
            }
            process.stdout.write(`${indent}${emoji} ${color(repo.name)} ${chalk.dim(tpl)}\n`);
          }
        } else {
          // ── graphviz ──
          ensureGraphviz();
          const outPath = resolveOutputPath(
            repoRoot,
            "repo-hierarchy",
            options.format,
            options.outputFile,
          );

          const graph = GraphvizGenerator.createDigraph(
            "repo_hierarchy",
            "Repository Hierarchy Graph",
            { rankdir: "LR" },
          );

          const repoNames = new Set(repos.map((r) => r.name));

          for (const repo of repos) {
            const styleType = GraphvizGenerator.getRepoStyleType(
              repo.template ?? "",
            );
            const label = `${repo.name}\\nLevel: ${repo.level}`;
            GraphvizGenerator.addNode(graph, repo.name, label, styleType);
          }

          // Add edges: child → last parent-level repo seen before it
          const lastParent = new Map<number, string>();
          for (const repo of repos) {
            lastParent.set(repo.level, repo.name);
            const parentName = lastParent.get(repo.level - 1);
            if (parentName && repoNames.has(parentName)) {
              GraphvizGenerator.addEdge(
                graph,
                repo.name,
                parentName,
                `L${repo.level}`,
                "hierarchy",
              );
            }
          }

          GraphvizGenerator.render(
            graph,
            options.format as RenderFormat,
            outPath,
          );
          if (outPath) {
            output.success(`Graph saved to: ${outPath}`);
          }
        }
      } catch (err) {
        spinner.stop();
        output.error(String(err));
        process.exit(1);
      }
    },
  );

// ============================================================================
// graph docs
// ============================================================================

type Header = { level: number; text: string; rawText: string };

function isLastSibling(headers: Header[], i: number): boolean {
  const level = headers[i]!.level;
  for (let j = i + 1; j < headers.length; j++) {
    if (headers[j]!.level < level) return true;
    if (headers[j]!.level === level) return false;
  }
  return true;
}

function hasMoreAtLevel(headers: Header[], i: number, level: number): boolean {
  for (let j = i + 1; j < headers.length; j++) {
    if (headers[j]!.level < level) return false;
    if (headers[j]!.level === level) return true;
  }
  return false;
}

function renderHeaderTree(
  headers: Header[],
  isTypedFn: (h: Header) => boolean,
): void {
  for (let i = 0; i < headers.length; i++) {
    const h = headers[i]!;
    const connector = isLastSibling(headers, i) ? "└──" : "├──";
    let prefix = "";
    for (let depth = 1; depth < h.level; depth++) {
      prefix += hasMoreAtLevel(headers, i, depth) ? "│   " : "    ";
    }
    const isTyped = isTypedFn(h);
    const level = chalk.dim(`h${h.level}`);
    const renderedText = renderEmojiText(h.rawText);
    const line = `  ${prefix}${connector} ${level}  ${renderedText}`;
    process.stdout.write(isTyped ? chalk.bold(line) : line + "\n");
  }
}

const graphDocsCommand = new Command("docs").description(
  "Documentation structure graphs",
);

// ── graph docs structure ────────────────────────────────────────────────────

graphDocsCommand
  .command("structure [file]")
  .description("Show all headers in a .md file (or all .md files), highlighting typed ones")
  .option("-f, --format <format>", "Output format (tree, dot, png, svg)", "tree")
  .option("-o, --output-file <path>", "Output file path")
  .option("--repo <path>", "Repository path (default: repo root or cwd)")
  .action(
    async (file: string | undefined, options: { format: string; outputFile?: string; repo?: string }) => {
      const resolver = getPathResolver();
      const repoRoot =
        options.repo ?? (await resolver.getRepoPath()) ?? process.cwd();

      // ── single-file mode: show typed headers ────────────────────────────
      if (file) {
        const filePath = resolve(file);
        if (!existsSync(filePath)) {
          output.error(`File not found: ${filePath}`);
          process.exit(1);
        }

        const content = readFileSync(filePath, "utf-8");
        const parser = getASTParser();
        const doc = parser.parseDocument(content, filePath);

        const relPath = relative(repoRoot, filePath);
        const countLabel = chalk.dim(`(${doc.headers.length} headers)`);
        process.stdout.write("\n");
        process.stdout.write(`  ${chalk.bold.cyan(relPath)} ${countLabel}\n`);

        if (doc.headers.length === 0) {
          output.warning(":warning: No headers found in this file");
          return;
        }

        process.stdout.write("\n");
        renderHeaderTree(
          doc.headers,
          (h) => isTypedHeader(h.text) || matchVariableHeader(h.text) !== undefined,
        );
        process.stdout.write("\n");
        return;
      }

      // ── all-files mode: show typed headers for every .md file ───────────
      if (!existsSync(repoRoot)) {
        output.error(`Path not found: ${repoRoot}`);
        process.exit(1);
      }

      const pattern = join(repoRoot, "**/*.md");
      // Exclude submodule directories so the command does not crawl into sub-repos.
      // Submodules contain a .git FILE (not a dir), so the .git/** ignore does not
      // protect them. We resolve submodule paths explicitly and exclude them.
      const git = new GitClient(repoRoot);
      const submodulePaths = await git.getSubmodulePaths().catch(() => [] as string[]);
      const ignore = [
        join(repoRoot, "node_modules/**"),
        join(repoRoot, ".git/**"),
        join(repoRoot, "dist/**"),
        join(repoRoot, "**/node_modules/**"),
        ...submodulePaths.map((p) => join(repoRoot, p, "**")),
      ];
      const files = globSync(pattern, { ignore }).sort();
      const parser = getASTParser();

      for (const absFile of files) {
        const relPath = relative(repoRoot, absFile);
        const content = readFileSync(absFile, "utf-8");
        const doc = parser.parseDocument(content, absFile);

        const countLabel = chalk.dim(`(${doc.headers.length} headers)`);
        process.stdout.write("\n");
        process.stdout.write(`  ${chalk.bold.cyan(relPath)} ${countLabel}\n`);

        renderHeaderTree(
          doc.headers,
          (h) => isTypedHeader(h.text) || matchVariableHeader(h.text) !== undefined,
        );
      }
      process.stdout.write("\n");
    },
  );

// ============================================================================
// Assemble graph command
// ============================================================================

export const graphCommand = new Command("graph").description(
  "Visual graph generation",
);

graphCommand.addCommand(graphAgentsCommand);
graphCommand.addCommand(graphTemplateCommand);
graphCommand.addCommand(graphRepoCommand);
graphCommand.addCommand(graphDocsCommand);
