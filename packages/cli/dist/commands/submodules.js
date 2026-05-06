/**
 * Submodules command group
 *
 * Manage git submodules in the repository.
 */
import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";
export const submodulesCommand = new Command("submodules").description("Manage git submodules");
/**
 * submodules list - List submodules
 */
submodulesCommand
    .command("list")
    .description("List repository submodules")
    .option("--json", "Output as JSON")
    .action(async (options) => {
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
        spinner.stop();
        if (options.json) {
            console.log(JSON.stringify(submodules, null, 2));
            return;
        }
        if (submodules.length === 0) {
            output.info("No submodules found");
            return;
        }
        output.heading(`Submodules (${submodules.length})`);
        console.log();
        for (const sub of submodules) {
            console.log(`  ${icons.bullet} ${chalk.cyan(sub.name)}`);
            console.log(`    ${chalk.dim("Path:")} ${sub.path}`);
            console.log(`    ${chalk.dim("URL:")} ${sub.url}`);
            if (sub.branch) {
                console.log(`    ${chalk.dim("Branch:")} ${sub.branch}`);
            }
            console.log();
        }
    }
    catch (error) {
        spinner.fail("Failed to list submodules");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * submodules update - Update submodules
 */
submodulesCommand
    .command("update")
    .description("Update all submodules")
    .option("--init", "Initialize submodules if needed")
    .option("--recursive", "Update submodules recursively")
    .action(async (options) => {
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
    }
    catch (error) {
        spinner.fail("Failed to update submodules");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * submodules status - Show submodule status
 */
submodulesCommand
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
        console.log();
        for (const sub of status) {
            const icon = sub.initialized
                ? sub.upToDate
                    ? icons.check
                    : icons.warning
                : icons.cross;
            const state = sub.initialized
                ? sub.upToDate
                    ? chalk.green("up to date")
                    : chalk.yellow("needs update")
                : chalk.red("not initialized");
            console.log(`  ${icon} ${chalk.cyan(sub.name)} - ${state}`);
            if (sub.commit) {
                console.log(`    ${chalk.dim(sub.commit.substring(0, 8))}`);
            }
        }
    }
    catch (error) {
        spinner.fail("Failed to check submodule status");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * submodules sync - Sync submodule URLs
 */
submodulesCommand
    .command("sync")
    .description("Sync submodule URLs from .gitmodules")
    .option("--recursive", "Sync recursively")
    .action(async (options) => {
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
    }
    catch (error) {
        spinner.fail("Failed to sync submodules");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * submodules commit - Commit submodule changes
 */
submodulesCommand
    .command("commit")
    .description("Stage and commit all submodule pointer changes")
    .option("-m, --message <message>", "Commit message", "chore: update submodules")
    .option("--dry-run", "Show what would be committed without committing")
    .action(async (options) => {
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
            }
            catch {
                return false;
            }
        });
        spinner.stop();
        if (modifiedSubmodules.length === 0) {
            output.info("No submodule changes to commit");
            return;
        }
        output.heading(`Modified Submodules (${modifiedSubmodules.length})`);
        console.log();
        for (const sub of modifiedSubmodules) {
            console.log(`  ${icons.bullet} ${sub}`);
        }
        console.log();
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
    }
    catch (error) {
        spinner.fail("Failed to commit submodule changes");
        output.error(String(error));
        process.exit(1);
    }
});
//# sourceMappingURL=submodules.js.map