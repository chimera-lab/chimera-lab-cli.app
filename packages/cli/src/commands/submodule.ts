/**
 * Submodule command group
 *
 * Manage git submodules in the repository.
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import {
  getPathResolver,
  GitClient,
  ForeachExecutor,
  extractMarkdownFragment,
} from "@chimera-lab/services";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { output, icons } from "../utils/console.js";

export const submoduleCommand = new Command("submodule").description("Manage git submodules");

const TEMPLATE_SUBMODULE_PATH = ".chimera-lab/.template";

function isTemplateSubmodulePath(submodulePath: string): boolean {
  return (
    submodulePath === TEMPLATE_SUBMODULE_PATH ||
    submodulePath.endsWith(`/${TEMPLATE_SUBMODULE_PATH}`)
  );
}

/**
 * submodule list - List submodules
 */
submoduleCommand
  .command("list")
  .description("List repository submodules")
  .option("--json", "Output as JSON")
  .option("--include-template", "Include template submodule (.chimera-lab/.template)")
  .option("--fragment <spec>", "Extract a fragment from each submodule (e.g. README.md#overview)")
  .action(async (options: { json?: boolean; includeTemplate?: boolean; fragment?: string }) => {
    const spinner = ora("Loading submodules...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const git = new GitClient(repoPath);
      const submodules = await git.listSubmodules();
      const filteredSubmodules = options.includeTemplate
        ? submodules
        : submodules.filter((sub) => !isTemplateSubmodulePath(sub.path));

      // Parse fragment spec: "file.md#anchor"
      let fragmentFile: string | null = null;
      let fragmentAnchor: string | null = null;
      if (options.fragment) {
        const hashIdx = options.fragment.indexOf("#");
        if (hashIdx > 0) {
          fragmentFile = options.fragment.slice(0, hashIdx).trim();
          fragmentAnchor = options.fragment.slice(hashIdx + 1).trim();
        }
      }

      const enriched = filteredSubmodules.map((sub) => {
        // Build HTTPS link with pinned commit hash
        const httpsBase = sub.url
          ? sub.url.replace(/^git@([^:]+):(.+?)(?:\.git)?$/, "https://$1/$2").replace(/\.git$/, "")
          : "";
        const githubSlug =
          httpsBase.match(/^https?:\/\/[^/]+\/([^/]+\/[^/]+?)(?:\/.*)?$/)?.[1] ?? null;
        const httpLink = httpsBase
          ? sub.hash
            ? `${httpsBase}/tree/${sub.hash}`
            : httpsBase
          : null;

        if (!fragmentFile || !fragmentAnchor) {
          return { ...sub, http_link: httpLink, github_slug: githubSlug };
        }
        const absolutePath = resolve(repoPath, sub.path, fragmentFile);
        let description: string | null = null;
        if (existsSync(absolutePath)) {
          try {
            const content = readFileSync(absolutePath, "utf-8");
            const section = extractMarkdownFragment(content, fragmentAnchor, "content");
            if (section) {
              const stripped = section
                .replace(/<!--[\s\S]*?-->/g, "")
                .replace(/`directive:[^`]*`/g, "")
                .trim();
              description = stripped.split(/\n\n/)[0]?.trim() || null;
            }
          } catch {
            // leave description null
          }
        }
        return { ...sub, http_link: httpLink, github_slug: githubSlug, description };
      });

      spinner.stop();

      if (options.json) {
        process.stdout.write(JSON.stringify(enriched, null, 2) + "\n");
        return;
      }

      if (enriched.length === 0) {
        output.info("No submodules found");
        return;
      }

      output.heading(`Submodules (${enriched.length})`);
      process.stdout.write("\n");

      for (const sub of enriched) {
        process.stdout.write(`  ${icons.bullet} ${chalk.cyan(sub.name)}\n`);
        process.stdout.write(`    ${chalk.dim("Path:")} ${sub.path}\n`);
        process.stdout.write(`    ${chalk.dim("URL:")} ${sub.url}\n`);
        if (sub.branch) {
          process.stdout.write(`    ${chalk.dim("Branch:")} ${sub.branch}\n`);
        }
        if ("description" in sub && sub.description) {
          process.stdout.write(`    ${chalk.dim("Overview:")} ${sub.description}\n`);
        }
        process.stdout.write("\n");
      }
    } catch (error) {
      spinner.fail("Failed to list submodules");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * submodule update - Update submodules
 */
submoduleCommand
  .command("update")
  .description("Update all submodules")
  .option("--init", "Initialize submodules if needed")
  .option("--recursive", "Update submodules recursively")
  .action(async (options: { init?: boolean; recursive?: boolean }) => {
    const spinner = ora("Updating submodules...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const git = new GitClient(repoPath);
      await git.updateSubmodules(options.init, options.recursive);

      spinner.succeed("Submodules updated");
    } catch (error) {
      spinner.fail("Failed to update submodules");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * submodule status - Show submodule status
 */
submoduleCommand
  .command("status")
  .description("Show submodule status")
  .action(async () => {
    const spinner = ora("Checking submodule status...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const git = new GitClient(repoPath);
      const status = await git.submoduleStatus();

      spinner.stop();

      if (status.length === 0) {
        output.info("No submodules found");
        return;
      }

      output.heading("Submodule Status");
      process.stdout.write("\n");

      for (const sub of status) {
        const icon = sub.initialized ? (sub.upToDate ? icons.check : icons.warning) : icons.cross;
        const state = sub.initialized
          ? sub.upToDate
            ? chalk.green("up to date")
            : chalk.yellow("needs update")
          : chalk.red("not initialized");

        process.stdout.write(`  ${icon} ${chalk.cyan(sub.name)} - ${state}\n`);
        if (sub.commit) {
          process.stdout.write(`    ${chalk.dim(sub.commit.substring(0, 8))}\n`);
        }
      }
    } catch (error) {
      spinner.fail("Failed to check submodule status");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * submodule sync - Sync submodule URLs
 */
submoduleCommand
  .command("sync")
  .description("Sync submodule URLs from .gitmodules")
  .option("--recursive", "Sync recursively")
  .action(async (options: { recursive?: boolean }) => {
    const spinner = ora("Syncing submodules...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const { execSync } = await import("child_process");

      const args = ["submodule", "sync"];
      if (options.recursive) {
        args.push("--recursive");
      }

      execSync(`git ${args.join(" ")}`, {
        cwd: repoPath,
        stdio: "pipe",
      });

      spinner.succeed("Submodule URLs synced");
    } catch (error) {
      spinner.fail("Failed to sync submodules");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * submodule commit - Commit submodule changes
 */
submoduleCommand
  .command("commit")
  .description("Stage and commit all submodule pointer changes")
  .option("-m, --message <message>", "Commit message", "chore: update submodules")
  .option("--dry-run", "Show what would be committed without committing")
  .action(async (options: { message: string; dryRun?: boolean }) => {
    const spinner = ora("Checking submodule changes...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const { execSync } = await import("child_process");

      // Get list of modified submodules
      const status = execSync("git status --porcelain", {
        cwd: repoPath,
        encoding: "utf-8",
      });

      const modifiedSubmodules = status
        .split("\n")
        .filter((line) => line.trim())
        .filter((line) => line.includes(" M ") || line.startsWith("M "))
        .map((line) => line.replace(/^.{3}/, "").trim())
        .filter((path) => {
          // Check if it's a submodule by looking at .gitmodules or checking if it's a directory with .git
          try {
            const gitmodules = execSync("cat .gitmodules 2>/dev/null || true", {
              cwd: repoPath,
              encoding: "utf-8",
            });
            return gitmodules.includes(`path = ${path}`);
          } catch {
            return false;
          }
        });

      spinner.stop();

      if (modifiedSubmodules.length === 0) {
        output.info("No submodule changes to commit");
        return;
      }

      output.heading(`Modified Submodules (${modifiedSubmodules.length})`);
      process.stdout.write("\n");
      for (const sub of modifiedSubmodules) {
        process.stdout.write(`  ${icons.bullet} ${sub}\n`);
      }
      process.stdout.write("\n");

      if (options.dryRun) {
        output.info("Dry run - no changes made");
        return;
      }

      // Stage and commit
      const stageSpinner = ora("Staging submodule changes...").start();

      for (const sub of modifiedSubmodules) {
        execSync(`git add "${sub}"`, { cwd: repoPath, stdio: "pipe" });
      }

      execSync(`git commit -m "${options.message}"`, {
        cwd: repoPath,
        stdio: "pipe",
      });

      stageSpinner.succeed(`Committed ${modifiedSubmodules.length} submodule update(s)`);
    } catch (error) {
      spinner.fail("Failed to commit submodule changes");
      output.error(String(error));
      process.exit(1);
    }
  });

/**
 * submodule foreach - Execute command in each submodule
 */
submoduleCommand
  .command("foreach")
  .description("Execute a shell command in each submodule")
  .argument("<command>", "Shell command to execute")
  .option("-j, --jobs <n>", "Parallel groups (submodules within groups run sequentially)", "1")
  .option("--recursive", "Include nested submodules")
  .option(
    "--continue-on-error [code]",
    "Continue after failures (optionally only if exit code <= code)"
  )
  .option("--include-templates", "Include template submodules (.chimera-lab/.template)")
  .option("--ignore-pattern <regex>", "Ignore submodules matching regex pattern (against path)")
  .option(
    "--by-type <type>",
    "Only run in submodules of this repo type (from meta.json, falling back to name suffix), e.g. topic or app"
  )
  .option("-q, --quiet", "Suppress submodule headers")
  .action(
    async (
      command: string,
      options: {
        jobs: string;
        recursive?: boolean;
        continueOnError?: boolean | string;
        includeTemplates?: boolean;
        ignorePattern?: string;
        byType?: string;
        quiet?: boolean;
      }
    ) => {
      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          output.error("Not in a git repository");
          process.exit(1);
        }

        const executor = new ForeachExecutor(repoPath);
        const jobs = parseInt(options.jobs, 10) || 1;

        // Parse continueOnError: true if flag present without value, number if value provided
        let continueOnError: boolean | number | undefined;
        if (options.continueOnError === true || options.continueOnError === "") {
          continueOnError = true;
        } else if (typeof options.continueOnError === "string") {
          continueOnError = parseInt(options.continueOnError, 10);
          if (isNaN(continueOnError)) {
            continueOnError = true;
          }
        }

        // Check for submodules first
        const submodules = await executor.listSubmodules(
          options.recursive ?? false,
          options.includeTemplates ?? false,
          options.ignorePattern,
          options.byType
        );
        if (submodules.length === 0) {
          output.info(
            options.byType
              ? `No submodules of type "${options.byType}" found`
              : "No submodules found"
          );
          return;
        }

        // Count actual execution groups (accounts for per-parent chunking at `jobs` size)
        const groupCount = jobs > 1 ? executor.countGroups(submodules, jobs) : 1;
        const effectiveJobs = Math.min(jobs, groupCount);

        if (!options.quiet) {
          output.heading(`Executing in ${submodules.length} submodule(s)`);
          if (jobs > 1) {
            process.stdout.write(
              chalk.dim(
                `  ${groupCount} group(s), ${effectiveJobs} parallel, sequential within groups`
              ) + "\n"
            );
          }
          process.stdout.write("\n");
        }

        const startTime = Date.now();
        let completedCount = 0;
        const totalCount = submodules.length;
        const completedResults: Array<{
          path: string;
          success: boolean;
          skipped: boolean;
          exitCode: number;
          duration: number;
          elapsed: number;
          stderr: string;
        }> = [];

        // Progress bar helper
        const renderProgress = (current: number, total: number, width = 30): string => {
          const filled = Math.round((current / total) * width);
          const empty = width - filled;
          const bar = chalk.green("█".repeat(filled)) + chalk.gray("░".repeat(empty));
          const percent = Math.round((current / total) * 100);
          const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
          return `${bar} ${percent}% (${current}/${total}) ${chalk.dim(`${elapsed}s`)}`;
        };

        // Clear line helper
        const clearLine = (): void => {
          process.stdout.write("\r\x1b[K");
        };

        // Show initial progress bar for parallel execution (TTY only)
        if (jobs > 1 && !options.quiet && process.stdout.isTTY) {
          process.stdout.write(renderProgress(0, totalCount));
        }

        const result = await executor.execute(
          {
            command,
            cwd: repoPath,
            recursive: options.recursive,
            jobs,
            continueOnError,
            includeTemplates: options.includeTemplates,
            ignorePattern: options.ignorePattern,
            byType: options.byType,
            quiet: options.quiet,
          },
          (event, sub, data) => {
            if (options.quiet) return;

            switch (event) {
              case "start":
                if (jobs === 1) {
                  // Sequential: show header
                  process.stdout.write(chalk.cyan(`Entering '${sub.path}'`) + "\n");
                }
                break;
              case "stdout":
                if (jobs === 1) {
                  process.stdout.write(String(data));
                }
                break;
              case "stderr":
                if (jobs === 1) {
                  process.stderr.write(chalk.yellow(String(data)));
                }
                break;
              case "done": {
                completedCount++;
                const r = data as import("@chimera-lab/services").SubmoduleExecResult;
                const duration = r.duration / 1000;
                const elapsed = (Date.now() - startTime) / 1000;
                const timing = `${duration.toFixed(1)}s / ${elapsed.toFixed(1)}s`;

                // Store result for later display
                completedResults.push({
                  path: sub.path,
                  success: r.success,
                  skipped: r.skipped,
                  exitCode: r.exitCode,
                  duration,
                  elapsed,
                  stderr: r.stderr,
                });

                // Format result line
                const num = chalk.dim(`[${completedCount}/${totalCount}]`);
                let resultLine: string;
                if (r.skipped) {
                  resultLine = `${num} ${chalk.gray(`${icons.bullet} ${sub.path} (skipped)`)}`;
                } else if (r.success) {
                  resultLine = `${num} ${chalk.green(`${icons.check} ${sub.path}`)} ${chalk.dim(`(${timing})`)}`;
                } else {
                  resultLine = `${num} ${chalk.red(`${icons.cross} ${sub.path} (exit ${r.exitCode})`)} ${chalk.dim(`(${timing})`)}`;
                }

                if (jobs === 1) {
                  // Sequential: show result immediately
                  process.stdout.write(resultLine + "\n");
                  process.stdout.write("\n");
                } else {
                  // Parallel: clear progress bar, print result + buffered output, re-render progress bar
                  if (process.stdout.isTTY) clearLine();
                  process.stdout.write(resultLine + "\n");
                  if (!r.skipped) {
                    if (r.stdout.trim()) {
                      process.stdout.write(r.stdout.endsWith("\n") ? r.stdout : r.stdout + "\n");
                    }
                    if (r.stderr.trim()) {
                      process.stderr.write(
                        chalk.yellow(r.stderr.endsWith("\n") ? r.stderr : r.stderr + "\n")
                      );
                    }
                  }
                  if (process.stdout.isTTY)
                    process.stdout.write(renderProgress(completedCount, totalCount));
                }
                break;
              }
            }
          }
        );

        // Clear progress bar for parallel mode (TTY only)
        if (jobs > 1 && !options.quiet && process.stdout.isTTY) {
          clearLine();
          process.stdout.write(renderProgress(completedCount, totalCount) + "\n");
        }

        const totalElapsed = ((Date.now() - startTime) / 1000).toFixed(1);

        // Summary
        process.stdout.write("\n");
        if (result.failedCount === 0 && result.skippedCount === 0) {
          output.success(
            `All ${result.successCount} submodule(s) completed successfully in ${totalElapsed}s`
          );
        } else {
          const parts = [`${result.successCount}/${result.totalCount} succeeded`];
          if (result.failedCount > 0) {
            parts.push(`${result.failedCount} failed`);
          }
          if (result.skippedCount > 0) {
            parts.push(`${result.skippedCount} skipped`);
          }
          output.warning(`${parts.join(", ")} (${totalElapsed}s)`);

          // List failed repos (output already shown inline per submodule)
          const failedResults = completedResults.filter((r) => !r.success && !r.skipped);
          if (failedResults.length > 0) {
            process.stdout.write("\n");
            output.error("Failed repositories:");
            for (const f of failedResults) {
              process.stdout.write(`  ${icons.cross} ${f.path} (exit ${f.exitCode})\n`);
            }
          }
        }

        if (result.aborted) {
          output.error("Execution aborted due to error");
          process.exit(1);
        }

        if (result.failedCount > 0) {
          process.exit(1);
        }
      } catch (error) {
        output.error(String(error));
        process.exit(1);
      }
    }
  );
