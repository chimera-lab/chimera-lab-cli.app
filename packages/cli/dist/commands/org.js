/**
 * Org command group
 *
 * Commands: list, tree, stats
 */
import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, getPathResolver, SettingsService } from "@chimera-lab/services";
import { varsToRecord } from "@chimera-lab/core";
import { output, printTable, icons } from "../utils/console.js";
import { renderMarkdownTable, renderMarkdownTree, renderMarkdownStats } from "../utils/markdown-formatter.js";
export const orgCommand = new Command("org").description("Organization and repository management");
/**
 * Generate GraphML output for repositories
 */
function generateGraphML(repos) {
    const lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
        '  <key id="name" for="node" attr.name="name" attr.type="string"/>',
        '  <key id="suffix" for="node" attr.name="suffix" attr.type="string"/>',
        '  <key id="level" for="node" attr.name="level" attr.type="int"/>',
        '  <graph id="G" edgedefault="directed">',
    ];
    for (const repo of repos) {
        lines.push(`    <node id="${repo.name}">`);
        lines.push(`      <data key="name">${repo.name}</data>`);
        lines.push(`      <data key="suffix">${repo.suffix ?? ""}</data>`);
        lines.push(`      <data key="level">${repo.level}</data>`);
        lines.push(`    </node>`);
    }
    // Add edges for parent-child relationships (based on path hierarchy)
    const sortedRepos = [...repos].sort((a, b) => a.path.length - b.path.length);
    for (const repo of sortedRepos) {
        // Find parent (repo whose path is a prefix of this repo's path)
        for (const potentialParent of sortedRepos) {
            if (potentialParent.path !== repo.path &&
                repo.path.startsWith(potentialParent.path + "/") &&
                repo.level === potentialParent.level + 1) {
                lines.push(`    <edge source="${potentialParent.name}" target="${repo.name}"/>`);
                break;
            }
        }
    }
    lines.push('  </graph>');
    lines.push('</graphml>');
    return lines.join('\n');
}
/**
 * Generate tree output for repositories
 */
function generateTreeOutput(repos) {
    if (repos.length === 0) {
        output.warning("No repositories found");
        return;
    }
    // Build parent→children map based on path prefix
    const childrenOf = new Map();
    for (const repo of repos) {
        childrenOf.set(repo.path, []);
    }
    for (const repo of repos) {
        // Find the closest ancestor (highest level whose path is a prefix)
        let parent;
        for (const candidate of repos) {
            if (candidate.path === repo.path)
                continue;
            if (repo.path.startsWith(candidate.path + "/")) {
                if (!parent || candidate.path.length > parent.path.length) {
                    parent = candidate;
                }
            }
        }
        if (parent) {
            childrenOf.get(parent.path).push(repo);
        }
    }
    function printNode(repo, depth) {
        const indent = "  ".repeat(depth);
        const icon = repo.isTemplate ? "📦" : repo.suffix === ".topic" ? "📚" : "📁";
        const suffix = repo.suffix ? chalk.dim(` (${repo.suffix})`) : "";
        console.log(`${indent}${icon} ${repo.name}${suffix}`);
        const children = childrenOf.get(repo.path) ?? [];
        for (const child of children) {
            printNode(child, depth + 1);
        }
    }
    // Print roots (level 0)
    const roots = repos.filter((r) => r.level === 0);
    for (const root of roots) {
        printNode(root, 0);
    }
}
/**
 * org list - List repositories
 */
orgCommand
    .command("list")
    .description("List all repositories in organization")
    .option("-s, --suffix <suffix>", "Filter by suffix (.topic, .app, etc.)")
    .option("-p, --pattern <pattern>", "Filter by name pattern")
    .option("-o, --output <format>", "Output format: table, json, tree, graphml, md", "table")
    .option("--json", "Output as JSON (shorthand for -o json)")
    .option("-t, --templates", "Include template repositories")
    .action(async (options) => {
    const spinner = ora("Discovering repositories...").start();
    const service = getOrgService();
    let repos = await service.getAllRepos();
    // Apply filters
    if (options.suffix) {
        repos = repos.filter((r) => r.suffix === options.suffix);
    }
    if (options.pattern) {
        const regex = new RegExp(options.pattern);
        repos = repos.filter((r) => regex.test(r.name));
    }
    if (!options.templates) {
        repos = repos.filter((r) => !r.isTemplate);
    }
    spinner.stop();
    // Determine output format
    const format = options.json ? "json" : (options.output ?? "table");
    switch (format) {
        case "json":
            console.log(JSON.stringify(repos, null, 2));
            break;
        case "tree":
            if (repos.length === 0) {
                output.warning("No repositories found");
                return;
            }
            output.heading(`Repositories (${repos.length})`);
            console.log();
            generateTreeOutput(repos);
            break;
        case "graphml":
            console.log(generateGraphML(repos));
            break;
        case "md": {
            if (repos.length === 0) {
                console.log("_No repositories found._");
                return;
            }
            const headers = ["Name", "Suffix", "Level", "Path"];
            const rows = repos.map((repo) => [
                repo.name,
                repo.suffix ?? "-",
                String(repo.level),
                repo.path.replace(process.cwd() + "/", ""),
            ]);
            console.log(renderMarkdownTable(headers, rows));
            break;
        }
        case "table":
        default:
            if (repos.length === 0) {
                output.warning("No repositories found");
                return;
            }
            output.heading(`Repositories (${repos.length})`);
            console.log();
            const headers = ["Name", "Suffix", "Level", "Path"];
            const rows = repos.map((repo) => [
                repo.name,
                repo.suffix ?? "-",
                String(repo.level),
                repo.path.replace(process.cwd() + "/", ""),
            ]);
            printTable(headers, rows, [30, 12, 6, 50]);
            break;
    }
});
/**
 * org tree - Display repository tree
 */
orgCommand
    .command("tree")
    .description("Display repository hierarchy as tree")
    .action(async () => {
    const spinner = ora("Building tree...").start();
    const service = getOrgService();
    const repos = await service.getAllRepos();
    spinner.stop();
    if (repos.length === 0) {
        output.warning("No repositories found");
        return;
    }
    const config = await service.getOrgConfig();
    output.heading(config?.name ?? "Organization");
    console.log();
    generateTreeOutput(repos);
});
/**
 * org topic - List topic repositories
 */
orgCommand
    .command("topic")
    .description("List topic repositories with hierarchy")
    .option("-o, --output <format>", "Output format: table, json, md", "table")
    .option("--json", "Output as JSON (shorthand for -o json)")
    .option("--depth <n>", "Maximum nesting depth to render (0 = root topics only)")
    .option("--path <dir>", "Root directory to scan", ".")
    .action(async (options) => {
    const spinner = ora("Discovering topic repositories...").start();
    const service = getOrgService();
    const depth = options.depth !== undefined ? parseInt(options.depth, 10) : undefined;
    const rootPath = options.path && options.path !== "." ? options.path : undefined;
    const format = options.json ? "json" : (options.output ?? "table");
    if (format === "md") {
        const content = await service.getTopicBulletList({ depth, rootPath });
        spinner.stop();
        console.log(content);
        return;
    }
    const repos = rootPath
        ? await service.getReposFromPath(rootPath)
        : await service.getAllRepos();
    let topicRepos = repos.filter((r) => r.suffix === ".topic");
    if (depth !== undefined)
        topicRepos = topicRepos.filter((r) => r.level <= depth);
    spinner.stop();
    switch (format) {
        case "json":
            console.log(JSON.stringify(topicRepos, null, 2));
            break;
        case "table":
        default:
            if (topicRepos.length === 0) {
                output.warning("No topic repositories found");
                break;
            }
            output.heading(`Topic Repositories (${topicRepos.length})`);
            console.log();
            const headers = ["Name", "Level", "Path"];
            const rows = topicRepos.map((repo) => [
                repo.name.replace(".topic", ""),
                String(repo.level),
                repo.path.replace(process.cwd() + "/", ""),
            ]);
            printTable(headers, rows, [40, 6, 50]);
            break;
    }
});
/**
 * org stats - Show organization statistics
 */
orgCommand
    .command("stats")
    .description("Show organization statistics")
    .option("-o, --output <format>", "Output format: table, json, md", "table")
    .option("--json", "Output as JSON (shorthand for -o json)")
    .action(async (options) => {
    const spinner = ora("Calculating statistics...").start();
    const service = getOrgService();
    const stats = await service.getStats();
    // Read contact metadata from org settings
    const pathResolver = getPathResolver();
    const orgPath = await pathResolver.getOrgPath();
    let orgContacts = {};
    if (orgPath) {
        const orgSettings = new SettingsService(orgPath);
        const meta = varsToRecord(orgSettings.loadSettings()?.vars ?? []);
        if (Object.keys(meta).length > 0) {
            orgContacts = {
                securityEmail: typeof meta["org.contacts.email.security"] === "string" ? meta["org.contacts.email.security"] : undefined,
                authorName: typeof meta["org.author.name"] === "string" ? meta["org.author.name"] : undefined,
                authorEmail: typeof meta["org.author.email"] === "string" ? meta["org.author.email"] : undefined,
            };
        }
    }
    spinner.stop();
    const format = options.json ? "json" : (options.output ?? "table");
    switch (format) {
        case "json":
            console.log(JSON.stringify({ ...stats, contacts: orgContacts }, null, 2));
            break;
        case "md": {
            const entries = {
                "Total repositories": stats.totalRepos,
                "Templates": stats.templateCount,
            };
            for (const [suffix, count] of Object.entries(stats.bySuffix)) {
                entries[suffix] = count;
            }
            for (const [level, count] of Object.entries(stats.byLevel)) {
                entries[`Level ${level}`] = count;
            }
            if (orgContacts.securityEmail)
                entries["Security contact"] = orgContacts.securityEmail;
            if (orgContacts.authorName)
                entries["Author"] = orgContacts.authorName + (orgContacts.authorEmail ? ` <${orgContacts.authorEmail}>` : "");
            console.log(renderMarkdownStats(entries));
            break;
        }
        case "table":
        default:
            output.heading("Organization Statistics");
            console.log();
            console.log(`  ${icons.bullet} Total repositories: ${chalk.bold(stats.totalRepos)}`);
            console.log(`  ${icons.bullet} Templates: ${chalk.bold(stats.templateCount)}`);
            console.log();
            // By suffix
            output.heading("By Suffix");
            for (const [suffix, count] of Object.entries(stats.bySuffix)) {
                console.log(`  ${icons.bullet} ${suffix}: ${count}`);
            }
            console.log();
            // By level
            output.heading("By Level");
            for (const [level, count] of Object.entries(stats.byLevel)) {
                console.log(`  ${icons.bullet} Level ${level}: ${count}`);
            }
            // Contact info
            if (orgContacts.securityEmail || orgContacts.authorName) {
                console.log();
                output.heading("Contacts");
                if (orgContacts.securityEmail) {
                    console.log(`  ${icons.bullet} Security: ${chalk.cyan(orgContacts.securityEmail)}`);
                }
                if (orgContacts.authorName) {
                    const nameWithEmail = orgContacts.authorEmail
                        ? `${orgContacts.authorName} <${orgContacts.authorEmail}>`
                        : orgContacts.authorName;
                    console.log(`  ${icons.bullet} Author: ${nameWithEmail}`);
                }
            }
            else {
                console.log();
                output.warning(`No contact info configured. Run: cmr config org set-contact`);
            }
            break;
    }
});
/**
 * org export - Export full organization snapshot as JSON
 */
orgCommand
    .command("export")
    .description("Export full organization snapshot as JSON")
    .option("-s, --section <name>", "Export specific section only (repos, projects, topics, stats)")
    .option("-o, --output <file>", "Write to file instead of stdout")
    .action(async (options) => {
    const spinner = ora("Exporting organization data...").start();
    const service = getOrgService();
    const allRepos = await service.getAllRepos();
    const stats = await service.getStats();
    const config = await service.getOrgConfig();
    // Build project data
    const projectRepos = allRepos.filter((r) => r.suffix === ".project");
    const projects = projectRepos.map((repo) => {
        const meta = new SettingsService(repo.path).loadMetadata();
        const members = allRepos.filter((r) => r.path !== repo.path && r.path.startsWith(repo.path + "/"));
        return {
            name: repo.name.replace(/\.project$/, ""),
            description: meta?.description ?? null,
            tags: meta?.tags ?? [],
            path: repo.path.replace(process.cwd() + "/", ""),
            members: members.map((m) => m.name),
        };
    });
    // Build topic data
    const topicRepos = allRepos.filter((r) => r.suffix === ".topic");
    const topics = topicRepos.map((repo) => ({
        name: repo.name.replace(".topic", ""),
        level: repo.level,
        path: repo.path.replace(process.cwd() + "/", ""),
    }));
    // Build full export
    const exportData = {
        org: config,
        repos: allRepos.map((r) => ({
            ...r,
            path: r.path.replace(process.cwd() + "/", ""),
        })),
        projects,
        topics,
        stats,
        exportedAt: new Date().toISOString(),
    };
    spinner.stop();
    // Section filter
    let outputData = exportData;
    if (options.section) {
        const section = exportData[options.section];
        if (section === undefined) {
            output.error(`Unknown section: ${options.section}. Available: ${Object.keys(exportData).join(", ")}`);
            process.exit(1);
        }
        outputData = section;
    }
    const json = JSON.stringify(outputData, null, 2);
    // Output
    if (options.output) {
        const { writeFileSync } = await import("node:fs");
        const { resolve } = await import("node:path");
        writeFileSync(resolve(process.cwd(), options.output), json);
        output.success(`Exported to ${options.output}`);
    }
    else {
        console.log(json);
    }
});
//# sourceMappingURL=org.js.map