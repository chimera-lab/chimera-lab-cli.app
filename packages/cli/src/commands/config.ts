/**
 * Config command group
 *
 * Commands: show, github
 */

import { Command } from "commander";
import chalk from "chalk";
import {
  SettingsService,
  checkBackendStatus,
  getPathResolver,
} from "@chimera-lab/services";
import { listTypedHeaders, ALL_TYPED_HEADERS } from "@chimera-lab/core";
import { listRuleNames, getRuleMetadata } from "@chimera-lab/rules";
import { output, printTable, icons } from "../utils/console.js";

export const configCommand = new Command("config").description(
  "Configuration management"
);

/**
 * config show - Show current configuration
 */
configCommand
  .command("show")
  .description("Show current configuration")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    const config: Record<string, unknown> = {
      repoPath,
      orgPath,
      env: {
        CHIMERA_LAB_CLI_ORG_PATH: process.env["CHIMERA_LAB_CLI_ORG_PATH"] ?? null,
        CHIMERA_LAB_GITHUB_BACKEND: process.env["CHIMERA_LAB_GITHUB_BACKEND"] ?? null,
        CHIMERA_LAB_CLI_GITHUB_API: process.env["CHIMERA_LAB_CLI_GITHUB_API"]
          ? "(set)"
          : null,
      },
    };

    // Load repo settings if available
    if (repoPath) {
      const settings = new SettingsService(repoPath);
      config["settings"] = settings.loadSettings();
      config["metadata"] = settings.loadMetadata();
    }

    if (options.json) {
      console.log(JSON.stringify(config, null, 2));
      return;
    }

    output.heading("Configuration");
    console.log();

    console.log(`  ${icons.bullet} Repository: ${repoPath ?? chalk.dim("(not in repo)")}`);
    console.log(`  ${icons.bullet} Organization: ${orgPath ?? chalk.dim("(not found)")}`);
    console.log();

    output.heading("Environment");
    for (const [key, value] of Object.entries(config["env"] as Record<string, string | null>)) {
      const display = value ?? chalk.dim("(not set)");
      console.log(`  ${icons.bullet} ${key}: ${display}`);
    }
  });

/**
 * config github - Show GitHub backend status
 */
configCommand
  .command("github")
  .description("Show GitHub backend status")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = (await resolver.getRepoPath()) ?? process.cwd();

    const status = await checkBackendStatus(repoPath);

    output.heading("GitHub Backend Status");
    console.log();

    console.log(
      `  ${status.cli ? icons.check : icons.cross} CLI backend (gh): ${
        status.cli ? chalk.green("available") : chalk.red("not available")
      }`
    );
    console.log(
      `  ${status.api ? icons.check : icons.cross} API backend: ${
        status.api ? chalk.green("token set") : chalk.red("not configured")
      }`
    );
    console.log();
    console.log(`  ${icons.arrow} Preferred: ${chalk.bold(status.preferred)}`);

    if (status.preferred === "none") {
      console.log();
      output.warning("No GitHub backend available. Either:");
      console.log("    1. Run: gh auth login");
      console.log("    2. Set: CHIMERA_LAB_CLI_GITHUB_API=<token>");
    }
  });

/**
 * config rules - List available validation rules
 */
configCommand
  .command("rules")
  .description("List available validation rules")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const rules = getRuleMetadata();

    if (options.json) {
      console.log(JSON.stringify(rules, null, 2));
      return;
    }

    output.heading("Validation Rules");
    console.log();

    const headers = ["Name", "Category", "Severity", "Description"];
    const rows = rules.map((r) => [
      r.name,
      r.category,
      r.defaultSeverity,
      r.description,
    ]);

    printTable(headers, rows, [20, 12, 10, 50]);
  });

/**
 * config headers - subgroup for typed headers
 */
const headersCommand = new Command("headers").description(
  "Typed headers configuration"
);

headersCommand
  .command("list")
  .description("List all typed headers")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const headers = Object.values(ALL_TYPED_HEADERS);

    if (options.json) {
      console.log(JSON.stringify(headers, null, 2));
      return;
    }

    output.heading("Typed Headers");
    console.log();

    const tableHeaders = ["Name", "Emoji", "Variable", "Description"];
    const rows = headers.map((h) => [
      h.name,
      h.emoji,
      h.variable ? "yes" : "no",
      h.description ?? "",
    ]);

    printTable(tableHeaders, rows, [25, 20, 10, 40]);
  });

configCommand.addCommand(headersCommand);

/**
 * config org - Organization configuration subgroup
 */
const orgConfigCommand = new Command("org").description(
  "Organization configuration"
);

orgConfigCommand
  .command("init")
  .description("Initialize organization configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { existsSync, writeFileSync, mkdirSync } = await import("fs");
    const { join } = await import("path");

    const configDir = join(orgPath, ".chimera-lab");
    const configFile = join(configDir, "org.json");

    if (existsSync(configFile)) {
      output.warning("Organization config already exists");
      return;
    }

    mkdirSync(configDir, { recursive: true });

    const defaultConfig = {
      name: "chimera-lab",
      version: "1.0.0",
      templates: [],
      rules: {},
    };

    writeFileSync(configFile, JSON.stringify(defaultConfig, null, 2));
    output.success(`Created ${configFile}`);
  });

orgConfigCommand
  .command("show")
  .description("Show organization configuration")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { existsSync, readFileSync } = await import("fs");
    const { join } = await import("path");

    const configFile = join(orgPath, ".chimera-lab", "org.json");

    if (!existsSync(configFile)) {
      output.warning("No organization config found. Run: cmr config org init");
      return;
    }

    const config = JSON.parse(readFileSync(configFile, "utf-8"));

    if (options.json) {
      console.log(JSON.stringify(config, null, 2));
      return;
    }

    output.heading("Organization Configuration");
    console.log();
    console.log(`  ${icons.bullet} Name: ${config.name ?? "(unknown)"}`);
    console.log(`  ${icons.bullet} Version: ${config.version ?? "(unknown)"}`);
    console.log(`  ${icons.bullet} Path: ${configFile}`);
  });

orgConfigCommand
  .command("edit")
  .description("Edit organization configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { join } = await import("path");
    const configFile = join(orgPath, ".chimera-lab", "org.json");

    const editor = process.env["EDITOR"] ?? "nano";
    const { execSync } = await import("child_process");

    try {
      execSync(`${editor} ${configFile}`, { stdio: "inherit" });
    } catch {
      output.error(`Failed to open editor: ${editor}`);
    }
  });

orgConfigCommand
  .command("validate")
  .description("Validate organization configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { existsSync, readFileSync } = await import("fs");
    const { join } = await import("path");

    const configFile = join(orgPath, ".chimera-lab", "org.json");

    if (!existsSync(configFile)) {
      output.error("No organization config found");
      process.exit(1);
    }

    try {
      JSON.parse(readFileSync(configFile, "utf-8"));
      output.success("Organization configuration is valid JSON");
    } catch (e) {
      output.error(`Invalid JSON: ${e}`);
      process.exit(1);
    }
  });

configCommand.addCommand(orgConfigCommand);

/**
 * config repo - Repository configuration subgroup
 */
const repoConfigCommand = new Command("repo").description(
  "Repository configuration"
);

repoConfigCommand
  .command("init")
  .description("Initialize repository configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const { existsSync, writeFileSync, mkdirSync } = await import("fs");
    const { join, basename } = await import("path");

    const configDir = join(repoPath, ".chimera-lab");
    const settingsFile = join(configDir, "settings.json");

    if (existsSync(settingsFile)) {
      output.warning("Repository settings already exist");
      return;
    }

    mkdirSync(configDir, { recursive: true });

    const defaultSettings = {
      name: basename(repoPath),
      template: null,
      rules: {},
    };

    writeFileSync(settingsFile, JSON.stringify(defaultSettings, null, 2));
    output.success(`Created ${settingsFile}`);
  });

repoConfigCommand
  .command("show")
  .description("Show repository configuration")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const settings = new SettingsService(repoPath);
    const config = settings.loadSettings();
    const metadata = settings.loadMetadata();

    if (options.json) {
      console.log(JSON.stringify({ settings: config, metadata }, null, 2));
      return;
    }

    output.heading("Repository Configuration");
    console.log();

    const { basename } = await import("path");
    const repoName = basename(repoPath);

    if (config || metadata) {
      console.log(`  ${icons.bullet} Name: ${repoName}`);
      console.log(`  ${icons.bullet} Template: ${config?.template ?? "(none)"}`);
      if (metadata?.description) {
        console.log(`  ${icons.bullet} Description: ${metadata.description}`);
      }
    } else {
      output.warning("No settings found. Run: cmr config repo init");
    }
  });

repoConfigCommand
  .command("edit")
  .description("Edit repository configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const { join } = await import("path");
    const settingsFile = join(repoPath, ".chimera-lab", "settings.json");

    const editor = process.env["EDITOR"] ?? "nano";
    const { execSync } = await import("child_process");

    try {
      execSync(`${editor} ${settingsFile}`, { stdio: "inherit" });
    } catch {
      output.error(`Failed to open editor: ${editor}`);
    }
  });

repoConfigCommand
  .command("validate")
  .description("Validate repository configuration")
  .action(async () => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const { existsSync, readFileSync } = await import("fs");
    const { join } = await import("path");

    const settingsFile = join(repoPath, ".chimera-lab", "settings.json");

    if (!existsSync(settingsFile)) {
      output.error("No settings file found");
      process.exit(1);
    }

    try {
      JSON.parse(readFileSync(settingsFile, "utf-8"));
      output.success("Repository configuration is valid JSON");
    } catch (e) {
      output.error(`Invalid JSON: ${e}`);
      process.exit(1);
    }
  });

configCommand.addCommand(repoConfigCommand);

// ============================================================================
// Settings subgroup - Zod-validated settings management
// ============================================================================

/**
 * config settings - Settings file management with validation
 */
const settingsCommand = new Command("settings").description(
  "Settings file management with schema validation"
);

settingsCommand
  .command("validate")
  .description("Validate settings.json against schema")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const result = service.validateSettings();

    if (options.json) {
      console.log(JSON.stringify(result, null, 2));
      process.exit(result.valid ? 0 : 1);
    }

    if (result.valid) {
      output.success("settings.json is valid");
    } else {
      output.error("settings.json validation failed:");
      console.log();
      for (const err of result.errors) {
        console.log(`  ${icons.cross} ${chalk.yellow(err.path)}: ${err.message}`);
      }
      process.exit(1);
    }
  });

settingsCommand
  .command("minimize")
  .description("Remove default/empty values from settings.json")
  .option("--dry-run", "Show changes without applying")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const current = service.loadSettings();

    if (!current) {
      output.warning("No settings.json found");
      return;
    }

    const minimized = service.minimizeSettings(current);

    if (options.dryRun) {
      output.heading("Minimized settings (dry-run)");
      console.log(JSON.stringify(minimized, null, 2));
      return;
    }

    service.saveSettings(minimized);
    output.success("Settings minimized");
  });

settingsCommand
  .command("expand")
  .description("Add all default options to settings.json")
  .option("--dry-run", "Show changes without applying")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const current = service.loadSettings() ?? {};
    const expanded = service.expandSettings(current);

    if (options.dryRun) {
      output.heading("Expanded settings (dry-run)");
      console.log(JSON.stringify(expanded, null, 2));
      return;
    }

    service.saveSettings(expanded);
    output.success("Settings expanded with defaults");
  });

settingsCommand
  .command("init")
  .description("Initialize settings.json")
  .option("-t, --template <name>", "Template reference")
  .action(async (options: { template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);

    if (service.loadSettings()) {
      output.warning("settings.json already exists");
      return;
    }

    service.initSettings({ template: options.template });
    output.success("Created settings.json");
  });

configCommand.addCommand(settingsCommand);

// ============================================================================
// Meta subgroup - Zod-validated metadata management
// ============================================================================

/**
 * config meta - Metadata file management with validation
 */
const metaCommand = new Command("meta").description(
  "Metadata file management with schema validation"
);

metaCommand
  .command("validate")
  .description("Validate meta.json against schema")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const result = service.validateMetadata();

    if (options.json) {
      console.log(JSON.stringify(result, null, 2));
      process.exit(result.valid ? 0 : 1);
    }

    if (result.valid) {
      output.success("meta.json is valid");
    } else {
      output.error("meta.json validation failed:");
      console.log();
      for (const err of result.errors) {
        console.log(`  ${icons.cross} ${chalk.yellow(err.path)}: ${err.message}`);
      }
      process.exit(1);
    }
  });

metaCommand
  .command("minimize")
  .description("Remove empty values from meta.json")
  .option("--dry-run", "Show changes without applying")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const current = service.loadMetadata();

    if (!current) {
      output.warning("No meta.json found");
      return;
    }

    const minimized = service.minimizeMetadata(current);

    if (options.dryRun) {
      output.heading("Minimized metadata (dry-run)");
      console.log(JSON.stringify(minimized, null, 2));
      return;
    }

    service.saveMetadata(minimized);
    output.success("Metadata minimized");
  });

metaCommand
  .command("expand")
  .description("Add all default options to meta.json")
  .option("--dry-run", "Show changes without applying")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const current = service.loadMetadata() ?? {};
    const expanded = service.expandMetadata(current);

    if (options.dryRun) {
      output.heading("Expanded metadata (dry-run)");
      console.log(JSON.stringify(expanded, null, 2));
      return;
    }

    service.saveMetadata(expanded);
    output.success("Metadata expanded with defaults");
  });

metaCommand
  .command("init")
  .description("Initialize meta.json")
  .option("-d, --description <text>", "Repository description")
  .option("-a, --author <name>", "Author name")
  .action(async (options: { description?: string; author?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);

    if (service.loadMetadata()) {
      output.warning("meta.json already exists");
      return;
    }

    service.initMetadata({
      description: options.description,
      authors: options.author ? [options.author] : undefined,
    });
    output.success("Created meta.json");
  });

metaCommand
  .command("show")
  .description("Show current metadata")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const metadata = service.loadMetadata();

    if (!metadata) {
      output.warning("No meta.json found. Run: cmr config meta init");
      return;
    }

    if (options.json) {
      console.log(JSON.stringify(metadata, null, 2));
      return;
    }

    output.heading("Repository Metadata");
    console.log();
    console.log(`  ${icons.bullet} Description: ${metadata.description || chalk.dim("(none)")}`);
    console.log(`  ${icons.bullet} Tags: ${metadata.tags?.join(", ") || chalk.dim("(none)")}`);
    console.log(`  ${icons.bullet} Authors: ${metadata.authors?.join(", ") || chalk.dim("(none)")}`);
    console.log(`  ${icons.bullet} Created: ${metadata.createdAt ?? chalk.dim("(unknown)")}`);
    console.log(`  ${icons.bullet} Updated: ${metadata.updatedAt ?? chalk.dim("(unknown)")}`);
  });

configCommand.addCommand(metaCommand);
