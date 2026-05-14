/**
 * Org command group
 *
 * Commands: list, tree, stats
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import {
  getOrgService,
  getPathResolver,
  ConfigService,
  OrgGitHubService,
  getOrgOwner,
  GitClient,
  PathResolver,
} from "@chimera-lab/services";
import { varsToRecord, SUFFIX_DESCRIPTIONS } from "@chimera-lab/core";
import { output, printTable, icons } from "../utils/console.js";
import { renderMarkdownTable, renderMarkdownStats } from "../utils/markdown-formatter.js";

export const orgCommand = new Command("org").description(
  "Organization and repository management"
);

/**
 * Generate GraphML output for repositories
 */
function generateGraphML(repos: Array<{ name: string; suffix?: string; level: number; path: string }>): string {
  const lines: string[] = [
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
function generateTreeOutput(repos: Array<{ name: string; suffix?: string; level: number; path: string; isTemplate?: boolean }>): void {
  if (repos.length === 0) {
    output.warning("No repositories found");
    return;
  }

  // Build parent→children map based on path prefix
  const childrenOf = new Map<string, typeof repos>();
  for (const repo of repos) {
    childrenOf.set(repo.path, []);
  }
  for (const repo of repos) {
    // Find the closest ancestor (highest level whose path is a prefix)
    let parent: (typeof repos)[number] | undefined;
    for (const candidate of repos) {
      if (candidate.path === repo.path) continue;
      if (repo.path.startsWith(candidate.path + "/")) {
        if (!parent || candidate.path.length > parent.path.length) {
          parent = candidate;
        }
      }
    }
    if (parent) {
      childrenOf.get(parent.path)!.push(repo);
    }
  }

  function printNode(repo: (typeof repos)[number], depth: number): void {
    const indent = "  ".repeat(depth);
    const icon = repo.isTemplate ? "📦" : repo.suffix === ".topic" ? "📚" : "📁";
    const suffix = repo.suffix ? chalk.dim(` (${repo.suffix})`) : "";
    process.stdout.write(`${indent}${icon} ${repo.name}${suffix}\n`);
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
  .action(
    async (options: {
      suffix?: string;
      pattern?: string;
      output?: string;
      json?: boolean;
      templates?: boolean;
    }) => {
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
          process.stdout.write(JSON.stringify(repos, null, 2) + "\n");
          break;

        case "tree":
          if (repos.length === 0) {
            output.warning("No repositories found");
            return;
          }
          output.heading(`Repositories (${repos.length})`);
          process.stdout.write("\n");
          generateTreeOutput(repos);
          break;

        case "graphml":
          process.stdout.write(generateGraphML(repos) + "\n");
          break;

        case "md": {
          if (repos.length === 0) {
            process.stdout.write("_No repositories found._" + "\n");
            return;
          }
          const headers = ["Name", "Suffix", "Level", "Path"];
          const rows = repos.map((repo) => [
            repo.name,
            repo.suffix ?? "-",
            String(repo.level),
            repo.path.replace(process.cwd() + "/", ""),
          ]);
          process.stdout.write(renderMarkdownTable(headers, rows) + "\n");
          break;
        }

        case "table":
        default: {
          if (repos.length === 0) {
            output.warning("No repositories found");
            return;
          }

          output.heading(`Repositories (${repos.length})`);
          process.stdout.write("\n");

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
      }
    }
  );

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

    const config = await service.getOrgInfo();
    output.heading(config?.name ?? "Organization");
    process.stdout.write("\n");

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
  .action(async (options: { output?: string; json?: boolean; depth?: string; path?: string }) => {
    const spinner = ora("Discovering topic repositories...").start();

    const service = getOrgService();
    const depth = options.depth !== undefined ? parseInt(options.depth, 10) : undefined;
    const rootPath = options.path && options.path !== "." ? options.path : undefined;

    const format = options.json ? "json" : (options.output ?? "table");

    if (format === "md") {
      const content = await service.getTopicBulletList({ depth, rootPath });
      spinner.stop();
      process.stdout.write(content + "\n");
      return;
    }

    const repos = rootPath
      ? await service.getReposFromPath(rootPath)
      : await service.getAllRepos();
    let topicRepos = repos.filter((r) => r.suffix === ".topic");
    if (depth !== undefined) topicRepos = topicRepos.filter((r) => r.level <= depth);

    spinner.stop();

    switch (format) {
      case "json":
        process.stdout.write(JSON.stringify(topicRepos, null, 2) + "\n");
        break;

      case "table":
      default: {
        if (topicRepos.length === 0) {
          output.warning("No topic repositories found");
          break;
        }

        output.heading(`Topic Repositories (${topicRepos.length})`);
        process.stdout.write("\n");

        const headers = ["Name", "Level", "Path"];
        const rows = topicRepos.map((repo) => [
          repo.name.replace(".topic", ""),
          String(repo.level),
          repo.path.replace(process.cwd() + "/", ""),
        ]);

        printTable(headers, rows, [40, 6, 50]);
        break;
      }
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
  .action(async (options: { output?: string; json?: boolean }) => {
    const spinner = ora("Calculating statistics...").start();

    const service = getOrgService();
    const stats = await service.getStats();

    // Read contact metadata from org settings
    const pathResolver = getPathResolver();
    const orgPath = await pathResolver.getOrgPath();
    let orgContacts: { securityEmail?: string; authorName?: string; authorEmail?: string } = {};
    if (orgPath) {
      const orgSettings = new ConfigService(orgPath);
      const meta = varsToRecord(orgSettings.loadConfig()?.vars ?? []);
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
        process.stdout.write(JSON.stringify({ ...stats, contacts: orgContacts }, null, 2) + "\n");
        break;

      case "md": {
        const entries: Record<string, string | number> = {
          "Total repositories": stats.totalRepos,
          "Templates": stats.templateCount,
        };
        for (const [suffix, count] of Object.entries(stats.bySuffix)) {
          entries[suffix] = count;
        }
        for (const [level, count] of Object.entries(stats.byLevel)) {
          entries[`Level ${level}`] = count;
        }
        if (orgContacts.securityEmail) entries["Security contact"] = orgContacts.securityEmail;
        if (orgContacts.authorName) entries["Author"] = orgContacts.authorName + (orgContacts.authorEmail ? ` <${orgContacts.authorEmail}>` : "");
        process.stdout.write(renderMarkdownStats(entries) + "\n");
        break;
      }

      case "table":
      default:
        output.heading("Organization Statistics");
        process.stdout.write("\n");

        process.stdout.write(`  ${icons.bullet} Total repositories: ${chalk.bold(stats.totalRepos)}\n`);
        process.stdout.write(`  ${icons.bullet} Templates: ${chalk.bold(stats.templateCount)}\n`);
        process.stdout.write("\n");

        // By suffix
        output.heading("By Suffix");
        for (const [suffix, count] of Object.entries(stats.bySuffix)) {
          process.stdout.write(`  ${icons.bullet} ${suffix}: ${count}\n`);
        }
        process.stdout.write("\n");

        // By level
        output.heading("By Level");
        for (const [level, count] of Object.entries(stats.byLevel)) {
          process.stdout.write(`  ${icons.bullet} Level ${level}: ${count}\n`);
        }

        // Contact info
        if (orgContacts.securityEmail || orgContacts.authorName) {
          process.stdout.write("\n");
          output.heading("Contacts");
          if (orgContacts.securityEmail) {
            process.stdout.write(`  ${icons.bullet} Security: ${chalk.cyan(orgContacts.securityEmail)}\n`);
          }
          if (orgContacts.authorName) {
            const nameWithEmail = orgContacts.authorEmail
              ? `${orgContacts.authorName} <${orgContacts.authorEmail}>`
              : orgContacts.authorName;
            process.stdout.write(`  ${icons.bullet} Author: ${nameWithEmail}\n`);
          }
        } else {
          process.stdout.write("\n");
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
  .action(
    async (options: { section?: string; output?: string }) => {
      const spinner = ora("Exporting organization data...").start();

      const service = getOrgService();
      const allRepos = await service.getAllRepos();
      const stats = await service.getStats();
      const config = await service.getOrgInfo();

      // Build project data
      const projectRepos = allRepos.filter((r) => r.suffix === ".project");
      const projects = projectRepos.map((repo) => {
        const meta = new ConfigService(repo.path).loadMetadata();
        const members = allRepos.filter(
          (r) => r.path !== repo.path && r.path.startsWith(repo.path + "/")
        );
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
      const exportData: Record<string, unknown> = {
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
      let outputData: unknown = exportData;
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
      } else {
        process.stdout.write(json + "\n");
      }
    }
  );

/**
 * org types - Show all repository-type suffixes and their purposes
 */
orgCommand
  .command("types")
  .description("Show all repository-type suffixes and their purposes")
  .action(() => {
    output.heading("Repository Types");
    process.stdout.write("\n");
    const headers = ["Suffix", "Purpose"];
    const rows = Object.entries(SUFFIX_DESCRIPTIONS).map(([suffix, purpose]) => [suffix, purpose]);
    printTable(headers, rows, [20, 80]);
  });

/**
 * org inheritance - Show template inheritance tree as a mermaid graph
 */
orgCommand
  .command("inheritance")
  .description("Show template inheritance tree as a mermaid graph")
  .action(async () => {
    const spinner = ora("Loading templates...").start();

    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    spinner.stop();

    if (templates.length === 0) {
      output.warning("No templates found");
      return;
    }

    const parentMap = new Map<string, string | null>();
    for (const tmpl of templates) {
      const meta = new ConfigService(tmpl.path).loadMetadata();
      const parent =
        meta?.repo?.template ??
        ((meta as Record<string, unknown>)?.["template"] as string | undefined);
      parentMap.set(tmpl.name, parent ?? null);
    }

    const templateNames = new Set(parentMap.keys());
    const sortedNames = [...templateNames].sort();
    const sanitize = (n: string): string => n.replace(/[.-]/g, "_");

    const lines: string[] = ["```mermaid", "graph TD"];
    for (const name of sortedNames) {
      lines.push(`  ${sanitize(name)}[${name}]`);
    }
    for (const name of sortedNames) {
      const parent = parentMap.get(name);
      if (parent && templateNames.has(parent)) {
        lines.push(`  ${sanitize(parent)} --> ${sanitize(name)}`);
      }
    }
    lines.push("```");

    process.stdout.write(lines.join("\n") + "\n");
  });

/**
 * org submodules - List all git submodules
 */
orgCommand
  .command("submodules")
  .description("List all git submodules")
  .action(async () => {
    const spinner = ora("Reading submodules...").start();

    const cwd = process.cwd();
    const git = new GitClient(cwd);
    const submodules = await git.listSubmodules();

    spinner.stop();

    if (submodules.length === 0) {
      output.warning("No submodules found");
      return;
    }

    output.heading(`Submodules (${submodules.length})`);
    process.stdout.write("\n");

    const resolver = new PathResolver();
    const headers = ["Name", "Type", "Path"];
    const rows = submodules.map((sub) => {
      const suffix = resolver.getSuffix(sub.name);
      const displayName = suffix ? sub.name.replace(suffix, "") : sub.name;
      const typeName = suffix ? suffix.replace(".", "") : "-";
      return [displayName, typeName, `${sub.path}/`];
    });

    printTable(headers, rows, [30, 12, 60]);
  });

/**
 * org popular - Top repositories by star count
 */
orgCommand
  .command("popular")
  .description("Top repositories by star count")
  .option("--count <n>", "Number of repositories to show (max 50)", "10")
  .option("--suffix <s>", "Filter by name suffix (.app, .project, etc.)")
  .action(async (options: { count: string; suffix?: string }) => {
    const count = Math.min(parseInt(options.count, 10) || 10, 50);
    const spinner = ora("Fetching popular repositories...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    let repos = await svc.getOrgRepos();
    repos = repos.filter((r) => !r.isArchived && !r.isFork);
    if (options.suffix) repos = repos.filter((r) => r.name.endsWith(options.suffix!));
    repos = repos.sort((a, b) => b.stars - a.stars).slice(0, count);

    spinner.stop();

    if (repos.length === 0) {
      output.warning("No repositories found");
      return;
    }

    output.heading(`Popular Repositories (${repos.length})`);
    process.stdout.write("\n");

    const headers = ["Repository", "Stars", "Language", "Description"];
    const rows = repos.map((r) => [
      r.name,
      `⭐ ${r.stars}`,
      r.language ?? "-",
      r.description ?? "",
    ]);

    printTable(headers, rows, [30, 10, 14, 50]);
  });

/**
 * org pinned - Pinned repositories in the GitHub organization
 */
orgCommand
  .command("pinned")
  .description("Pinned repositories in the GitHub organization")
  .action(async () => {
    const spinner = ora("Fetching pinned repositories...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const pinned = await svc.getPinnedRepos();

    spinner.stop();

    if (pinned.length === 0) {
      output.warning("No pinned repositories found (requires GITHUB_TOKEN)");
      return;
    }

    output.heading(`Pinned Repositories (${pinned.length})`);
    process.stdout.write("\n");

    const headers = ["Repository", "Stars", "Language", "Description"];
    const rows = pinned.map((r) => [
      r.name,
      `⭐ ${r.stars}`,
      r.language ?? "-",
      r.description ?? "",
    ]);

    printTable(headers, rows, [30, 10, 14, 50]);
  });

/**
 * org recent - Most recently updated repositories
 */
orgCommand
  .command("recent")
  .description("Most recently updated repositories")
  .option("--count <n>", "Number of repositories to show (max 30)", "8")
  .action(async (options: { count: string }) => {
    const count = Math.min(parseInt(options.count, 10) || 8, 30);
    const spinner = ora("Fetching recent repositories...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    let repos = await svc.getOrgRepos();
    repos = repos
      .filter((r) => !r.isArchived && !r.isFork && r.pushedAt != null)
      .sort((a, b) => (b.pushedAt ?? "").localeCompare(a.pushedAt ?? ""))
      .slice(0, count);

    spinner.stop();

    if (repos.length === 0) {
      output.warning("No repositories found");
      return;
    }

    output.heading(`Recently Updated Repositories (${repos.length})`);
    process.stdout.write("\n");

    const headers = ["Repository", "Language", "Last Push", "Description"];
    const rows = repos.map((r) => [
      r.name,
      r.language ?? "-",
      r.pushedAt ? r.pushedAt.substring(0, 10) : "-",
      r.description ?? "",
    ]);

    printTable(headers, rows, [30, 14, 12, 50]);
  });

/**
 * org releases - Most recent releases in the organization
 */
orgCommand
  .command("releases")
  .description("Most recent releases in the organization")
  .option("--count <n>", "Number of releases to show (max 20)", "5")
  .action(async (options: { count: string }) => {
    const count = Math.min(parseInt(options.count, 10) || 5, 20);
    const spinner = ora("Fetching recent releases...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const releases = await svc.getRecentReleases(owner, count);

    spinner.stop();

    if (releases.length === 0) {
      output.warning("No recent releases found");
      return;
    }

    output.heading(`Recent Releases (${releases.length})`);
    process.stdout.write("\n");

    const headers = ["Repository", "Release", "Published"];
    const rows = releases.map((r) => [
      r.repo,
      r.tagName,
      r.publishedAt ? r.publishedAt.substring(0, 10) : "-",
    ]);

    printTable(headers, rows, [30, 20, 12]);
  });

/**
 * org tools - List apps and packages available in the organization
 */
orgCommand
  .command("tools")
  .description("List apps and packages available in the organization")
  .action(async () => {
    const spinner = ora("Scanning tools...").start();

    const service = getOrgService();
    const repos = await service.getAllRepos();

    type ToolEntry = { name: string; type: string; description: string; tags: string[] };
    const tools: ToolEntry[] = [];

    for (const r of repos) {
      if (r.isTemplate) continue;
      if (r.suffix !== ".app" && r.suffix !== ".package") continue;
      const meta = new ConfigService(r.path).loadMetadata();
      const description = meta?.description?.trim();
      if (!description) continue;
      tools.push({
        name: r.name.replace(new RegExp(`\\${r.suffix}$`), ""),
        type: r.suffix.replace(".", ""),
        description,
        tags: meta?.tags ?? [],
      });
    }

    spinner.stop();

    if (tools.length === 0) {
      output.warning("No tools found (.app or .package repos with description metadata)");
      return;
    }

    tools.sort((a, b) => a.name.localeCompare(b.name));

    output.heading(`Tools (${tools.length})`);
    process.stdout.write("\n");

    const headers = ["Tool", "Type", "Tags", "Description"];
    const rows = tools.map((t) => [
      chalk.bold(t.name),
      t.type,
      t.tags.join(", "),
      t.description,
    ]);

    printTable(headers, rows, [24, 10, 20, 50]);
  });

/**
 * org contributors - Top contributors across all repositories
 */
orgCommand
  .command("contributors")
  .description("Top contributors across all repositories")
  .option("--count <n>", "Number of contributors to show (max 50)", "10")
  .action(async (options: { count: string }) => {
    const count = Math.min(parseInt(options.count, 10) || 10, 50);
    const spinner = ora("Aggregating contributors...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const contributors = await svc.getContributors(count);

    spinner.stop();

    if (contributors.length === 0) {
      process.stdout.write("_No activity data available. Set GITHUB_TOKEN to enable._" + "\n");
      return;
    }

    output.heading(`Top Contributors (${contributors.length})`);
    process.stdout.write("\n");

    const headers = ["Contributor", "Contributions", "Profile"];
    const rows = contributors.map((c) => [
      c.login,
      String(c.contributions),
      c.htmlUrl,
    ]);

    printTable(headers, rows, [24, 14, 50]);
  });

/**
 * org activity - Recent commit activity across the organization
 */
orgCommand
  .command("activity")
  .description("Recent commit activity across the organization (last 30 days)")
  .option("--count <n>", "Number of entries to show (max 50)", "8")
  .action(async (options: { count: string }) => {
    const count = Math.min(parseInt(options.count, 10) || 8, 50);
    const spinner = ora("Fetching activity...").start();

    const owner = getOrgOwner();
    const svc = new OrgGitHubService(owner);
    const activity = await svc.getRecentActivity(count);

    spinner.stop();

    if (activity.length === 0) {
      process.stdout.write("_No activity data available. Set GITHUB_TOKEN to enable._" + "\n");
      return;
    }

    output.heading(`Recent Activity (${activity.length})`);
    process.stdout.write("\n");

    const headers = ["Date", "Repository", "Commits"];
    const rows = activity.map((a) => [a.date, a.repo, String(a.commits)]);

    printTable(headers, rows, [12, 30, 10]);
  });
