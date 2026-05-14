/**
 * ls command
 *
 * List directory contents grouped by documentation status.
 */

import { Command } from "commander";
import { existsSync, readdirSync } from "node:fs";
import { basename, dirname, extname, join, resolve } from "node:path";
import chalk from "chalk";
import { GitClient } from "@chimera-lab/services";
import { output, printTable } from "../utils/console.js";

const DOC_FILENAMES = new Set([
  "README.md",
  "CHANGELOG.md",
  "LICENSE",
  "CODE_OF_CONDUCT.md",
  "CONTRIBUTING.md",
  "SECURITY.md",
  "SUPPORT.md",
]);

function isDocumentationFile(fileName: string): boolean {
  return extname(fileName).toLowerCase() === ".md" || DOC_FILENAMES.has(fileName);
}

type DocKind = "doc" | "prompt" | "knowledge" | "skill" | "agent";

function getDocKind(fileName: string): DocKind {
  if (fileName.endsWith(".prompt.md")) return "prompt";
  if (fileName.endsWith(".knowledge.md")) return "knowledge";
  if (fileName.endsWith(".skill.md")) return "skill";
  if (fileName.endsWith(".agent.md")) return "agent";
  return "doc";
}

function findGitRoot(startPath: string): string | null {
  let current = resolve(startPath);
  const root = dirname(current);

  for (;;) {
    if (existsSync(join(current, ".git"))) {
      return current;
    }

    if (current === root) {
      return null;
    }

    current = dirname(current);
  }
}

async function getDirectSubmodules(path: string): Promise<string[]> {
  const gitRoot = findGitRoot(path);
  if (!gitRoot) {
    return [];
  }

  const gitClient = new GitClient(gitRoot);
  const submodules = await gitClient.listSubmodules();
  return submodules
    .filter((submodule) => resolve(gitRoot, dirname(submodule.path)) === resolve(path))
    .map((submodule) => basename(submodule.path));
}

export const lsCommand = new Command("ls")
  .description("List directory contents grouped by documentation status")
  .argument("[path]", "Directory to list", ".")
  .option("-a, --all", "Show all files including ignored")
  .option("--json", "Output as JSON")
  .action(async (pathArg: string, options: { all?: boolean; json?: boolean }) => {
    const targetPath = resolve(process.cwd(), pathArg || ".");

    if (!existsSync(targetPath)) {
      output.error(`Path does not exist: ${targetPath}`);
      process.exit(1);
    }

    const entries = readdirSync(targetPath, { withFileTypes: true });

    const visibleEntries = options.all
      ? entries
      : entries.filter((entry) => !entry.name.startsWith("."));

    const submodules = await getDirectSubmodules(targetPath);
    const submoduleSet = new Set(submodules);

    const documented: string[] = [];
    const files: string[] = [];
    const folders: string[] = [];
    const docsByKind: Record<DocKind, string[]> = {
      doc: [],
      prompt: [],
      knowledge: [],
      skill: [],
      agent: [],
    };

    for (const entry of visibleEntries) {
      if (entry.isDirectory()) {
        if (!submoduleSet.has(entry.name)) {
          folders.push(`${entry.name}/`);
        }
        continue;
      }

      if (!entry.isFile()) {
        continue;
      }

      if (isDocumentationFile(entry.name)) {
        documented.push(entry.name);
        docsByKind[getDocKind(entry.name)].push(entry.name);
      } else {
        files.push(entry.name);
      }
    }

    documented.sort();
    files.sort();
    folders.sort();
    submodules.sort();
    for (const kind of Object.keys(docsByKind) as DocKind[]) {
      docsByKind[kind].sort();
    }

    const result = {
      path: targetPath,
      documented,
      files,
      folders,
      submodules,
      total: visibleEntries.length,
    };

    if (options.json) {
      process.stdout.write(JSON.stringify(result, null, 2) + "\n");
      return;
    }

    output.heading(`Listing: ${targetPath}`);
    output.dim(
      `Summary: ${documented.length} docs | ${files.length} files | ${folders.length} folders | ${submodules.length} submodules`
    );
    process.stdout.write("\n");

    const docsColumn = [
      ...docsByKind.doc.map((name) => `[doc] ${name}`),
      ...docsByKind.prompt.map((name) => `[prompt] ${name}`),
      ...docsByKind.knowledge.map((name) => `[knowledge] ${name}`),
      ...docsByKind.skill.map((name) => `[skill] ${name}`),
      ...docsByKind.agent.map((name) => `[agent] ${name}`),
    ];

    const filesColumn = [...files];
    const foldersColumn = [...folders];
    const submodulesColumn = submodules.map((name) => `${name}/`);

    const rowCount = Math.max(
      docsColumn.length,
      filesColumn.length,
      foldersColumn.length,
      submodulesColumn.length,
      1
    );

    const rows: string[][] = [];
    for (let i = 0; i < rowCount; i++) {
      rows.push([
        docsColumn[i] ?? "",
        filesColumn[i] ?? "",
        foldersColumn[i] ?? "",
        submodulesColumn[i] ?? "",
      ]);
    }

    printTable(
      [
        chalk.cyan("Docs"),
        chalk.magenta("Files"),
        chalk.yellow("Folders"),
        chalk.green("Submodules"),
      ],
      rows,
      [48, 28, 28, 28]
    );
  });
