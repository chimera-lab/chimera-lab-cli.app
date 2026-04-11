/**
 * ls command
 *
 * List files categorized by documentation status.
 */

import { Command } from "commander";
import { readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { globSync } from "glob";
import chalk from "chalk";
import { getPathResolver } from "@chimera-lab/services";
import { output, icons } from "../utils/console.js";
import { getIgnorePatterns } from "../utils/submodules.js";

export const lsCommand = new Command("ls")
  .description("List files by documentation status")
  .option("-a, --all", "Show all files including ignored")
  .option("--json", "Output as JSON")
  .action(async (options: { all?: boolean; json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    // Get ignore patterns including submodules
    const ignore = options.all ? [] : await getIgnorePatterns(repoPath);

    // Find all markdown files
    const mdFiles = globSync("**/*.md", {
      cwd: repoPath,
      ignore,
    });

    // Categorize files
    const documented: string[] = [];
    const undocumented: string[] = [];
    const templates: string[] = [];

    for (const file of mdFiles) {
      if (file.includes("template") || file.includes("TEMPLATE")) {
        templates.push(file);
      } else if (file.startsWith("docs/") || file.startsWith(".github/")) {
        documented.push(file);
      } else {
        undocumented.push(file);
      }
    }

    const result = {
      documented,
      undocumented,
      templates,
      total: mdFiles.length,
    };

    if (options.json) {
      console.log(JSON.stringify(result, null, 2));
      return;
    }

    output.heading(`Files (${result.total})`);
    console.log();

    if (documented.length > 0) {
      console.log(chalk.green(`Documented (${documented.length}):`));
      for (const file of documented) {
        console.log(`  ${icons.check} ${file}`);
      }
      console.log();
    }

    if (templates.length > 0) {
      console.log(chalk.blue(`Templates (${templates.length}):`));
      for (const file of templates) {
        console.log(`  ${icons.bullet} ${file}`);
      }
      console.log();
    }

    if (undocumented.length > 0) {
      console.log(chalk.yellow(`Root/Other (${undocumented.length}):`));
      for (const file of undocumented) {
        console.log(`  ${icons.bullet} ${file}`);
      }
    }
  });
