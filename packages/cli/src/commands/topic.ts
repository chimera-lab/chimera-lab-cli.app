/**
 * Topic command group
 *
 * Commands: children, index
 */

import { Command } from "commander";
import chalk from "chalk";
import {
  getOrgService,
  buildTopicTree,
  renderTopicTree,
} from "@chimera-lab/services";
import { output, printTable } from "../utils/console.js";
import { renderMarkdownTable } from "../utils/markdown-formatter.js";

export const topicCommand = new Command("topic").description(
  "Topic discovery and navigation"
);

/**
 * topic children - Tree of child topics and repositories
 */
topicCommand
  .command("children")
  .description("Show child topics and repositories as a tree")
  .option("--no-recursive", "Show only direct children (non-recursive)")
  .option("-o, --output <format>", "Output format: tree, json, md", "tree")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (options: { recursive: boolean; output?: string; json?: boolean }) => {
      const service = getOrgService();
      const allRepos = await service.getAllRepos();
      const roots = buildTopicTree(allRepos);

      const format = options.json ? "json" : (options.output ?? "tree");

      switch (format) {
        case "json": {
          if (roots.length === 0) {
            console.log(JSON.stringify({ items: [] }, null, 2));
            break;
          }
          const flattenNodes = (
            nodes: ReturnType<typeof buildTopicTree>,
            depth: number,
          ): unknown[] =>
            nodes.flatMap((n) => [
              {
                name: n.name,
                path: n.path.replace(process.cwd() + "/", ""),
                level: depth,
                url: "",
              },
              ...(options.recursive ? flattenNodes(n.children, depth + 1) : []),
            ]);
          const items = flattenNodes(roots, 0);
          console.log(JSON.stringify({ items }, null, 2));
          break;
        }

        case "md": {
          if (roots.length === 0) {
            console.log("_No sub-topics found._");
            break;
          }
          if (options.recursive) {
            console.log(renderTopicTree(roots).join("\n"));
          } else {
            console.log(roots.map((r) => `- **${r.name}**`).join("\n"));
          }
          break;
        }

        case "tree":
        default: {
          if (roots.length === 0) {
            output.warning("No sub-topics found");
            return;
          }
          output.heading("Topic Tree");
          console.log();
          if (options.recursive) {
            for (const line of renderTopicTree(roots)) {
              console.log(line);
            }
          } else {
            for (const root of roots) {
              console.log(`  ${chalk.bold(root.name)}`);
            }
          }
          break;
        }
      }
    },
  );

/**
 * topic index - Flat navigable TOC of all topics
 */
topicCommand
  .command("index")
  .description("Show navigable index of all topic repositories")
  .option("-o, --output <format>", "Output format: table, json, md", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    async (options: { output?: string; json?: boolean }) => {
      const service = getOrgService();
      const allRepos = await service.getAllRepos();
      const topics = allRepos
        .filter((r) => r.suffix === ".topic")
        .sort((a, b) => a.level - b.level || a.name.localeCompare(b.name));

      const format = options.json ? "json" : (options.output ?? "table");

      switch (format) {
        case "json": {
          const items = topics.map((r) => ({
            name: r.name.replace(/\.topic$/, ""),
            fullName: r.name,
            level: r.level,
            path: r.path.replace(process.cwd() + "/", ""),
            url: r.remoteUrl ?? "",
          }));
          console.log(JSON.stringify({ items }, null, 2));
          break;
        }

        case "md": {
          if (topics.length === 0) {
            console.log("_No topics found._");
            break;
          }
          const headers = ["Topic", "Level", "Path"];
          const rows = topics.map((r) => [
            r.name.replace(/\.topic$/, ""),
            String(r.level),
            r.path.replace(process.cwd() + "/", ""),
          ]);
          console.log(renderMarkdownTable(headers, rows));
          break;
        }

        case "table":
        default: {
          if (topics.length === 0) {
            output.warning("No topics found");
            return;
          }
          output.heading(`Topics (${topics.length})`);
          console.log();
          const headers = ["Topic", "Level", "Path"];
          const rows = topics.map((r) => [
            r.name.replace(/\.topic$/, ""),
            String(r.level),
            r.path.replace(process.cwd() + "/", ""),
          ]);
          printTable(headers, rows, [30, 10, 50]);
          break;
        }
      }
    },
  );
