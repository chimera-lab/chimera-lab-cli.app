/**
 * Knowledge command group (under docs)
 *
 * Manage knowledge base documents.
 */
import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { discoverKnowledge } from "@chimera-lab/documents";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";
export const knowledgeCommand = new Command("knowledge").description("Manage knowledge base documents");
/**
 * knowledge list - List knowledge documents
 */
knowledgeCommand
    .command("list")
    .description("List all knowledge documents")
    .option("--json", "Output as JSON")
    .action(async (options) => {
    const spinner = ora("Discovering knowledge...").start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        // Exclude submodules
        const gitClient = new GitClient(repoPath);
        const ignore = await gitClient.getSubmoduleIgnorePatterns();
        const knowledge = discoverKnowledge(repoPath, { ignore });
        spinner.stop();
        if (options.json) {
            console.log(JSON.stringify(knowledge, null, 2));
            return;
        }
        if (knowledge.length === 0) {
            output.info("No knowledge documents found");
            return;
        }
        output.heading(`Knowledge Documents (${knowledge.length})`);
        console.log();
        for (const doc of knowledge) {
            console.log(`  ${icons.bullet} ${chalk.cyan(doc.name)}`);
            if (doc.description) {
                console.log(`    ${chalk.dim(doc.description)}`);
            }
            console.log(`    ${chalk.dim("File:")} ${doc.path}`);
            console.log();
        }
    }
    catch (error) {
        spinner.fail("Failed to discover knowledge");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * knowledge show - Show knowledge document
 */
knowledgeCommand
    .command("show <name>")
    .description("Show knowledge document details")
    .action(async (name) => {
    const spinner = ora("Loading knowledge...").start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        // Exclude submodules
        const gitClient = new GitClient(repoPath);
        const ignore = await gitClient.getSubmoduleIgnorePatterns();
        const knowledge = discoverKnowledge(repoPath, { ignore });
        const doc = knowledge.find((k) => k.name.toLowerCase() === name.toLowerCase());
        spinner.stop();
        if (!doc) {
            output.error(`Knowledge document not found: ${name}`);
            process.exit(1);
        }
        output.heading(doc.name);
        console.log();
        if (doc.description) {
            console.log(`  ${chalk.dim("Description:")} ${doc.description}`);
        }
        console.log(`  ${chalk.dim("File:")} ${doc.path}`);
        if (doc.frontmatter) {
            console.log();
            console.log(`  ${chalk.dim("Frontmatter:")}`);
            for (const [key, value] of Object.entries(doc.frontmatter)) {
                console.log(`    ${key}: ${JSON.stringify(value)}`);
            }
        }
    }
    catch (error) {
        spinner.fail("Failed to load knowledge");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * knowledge validate - Validate knowledge documents
 */
knowledgeCommand
    .command("validate")
    .description("Validate knowledge documents")
    .argument("[name]", "Specific document to validate")
    .action(async (name) => {
    const spinner = ora("Validating knowledge...").start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        const gitClient = new GitClient(repoPath);
        const ignore = await gitClient.getSubmoduleIgnorePatterns();
        const knowledge = discoverKnowledge(repoPath, { ignore });
        const toValidate = name
            ? knowledge.filter((k) => k.name.toLowerCase() === name.toLowerCase())
            : knowledge;
        if (toValidate.length === 0) {
            spinner.warn(name ? `Document not found: ${name}` : "No knowledge documents found");
            return;
        }
        spinner.stop();
        let valid = 0;
        let invalid = 0;
        for (const doc of toValidate) {
            const issues = [];
            if (!doc.name) {
                issues.push("Missing name");
            }
            if (!doc.description) {
                issues.push("Missing description");
            }
            // Check naming convention
            if (!doc.path.endsWith(".knowledge.md")) {
                issues.push("Should end with .knowledge.md");
            }
            if (issues.length === 0) {
                console.log(`${icons.check} ${chalk.green(doc.name)}: valid`);
                valid++;
            }
            else {
                console.log(`${icons.cross} ${chalk.red(doc.name)}: ${issues.join(", ")}`);
                invalid++;
            }
        }
        console.log();
        output.info(`Valid: ${valid}, Invalid: ${invalid}`);
        if (invalid > 0) {
            process.exit(1);
        }
    }
    catch (error) {
        spinner.fail("Failed to validate knowledge");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * knowledge install - Install knowledge from org templates
 */
knowledgeCommand
    .command("install <name>")
    .description("Install knowledge document from organization templates")
    .option("--force", "Overwrite existing knowledge")
    .action(async (name, options) => {
    const spinner = ora(`Installing knowledge: ${name}...`).start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        const orgPath = await resolver.getOrgPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        if (!orgPath) {
            spinner.fail("Could not find organization root");
            process.exit(1);
        }
        const { existsSync, copyFileSync, mkdirSync, readdirSync } = await import("fs");
        const { join, basename } = await import("path");
        // Look for knowledge in org .github/knowledge or docs/knowledge
        const orgKnowledgeDirs = [
            join(orgPath, ".github", "knowledge"),
            join(orgPath, "docs", "knowledge"),
        ].filter(existsSync);
        if (orgKnowledgeDirs.length === 0) {
            spinner.fail("No organization knowledge directory found");
            process.exit(1);
        }
        // Find the knowledge file
        let sourceFile = null;
        for (const dir of orgKnowledgeDirs) {
            const files = readdirSync(dir);
            const match = files.find((f) => f.toLowerCase().includes(name.toLowerCase()) &&
                f.endsWith(".knowledge.md"));
            if (match) {
                sourceFile = join(dir, match);
                break;
            }
        }
        if (!sourceFile) {
            spinner.fail(`Knowledge document not found: ${name}`);
            process.exit(1);
        }
        // Ensure target directory exists
        const targetDir = join(repoPath, ".github", "knowledge");
        mkdirSync(targetDir, { recursive: true });
        const targetFile = join(targetDir, basename(sourceFile));
        if (existsSync(targetFile) && !options.force) {
            spinner.warn(`Knowledge already exists: ${basename(targetFile)}`);
            output.info("Use --force to overwrite");
            return;
        }
        copyFileSync(sourceFile, targetFile);
        spinner.succeed(`Installed knowledge: ${basename(targetFile)}`);
    }
    catch (error) {
        spinner.fail("Failed to install knowledge");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * knowledge update - Update knowledge from org templates
 */
knowledgeCommand
    .command("update <name>")
    .description("Update knowledge document from organization templates")
    .action(async (name) => {
    const spinner = ora(`Updating knowledge: ${name}...`).start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        const orgPath = await resolver.getOrgPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        if (!orgPath) {
            spinner.fail("Could not find organization root");
            process.exit(1);
        }
        const { existsSync, copyFileSync, readdirSync } = await import("fs");
        const { join, basename } = await import("path");
        // Find current knowledge file in repo
        const repoKnowledgeDir = join(repoPath, ".github", "knowledge");
        if (!existsSync(repoKnowledgeDir)) {
            spinner.fail("No knowledge directory in repository");
            process.exit(1);
        }
        const repoFiles = readdirSync(repoKnowledgeDir);
        const currentFile = repoFiles.find((f) => f.toLowerCase().includes(name.toLowerCase()) &&
            f.endsWith(".knowledge.md"));
        if (!currentFile) {
            spinner.fail(`Knowledge not found in repository: ${name}`);
            process.exit(1);
        }
        // Look for source in org
        const orgKnowledgeDirs = [
            join(orgPath, ".github", "knowledge"),
            join(orgPath, "docs", "knowledge"),
        ].filter(existsSync);
        let sourceFile = null;
        for (const dir of orgKnowledgeDirs) {
            const source = join(dir, currentFile);
            if (existsSync(source)) {
                sourceFile = source;
                break;
            }
        }
        if (!sourceFile) {
            spinner.fail(`Source not found in organization: ${currentFile}`);
            process.exit(1);
        }
        const targetFile = join(repoKnowledgeDir, currentFile);
        copyFileSync(sourceFile, targetFile);
        spinner.succeed(`Updated knowledge: ${currentFile}`);
    }
    catch (error) {
        spinner.fail("Failed to update knowledge");
        output.error(String(error));
        process.exit(1);
    }
});
//# sourceMappingURL=knowledge.js.map