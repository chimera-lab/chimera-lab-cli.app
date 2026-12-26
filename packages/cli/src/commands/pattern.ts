/**
 * Pattern classification command group
 *
 * Commands: classify, validate, apply, commit
 */

import { resolve } from "node:path";
import { Command } from "commander";
import inquirer from "inquirer";
import {
  applyMigrationStub,
  classifyDirectory,
  commitMigrationStub,
  previewMigration,
  validateDirectory,
} from "@chimera-lab/services";
import { output, printTable } from "../utils/console.js";

function isInteractive(nonInteractive?: boolean): boolean {
  return !nonInteractive && Boolean(process.stdin.isTTY && process.stdout.isTTY);
}

export const patternCommand = new Command("pattern").description(
  "Topic classification and migration commands"
);

/**
 * pattern classify [path] - Classify topic folders under path
 */
patternCommand
  .command("classify [path]")
  .description("Classify topic folders using config.json classification cascade")
  .option("--scheme <id>", "Override classification scheme ID (exact match, no scheme aliases)")
  .option("-o, --output <format>", "Output format: table, json", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .option("--non-interactive", "Disable interactive prompts (mark missing codes unverified)")
  .action(
    async (
      targetArg: string | undefined,
      options: { scheme?: string; output?: string; json?: boolean; nonInteractive?: boolean }
    ) => {
      const targetPath = resolve(targetArg ?? process.cwd());
      const interactive = isInteractive(options.nonInteractive);
      const codeOverrides: Record<string, string> = {};

      let report = classifyDirectory(targetPath, {
        schemeOverride: options.scheme,
        isTTY: interactive,
      });

      if (interactive) {
        let updated = false;
        for (const entry of report.entries) {
          if (entry.result.needsCodePrompt) {
            const answer = await inquirer.prompt<{ code: string }>([
              {
                type: "input",
                name: "code",
                message: `Enter code for "${entry.relativePath}" (scheme "${entry.effective.schemeId}", blank to leave unverified):`,
              },
            ]);
            const code = answer.code.trim();
            if (code.length > 0) {
              codeOverrides[entry.path] = code;
              updated = true;
            }
          }
          if (entry.result.needsGitPrompt) {
            await inquirer.prompt<{ acknowledge: boolean }>([
              {
                type: "confirm",
                name: "acknowledge",
                default: true,
                message: `Directory "${entry.relativePath}" has no .git directory (uninitialized submodule). Keep marked as unverified?`,
              },
            ]);
          }
        }
        if (updated) {
          report = classifyDirectory(targetPath, {
            schemeOverride: options.scheme,
            isTTY: interactive,
            codeOverrides,
          });
        }
      }

      const hasConfigError = report.configIssues.some((i) => i.severity === "error");
      const format = options.json ? "json" : (options.output ?? "table");
      if (format === "json") {
        process.stdout.write(JSON.stringify(report, null, 2) + "\n");
        if (hasConfigError) {
          process.exitCode = 1;
        }
        return;
      }

      output.heading(
        `Classification (${report.rootEffective.schemeId}) — ${report.summary.total} topic(s)`
      );
      process.stdout.write("\n");

      if (report.configIssues.length > 0) {
        const issueHeaders = ["Severity", "Code", "Path", "Message"];
        const issueRows = report.configIssues.map((issue) => [
          issue.severity,
          issue.code,
          issue.path ?? "-",
          issue.message,
        ]);
        printTable(issueHeaders, issueRows, [10, 20, 30, 52]);
        process.stdout.write("\n");
        if (hasConfigError) {
          process.exitCode = 1;
        }
      }

      if (report.entries.length === 0) {
        if (report.configIssues.length === 0) {
          output.warning("No topic folders found");
        }
        return;
      }

      const headers = ["Path", "Scheme", "Code", "Node", "Status", "Git"];
      const rows = report.entries.map((entry) => [
        entry.relativePath,
        entry.effective.schemeId,
        entry.result.effectiveCode ?? "-",
        entry.result.matchedNode?.id ?? "-",
        entry.result.status,
        entry.gitInitialized ? "init" : "missing",
      ]);
      printTable(headers, rows, [32, 14, 10, 24, 12, 8]);
    }
  );

/**
 * pattern validate [path] - Validate classification config and topic folders
 */
patternCommand
  .command("validate [path]")
  .description("Validate classification configuration, cascade collisions, and topic folders")
  .option("--scheme <id>", "Override classification scheme ID (exact match, no scheme aliases)")
  .option("-o, --output <format>", "Output format: table, json", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .option("--non-interactive", "Disable interactive prompts (mark missing codes unverified)")
  .action(
    async (
      targetArg: string | undefined,
      options: { scheme?: string; output?: string; json?: boolean; nonInteractive?: boolean }
    ) => {
      const targetPath = resolve(targetArg ?? process.cwd());
      const interactive = isInteractive(options.nonInteractive);
      const report = validateDirectory(targetPath, {
        schemeOverride: options.scheme,
        isTTY: interactive,
      });

      const format = options.json ? "json" : (options.output ?? "table");
      if (format === "json") {
        process.stdout.write(JSON.stringify(report, null, 2) + "\n");
      } else {
        output.heading(
          `Classification Validation (${report.rootEffective.schemeId}) — ${report.isValid ? "PASS" : "FAIL"}`
        );
        process.stdout.write("\n");
        if (report.issues.length === 0) {
          output.success("No classification issues found");
        } else {
          const headers = ["Severity", "Code", "Path", "Message"];
          const rows = report.issues.map((issue) => [
            issue.severity,
            issue.code,
            issue.path ?? "-",
            issue.message,
          ]);
          printTable(headers, rows, [10, 24, 24, 52]);
        }
      }

      if (!report.isValid) {
        process.exitCode = 1;
      }
    }
  );

/**
 * pattern preview [path] --to <scheme> - Read-only migration preview via the chimera-lab pivot
 */
patternCommand
  .command("preview [path]")
  .description(
    "Preview migrating topic folders to a destination scheme via the chimera-lab pivot (read-only)"
  )
  .requiredOption(
    "--to <scheme>",
    "Destination scheme ID (built-in or defined under classification.schemes)"
  )
  .option("-o, --output <format>", "Output format: table, json", "table")
  .option("--json", "Output as JSON (shorthand for -o json)")
  .action(
    (targetArg: string | undefined, options: { to: string; output?: string; json?: boolean }) => {
      const targetPath = resolve(targetArg ?? process.cwd());
      const report = previewMigration(targetPath, options.to);

      const hasError = report.issues.some((i) => i.severity === "error");
      const format = options.json ? "json" : (options.output ?? "table");
      if (format === "json") {
        process.stdout.write(JSON.stringify(report, null, 2) + "\n");
        if (hasError) {
          process.exitCode = 1;
        }
        return;
      }

      output.heading(
        `Migration Preview (→ ${report.targetScheme}) — ${report.entries.length} topic(s)`
      );
      process.stdout.write("\n");

      if (report.issues.length > 0) {
        const issueHeaders = ["Severity", "Code", "Path", "Message"];
        const issueRows = report.issues.map((issue) => [
          issue.severity,
          issue.code,
          issue.path ?? "-",
          issue.message,
        ]);
        printTable(issueHeaders, issueRows, [10, 24, 30, 52]);
        process.stdout.write("\n");
      }

      if (report.entries.length === 0) {
        if (report.issues.length === 0) {
          output.warning("No topic folders found");
        }
      } else {
        const headers = ["Path", "From", "Canonical", "To", "Status"];
        const rows = report.entries.map((entry) => [
          entry.relativePath,
          entry.sourceScheme,
          entry.transition.canonicalNodeIds.join(", ") || "-",
          entry.transition.targetNodeIds.join(", ") || "-",
          entry.transition.status,
        ]);
        printTable(headers, rows, [32, 14, 24, 24, 12]);
      }

      if (hasError) {
        process.exitCode = 1;
      }
    }
  );

/**
 * pattern apply - Phase 1 stub
 */
patternCommand
  .command("apply")
  .description("Apply classification migration plan (stub)")
  .action(() => {
    const result = applyMigrationStub();
    process.stdout.write(`${result.message}\n`);
  });

/**
 * pattern commit - Phase 1 stub
 */
patternCommand
  .command("commit")
  .description("Commit classification migration changes (stub)")
  .action(() => {
    const result = commitMigrationStub();
    process.stdout.write(`${result.message}\n`);
  });
