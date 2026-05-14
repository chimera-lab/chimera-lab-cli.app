/**
 * App command group
 *
 * Commands: tech-stack
 */

import { Command } from "commander";
import {
  getPathResolver,
  inferTechStack,
} from "@chimera-lab/services";
import { output, printTable, exitWithError } from "../utils/console.js";
import { renderMarkdownTable } from "../utils/markdown-formatter.js";

export const appCommand = new Command("app").description(
  "Application repository utilities"
);

/**
 * app tech-stack - Detect tech stack from marker files
 */
appCommand
  .command("tech-stack")
  .description("Detect technology stack from marker files")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (options: { output?: string; json?: boolean }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      if (!repoPath) {
        exitWithError("Not in a git repository");
      }

      const stack = inferTechStack(repoPath);
      const format = options.json ? "json" : (options.output ?? "table");

      switch (format) {
        case "json": {
          const items = stack.map((e) => ({
            name: e.name,
            category: e.category,
            version: e.version ?? "",
          }));
          process.stdout.write(JSON.stringify({ items }, null, 2) + "\n");
          break;
        }

        case "md": {
          if (stack.length === 0) {
            process.stdout.write("_No recognizable tech stack detected._" + "\n");
            break;
          }
          const headers = ["Technology", "Category", "Version"];
          const rows = stack.map((e) => [e.name, e.category, e.version ?? "-"]);
          process.stdout.write(renderMarkdownTable(headers, rows) + "\n");
          break;
        }

        case "table":
        default: {
          if (stack.length === 0) {
            output.warning("No recognizable tech stack detected");
            return;
          }
          output.heading("Tech Stack");
          process.stdout.write("\n");
          const headers = ["Technology", "Category", "Version"];
          const rows = stack.map((e) => [e.name, e.category, e.version ?? "-"]);
          printTable(headers, rows, [25, 20, 15]);
          break;
        }
      }
    },
  );
