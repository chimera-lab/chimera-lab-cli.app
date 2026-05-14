/**
 * Rules command group (under docs)
 *
 * Commands: list
 */

import { Command } from "commander";
import chalk from "chalk";
import { getRuleMetadata } from "@chimera-lab/rules";
import { output, printTable } from "../utils/console.js";

export const rulesCommand = new Command("rules").description(
  "Manage validation rules"
);

/**
 * rules list - List all registered rules
 */
rulesCommand
  .command("list")
  .description("List all registered validation rules")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const rules = getRuleMetadata();

    if (options.json) {
      process.stdout.write(JSON.stringify(rules, null, 2) + "\n");
      return;
    }

    if (rules.length === 0) {
      output.info("No rules registered");
      return;
    }

    output.heading(`Validation Rules (${rules.length})`);
    process.stdout.write("\n");

    printTable(
      [
        chalk.bold("Name"),
        chalk.bold("Category"),
        chalk.bold("Severity"),
        chalk.bold("Description"),
      ],
      rules.map((rule) => [
        chalk.cyan(rule.name),
        rule.category,
        rule.defaultSeverity === "error"
          ? chalk.red(rule.defaultSeverity)
          : rule.defaultSeverity === "warning"
            ? chalk.yellow(rule.defaultSeverity)
            : chalk.dim(rule.defaultSeverity),
        rule.description,
      ])
    );
  });
