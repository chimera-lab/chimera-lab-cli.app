/**
 * Skills command group (under docs)
 *
 * Manage skill documents.
 */
import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { discoverSkills } from "@chimera-lab/documents";
import { getPathResolver, GitClient } from "@chimera-lab/services";
import { output, printTable, icons } from "../utils/console.js";
export const skillsCommand = new Command("skills").description("Manage skill documents");
/**
 * skills list - List skills
 */
skillsCommand
    .command("list")
    .description("List all skill documents")
    .option("--json", "Output as JSON")
    .action(async (options) => {
    const spinner = ora("Discovering skills...").start();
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
        const skills = discoverSkills(repoPath, { ignore });
        spinner.stop();
        if (options.json) {
            console.log(JSON.stringify(skills, null, 2));
            return;
        }
        if (skills.length === 0) {
            output.info("No skills found");
            return;
        }
        output.heading(`Skills (${skills.length})`);
        console.log();
        for (const skill of skills) {
            console.log(`  ${icons.bullet} ${chalk.cyan(skill.name)}`);
            if (skill.description) {
                console.log(`    ${chalk.dim(skill.description)}`);
            }
            console.log(`    ${chalk.dim("Folder:")} ${skill.folderPath}`);
            console.log();
        }
    }
    catch (error) {
        spinner.fail("Failed to discover skills");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * skills show - Show skill details
 */
skillsCommand
    .command("show <name>")
    .description("Show skill details")
    .action(async (name) => {
    const spinner = ora("Loading skill...").start();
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
        const skills = discoverSkills(repoPath, { ignore });
        const skill = skills.find((s) => s.name.toLowerCase() === name.toLowerCase());
        spinner.stop();
        if (!skill) {
            output.error(`Skill not found: ${name}`);
            process.exit(1);
        }
        output.heading(skill.name);
        console.log();
        if (skill.description) {
            console.log(`  ${chalk.dim("Description:")} ${skill.description}`);
        }
        console.log(`  ${chalk.dim("Folder:")} ${skill.folderPath}`);
        console.log(`  ${chalk.dim("File:")} ${skill.path}`);
        if (skill.frontmatter) {
            console.log();
            console.log(`  ${chalk.dim("Frontmatter:")}`);
            for (const [key, value] of Object.entries(skill.frontmatter)) {
                console.log(`    ${key}: ${JSON.stringify(value)}`);
            }
        }
    }
    catch (error) {
        spinner.fail("Failed to load skill");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * skills create - Create a new skill
 */
skillsCommand
    .command("create <name>")
    .description("Create a new skill")
    .option("-d, --description <desc>", "Skill description")
    .action(async (name, options) => {
    const spinner = ora(`Creating skill: ${name}...`).start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        const { existsSync, mkdirSync, writeFileSync } = await import("fs");
        const { join } = await import("path");
        const skillsDir = join(repoPath, ".github", "skills", name);
        if (existsSync(skillsDir)) {
            spinner.fail(`Skill already exists: ${name}`);
            process.exit(1);
        }
        mkdirSync(skillsDir, { recursive: true });
        const skillContent = `---
name: ${name}
description: ${options.description ?? "Description of the skill"}
---

# ${name}

## Overview

Describe what this skill does.

## Usage

How to use this skill.
`;
        writeFileSync(join(skillsDir, "SKILL.md"), skillContent);
        spinner.succeed(`Created skill: ${name}`);
        console.log(`  ${chalk.dim("Path:")} ${skillsDir}`);
    }
    catch (error) {
        spinner.fail("Failed to create skill");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * skills install - Install skill from organization
 */
skillsCommand
    .command("install <name>")
    .description("Install skill from organization templates")
    .action(async (name) => {
    const spinner = ora(`Installing skill: ${name}...`).start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        const orgPath = await resolver.getOrgPath();
        if (!repoPath || !orgPath) {
            spinner.fail("Not in a valid repository");
            process.exit(1);
        }
        const { existsSync, cpSync, mkdirSync } = await import("fs");
        const { join } = await import("path");
        const orgSkillsDir = join(orgPath, ".github", "skills", name);
        if (!existsSync(orgSkillsDir)) {
            spinner.fail(`Skill not found in organization: ${name}`);
            process.exit(1);
        }
        const targetDir = join(repoPath, ".github", "skills", name);
        mkdirSync(join(repoPath, ".github", "skills"), { recursive: true });
        cpSync(orgSkillsDir, targetDir, { recursive: true });
        spinner.succeed(`Installed skill: ${name}`);
    }
    catch (error) {
        spinner.fail("Failed to install skill");
        output.error(String(error));
        process.exit(1);
    }
});
/**
 * skills validate - Validate skill documents
 */
skillsCommand
    .command("validate")
    .description("Validate skill documents")
    .argument("[name]", "Specific skill to validate")
    .action(async (name) => {
    const spinner = ora("Validating skills...").start();
    try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath) {
            spinner.fail("Not in a git repository");
            process.exit(1);
        }
        const gitClient = new GitClient(repoPath);
        const ignore = await gitClient.getSubmoduleIgnorePatterns();
        const skills = discoverSkills(repoPath, { ignore });
        const toValidate = name
            ? skills.filter((s) => s.name.toLowerCase() === name.toLowerCase())
            : skills;
        if (toValidate.length === 0) {
            spinner.warn(name ? `Skill not found: ${name}` : "No skills found");
            return;
        }
        spinner.stop();
        let valid = 0;
        let invalid = 0;
        for (const skill of toValidate) {
            const issues = [];
            if (!skill.name) {
                issues.push("Missing name");
            }
            if (!skill.description) {
                issues.push("Missing description");
            }
            // Check if SKILL.md exists
            const { existsSync } = await import("fs");
            const { join } = await import("path");
            if (!existsSync(join(skill.folderPath, "SKILL.md"))) {
                issues.push("Missing SKILL.md");
            }
            if (issues.length === 0) {
                console.log(`${icons.check} ${chalk.green(skill.name)}: valid`);
                valid++;
            }
            else {
                console.log(`${icons.cross} ${chalk.red(skill.name)}: ${issues.join(", ")}`);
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
        spinner.fail("Failed to validate skills");
        output.error(String(error));
        process.exit(1);
    }
});
//# sourceMappingURL=skills.js.map