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
import { join, relative, basename, dirname, resolve } from "node:path";
import { globSync } from "glob";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { discoverAgents } from "@chimera-lab/documents";
import { GraphvizGenerator, getASTParser, isTypedHeader, matchVariableHeader } from "@chimera-lab/core";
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
          console.log(`  ${dirLabel} ${count}`);
          for (const agent of agents.sort((a, b) =>
            a.name.localeCompare(b.name),
          )) {
            console.log(`    └── ${chalk.magenta(basename(agent.path))}`);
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
          console.log(`  ${repoLabel}`);
          console.log(`    └── ${tplLabel}`);
          console.log(`          └── ${role}`);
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
            console.log(
              `${indent}${emoji} ${color(repo.name)} ${chalk.dim(tpl)}`,
            );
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

const graphDocsCommand = new Command("docs").description(
  "Documentation structure graphs",
);

// ── graph docs structure ────────────────────────────────────────────────────

graphDocsCommand
  .command("structure")
  .description("Show documentation .md files grouped by directory, or typed headers in a single file")
  .option("-f, --format <format>", "Output format (tree, dot, png, svg)", "tree")
  .option("-o, --output-file <path>", "Output file path")
  .option("--repo <path>", "Repository path (default: repo root or cwd)")
  .option("--file <path>", "Show typed headers tree for a specific .md file")
  .action(
    async (options: { format: string; outputFile?: string; repo?: string; file?: string }) => {
      const resolver = getPathResolver();
      const repoRoot =
        options.repo ?? (await resolver.getRepoPath()) ?? process.cwd();

      // ── single-file mode: show typed headers ────────────────────────────
      if (options.file) {
        const filePath = resolve(options.file);
        if (!existsSync(filePath)) {
          output.error(`File not found: ${filePath}`);
          process.exit(1);
        }

        const content = readFileSync(filePath, "utf-8");
        const parser = getASTParser();
        const doc = parser.parseDocument(content, filePath);
        const headers = doc.headers;

        const typed = headers.filter(
          (h) => isTypedHeader(h.text) || matchVariableHeader(h.text) !== undefined,
        );

        const relPath = relative(repoRoot, filePath);
        const countLabel = chalk.dim(`(${typed.length} typed headers)`);
        console.log();
        console.log(`  ${chalk.cyan(relPath)} ${countLabel}`);

        if (typed.length === 0) {
          output.warning("No typed headers found in this file");
          return;
        }

        console.log();
        for (const h of typed) {
          const indent = "  ".repeat(h.level);
          const level = chalk.dim(`h${h.level}`);
          const emoji = h.emoji ? chalk.yellow(h.emoji) + " " : "";
          console.log(`  ${indent}└── ${level}  ${emoji}${h.text}`);
        }
        console.log();
        return;
      }

      // ── directory mode: show .md files grouped by dir ───────────────────
      if (!existsSync(repoRoot)) {
        output.error(`Path not found: ${repoRoot}`);
        process.exit(1);
      }

      // Discover all .md files, excluding noise
      const pattern = join(repoRoot, "**/*.md");
      const ignore = [
        join(repoRoot, "node_modules/**"),
        join(repoRoot, ".git/**"),
        join(repoRoot, "dist/**"),
        join(repoRoot, "**/node_modules/**"),
      ];
      const files = globSync(pattern, { ignore });

      // Group by directory relative to repoRoot
      const dirs = new Map<string, string[]>();
      for (const file of files) {
        const rel = relative(repoRoot, file);
        const dir = dirname(rel) === "." ? "." : dirname(rel);
        if (!dirs.has(dir)) dirs.set(dir, []);
        dirs.get(dir)!.push(basename(file));
      }

      if (options.format === "tree") {
        // ── tree view ──
        const sortedDirs = [...dirs.keys()].sort();
        for (const dir of sortedDirs) {
          const fileList = dirs.get(dir)!;
          const dirLabel = chalk.cyan(`${dir}/`);
          const countLabel = chalk.dim(`(${fileList.length} files)`);
          console.log(`  ${dirLabel} ${countLabel}`);
          for (const file of fileList.sort()) {
            console.log(`    └── ${chalk.magenta(file)}`);
          }
        }
      } else {
        // ── graphviz ──
        ensureGraphviz();
        const outPath = resolveOutputPath(
          repoRoot,
          "docs-structure",
          options.format,
          options.outputFile,
        );

        const graph = GraphvizGenerator.createDigraph(
          "docs_structure",
          "Documentation Structure Graph",
        );

        for (const [dir, fileList] of dirs) {
          const dirId = `dir_${dir.replace(/[^a-zA-Z0-9]/g, "_")}`;
          const label = `${dir}/\\n(${fileList.length} files)`;
          GraphvizGenerator.addNode(graph, dirId, label, "topic");

          for (const file of fileList) {
            const fileId = `${dirId}_${file.replace(/[^a-zA-Z0-9]/g, "_")}`;
            GraphvizGenerator.addNode(graph, fileId, file, "default", "note");
            GraphvizGenerator.addEdge(graph, dirId, fileId, undefined, "dependency");
          }
        }

        GraphvizGenerator.render(graph, options.format as RenderFormat, outPath);
        if (outPath) {
          output.success(`Graph saved to: ${outPath}`);
        }
      }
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
