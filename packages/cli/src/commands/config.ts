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
  getConfigResolver,
  ConfigMigrationService,
} from "@chimera-lab/services";
import {
  listTypedHeaders,
  ALL_TYPED_HEADERS,
  RepoSettingsSchema,
  RepoMetadataSchema,
  type RepoSettings,
  type RepoMetadata,
  renderEmojiText,
} from "@chimera-lab/core";
import { listRuleNames, getRuleMetadata } from "@chimera-lab/rules";
import { output, printTable, icons } from "../utils/console.js";

export const configCommand = new Command("config").description(
  "Configuration management"
);

interface ShowConfig {
  repoPath: string | null;
  orgPath: string | null;
  env: Record<string, string | null>;
  settings?: RepoSettings | null;
  metadata?: RepoMetadata | null;
  effective?: {
    template?: string;
    validation?: RepoSettings["validation"];
    metadata?: RepoMetadata;
  };
  trace?: {
    template: string;
    validation: string;
    validationRuleConfig: string;
    validationDisabledRules: string;
    metadata: string;
  };
}

/**
 * config show - Show current configuration
 */
configCommand
  .command("show")
  .description("Show current configuration")
  .option("--json", "Output as JSON")
  .option("--effective", "Show effective merged configuration")
  .option("--trace", "Show field source trace for effective configuration")
  .option("--template <template>", "Override template for effective config preview")
  .action(async (options: { json?: boolean; effective?: boolean; trace?: boolean; template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    const orgPath = await resolver.getOrgPath();

    const config: ShowConfig = {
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

    if (options.effective || options.trace || options.template) {
      const configResolver = getConfigResolver();
      const resolved = await configResolver.resolve({ template: options.template });
      config["effective"] = resolved.effective;
      if (options.trace) {
        config["trace"] = resolved.trace;
      }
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
    for (const [key, value] of Object.entries(config.env)) {
      const display = value ?? chalk.dim("(not set)");
      console.log(`  ${icons.bullet} ${key}: ${display}`);
    }

    if (options.effective || options.trace || options.template) {
      console.log();
      output.heading("Effective Configuration");
      const effective = config.effective;
      console.log(`  ${icons.bullet} Template: ${String(effective?.template ?? "(none)")}`);
      console.log(
        `  ${icons.bullet} Validation: ${
          effective?.validation ? chalk.green("configured") : chalk.dim("(none)")
        }`
      );
      console.log(
        `  ${icons.bullet} Metadata: ${
          effective?.metadata ? chalk.green("configured") : chalk.dim("(none)")
        }`
      );

      if (options.trace) {
        console.log();
        output.heading("Configuration Trace");
        const trace = config.trace;
        console.log(`  ${icons.bullet} template: ${trace?.template ?? "default"}`);
        console.log(`  ${icons.bullet} validation: ${trace?.validation ?? "default"}`);
        console.log(
          `  ${icons.bullet} validation.ruleConfig: ${trace?.validationRuleConfig ?? "default"}`
        );
        console.log(
          `  ${icons.bullet} validation.disabledRules: ${trace?.validationDisabledRules ?? "default"}`
        );
        console.log(`  ${icons.bullet} metadata: ${trace?.metadata ?? "default"}`);
      }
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
      renderEmojiText(h.emoji, "emoji"),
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

function buildSettingsFromEffective(
  effective: { template?: string; validation?: RepoSettings["validation"]; metadata?: RepoMetadata }
): RepoSettings {
  const metadata = effective.metadata
    ? Object.entries(effective.metadata).reduce<Record<string, unknown>>(
        (acc, [key, value]) => {
          if (value !== undefined) {
            acc[key] = value;
          }
          return acc;
        },
        {}
      )
    : undefined;

  const parsed = RepoSettingsSchema.safeParse({
    ...(effective.template ? { template: effective.template } : {}),
    ...(effective.validation ? { validation: effective.validation } : {}),
    ...(metadata ? { metadata } : {}),
  });

  return parsed.success ? parsed.data : {};
}

function formatValidationFromIssues(
  issues: Array<{ path: string; message: string }>
): { valid: boolean; errors: Array<{ path: string; message: string }> } {
  return {
    valid: issues.length === 0,
    errors: issues,
  };
}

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
    };

    writeFileSync(settingsFile, JSON.stringify(defaultSettings, null, 2));
    output.success(`Created ${settingsFile}`);
  });

repoConfigCommand
  .command("show")
  .description("Show repository configuration")
  .option("--json", "Output as JSON")
  .option("--effective", "Show effective merged configuration")
  .option("--trace", "Show field source trace for effective configuration")
  .option("--template <template>", "Override template for effective config preview")
  .action(async (options: { json?: boolean; effective?: boolean; trace?: boolean; template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const settings = new SettingsService(repoPath);
    const config = settings.loadSettings();
    const metadata = settings.loadMetadata();
    const shouldResolveEffective = options.effective || options.trace || options.template;
    const resolved = shouldResolveEffective
      ? await getConfigResolver().resolve({ template: options.template })
      : null;

    if (options.json) {
      console.log(
        JSON.stringify(
          {
            settings: config,
            metadata,
            ...(resolved ? { effective: resolved.effective } : {}),
            ...(options.trace && resolved ? { trace: resolved.trace } : {}),
          },
          null,
          2
        )
      );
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

      if (resolved) {
        console.log();
        output.heading("Effective Configuration");
        const effective = resolved.effective;
        console.log(`  ${icons.bullet} Template: ${String(effective.template ?? "(none)")}`);
        console.log(
          `  ${icons.bullet} Validation: ${
            effective.validation ? chalk.green("configured") : chalk.dim("(none)")
          }`
        );
        console.log(
          `  ${icons.bullet} Metadata: ${
            effective.metadata ? chalk.green("configured") : chalk.dim("(none)")
          }`
        );

        if (options.trace) {
          console.log();
          output.heading("Configuration Trace");
          console.log(`  ${icons.bullet} template: ${resolved.trace.template}`);
          console.log(`  ${icons.bullet} validation: ${resolved.trace.validation}`);
          console.log(
            `  ${icons.bullet} validation.ruleConfig: ${resolved.trace.validationRuleConfig}`
          );
          console.log(
            `  ${icons.bullet} validation.disabledRules: ${resolved.trace.validationDisabledRules}`
          );
          console.log(`  ${icons.bullet} metadata: ${resolved.trace.metadata}`);
        }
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
  .description("Validate repository configuration against schemas")
  .option("--json", "Output as JSON")
  .option("--effective", "Also validate effective merged configuration")
  .option("--trace", "Show field source trace when validating effective config")
  .option("--template <template>", "Override template for effective validation preview")
  .action(async (options: { json?: boolean; effective?: boolean; trace?: boolean; template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const settings = new SettingsService(repoPath);
    const validation = settings.validate();

    let effectiveValidation:
      | {
          settings: { valid: boolean; errors: Array<{ path: string; message: string }> };
          metadata: { valid: boolean; errors: Array<{ path: string; message: string }> };
        }
      | null = null;
    let trace: Record<string, string> | null = null;

    if (options.effective || options.trace || options.template) {
      const resolved = await getConfigResolver().resolve({ template: options.template });
      const effectiveSettingsInput = buildSettingsFromEffective(resolved.effective);
      const effectiveMetadataInput = resolved.effective.metadata ?? {};

      const parsedSettings = RepoSettingsSchema.safeParse(effectiveSettingsInput);
      const parsedMetadata = RepoMetadataSchema.safeParse(effectiveMetadataInput);

      effectiveValidation = {
        settings: parsedSettings.success
          ? { valid: true, errors: [] }
          : formatValidationFromIssues(
              parsedSettings.error.issues.map((issue) => ({
                path: issue.path.join("."),
                message: issue.message,
              }))
            ),
        metadata: parsedMetadata.success
          ? { valid: true, errors: [] }
          : formatValidationFromIssues(
              parsedMetadata.error.issues.map((issue) => ({
                path: issue.path.join("."),
                message: issue.message,
              }))
            ),
      };

      if (options.trace) {
        trace = {
          template: resolved.trace.template,
          validation: resolved.trace.validation,
          validationRuleConfig: resolved.trace.validationRuleConfig,
          validationDisabledRules: resolved.trace.validationDisabledRules,
          metadata: resolved.trace.metadata,
        };
      }
    }

    if (options.json) {
      console.log(
        JSON.stringify(
          {
            ...validation,
            ...(effectiveValidation ? { effective: effectiveValidation } : {}),
            ...(trace ? { trace } : {}),
          },
          null,
          2
        )
      );
      const baseValid = validation.settings.valid && validation.metadata.valid;
      const effectiveValid =
        !effectiveValidation ||
        (effectiveValidation.settings.valid && effectiveValidation.metadata.valid);
      process.exit(baseValid && effectiveValid ? 0 : 1);
    }

    output.heading("Validation Results");
    console.log();

    // Settings validation
    console.log(`  ${icons.bullet} settings.json:`);
    if (validation.settings.valid) {
      console.log(`    ${icons.check} ${chalk.green("Valid")}`);
    } else {
      console.log(`    ${icons.cross} ${chalk.red("Invalid")}`);
      for (const err of validation.settings.errors) {
        const path = err.path ? `[${err.path}] ` : "";
        console.log(`      ${chalk.red("-")} ${path}${err.message}`);
      }
    }

    // Metadata validation
    console.log(`  ${icons.bullet} meta.json:`);
    if (validation.metadata.valid) {
      console.log(`    ${icons.check} ${chalk.green("Valid")}`);
    } else {
      console.log(`    ${icons.cross} ${chalk.red("Invalid")}`);
      for (const err of validation.metadata.errors) {
        const path = err.path ? `[${err.path}] ` : "";
        console.log(`      ${chalk.red("-")} ${path}${err.message}`);
      }
    }

    if (effectiveValidation) {
      console.log();
      output.heading("Effective Validation Results");

      console.log(`  ${icons.bullet} effective settings:`);
      if (effectiveValidation.settings.valid) {
        console.log(`    ${icons.check} ${chalk.green("Valid")}`);
      } else {
        console.log(`    ${icons.cross} ${chalk.red("Invalid")}`);
        for (const err of effectiveValidation.settings.errors) {
          const path = err.path ? `[${err.path}] ` : "";
          console.log(`      ${chalk.red("-")} ${path}${err.message}`);
        }
      }

      console.log(`  ${icons.bullet} effective metadata:`);
      if (effectiveValidation.metadata.valid) {
        console.log(`    ${icons.check} ${chalk.green("Valid")}`);
      } else {
        console.log(`    ${icons.cross} ${chalk.red("Invalid")}`);
        for (const err of effectiveValidation.metadata.errors) {
          const path = err.path ? `[${err.path}] ` : "";
          console.log(`      ${chalk.red("-")} ${path}${err.message}`);
        }
      }

      if (trace) {
        console.log();
        output.heading("Configuration Trace");
        console.log(`  ${icons.bullet} template: ${trace["template"]}`);
        console.log(`  ${icons.bullet} validation: ${trace["validation"]}`);
        console.log(`  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}`);
        console.log(
          `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}`
        );
        console.log(`  ${icons.bullet} metadata: ${trace["metadata"]}`);
      }
    }

    const baseValid = validation.settings.valid && validation.metadata.valid;
    const effectiveValid =
      !effectiveValidation ||
      (effectiveValidation.settings.valid && effectiveValidation.metadata.valid);

    if (!baseValid || !effectiveValid) {
      process.exit(1);
    }
  });

repoConfigCommand
  .command("expand")
  .description("Expand settings/metadata with all default values")
  .option("--settings", "Expand settings.json only")
  .option("--metadata", "Expand meta.json only")
  .option("--dry-run", "Show expanded content without saving")
  .option("--effective", "Use effective merged config as expansion input")
  .option("--trace", "Show field source trace when using --effective")
  .option("--template <template>", "Override template for effective expansion preview")
  .action(async (options: { settings?: boolean; metadata?: boolean; dryRun?: boolean; effective?: boolean; trace?: boolean; template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const expandBoth = !options.settings && !options.metadata;

    let effectiveBaseSettings: RepoSettings | undefined;
    let effectiveBaseMetadata: RepoMetadata | undefined;
    let trace: Record<string, string> | null = null;

    if (options.effective) {
      const resolved = await getConfigResolver().resolve({ template: options.template });
      effectiveBaseSettings = buildSettingsFromEffective(resolved.effective);
      effectiveBaseMetadata = resolved.effective.metadata ?? {};
      if (options.trace) {
        trace = {
          template: resolved.trace.template,
          validation: resolved.trace.validation,
          validationRuleConfig: resolved.trace.validationRuleConfig,
          validationDisabledRules: resolved.trace.validationDisabledRules,
          metadata: resolved.trace.metadata,
        };
      }
    }

    if (options.settings || expandBoth) {
      const base = effectiveBaseSettings ?? service.loadSettings() ?? {};
      const expanded = RepoSettingsSchema.parse({
        ...(base.template ? { template: base.template } : {}),
        validation: {
          disabledRules: base.validation?.disabledRules ?? [],
          ruleConfig: base.validation?.ruleConfig ?? {},
        },
        metadata: base.metadata ?? {},
      });
      if (options.dryRun) {
        console.log(chalk.dim("# settings.json (expanded)"));
        console.log(JSON.stringify(expanded, null, 2));
      } else {
        service.saveSettings(expanded);
        output.success("Expanded settings.json");
      }
    }

    if (options.metadata || expandBoth) {
      const base = effectiveBaseMetadata ?? service.loadMetadata() ?? {};
      const expanded = RepoMetadataSchema.parse({
        description: base.description ?? "",
        tags: base.tags ?? [],
        authors: base.authors ?? [],
        createdAt: base.createdAt ?? new Date().toISOString(),
        updatedAt: base.updatedAt ?? new Date().toISOString(),
      });
      if (options.dryRun) {
        console.log(chalk.dim("# meta.json (expanded)"));
        console.log(JSON.stringify(expanded, null, 2));
      } else {
        service.saveMetadata(expanded);
        output.success("Expanded meta.json");
      }
    }

    if (trace) {
      console.log();
      output.heading("Configuration Trace");
      console.log(`  ${icons.bullet} template: ${trace["template"]}`);
      console.log(`  ${icons.bullet} validation: ${trace["validation"]}`);
      console.log(`  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}`);
      console.log(
        `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}`
      );
      console.log(`  ${icons.bullet} metadata: ${trace["metadata"]}`);
    }
  });

repoConfigCommand
  .command("minimize")
  .description("Remove empty/default values from settings/metadata")
  .option("--settings", "Minimize settings.json only")
  .option("--metadata", "Minimize meta.json only")
  .option("--dry-run", "Show minimized content without saving")
  .option("--effective", "Use effective merged config as minimization input")
  .option("--trace", "Show field source trace when using --effective")
  .option("--template <template>", "Override template for effective minimization preview")
  .action(async (options: { settings?: boolean; metadata?: boolean; dryRun?: boolean; effective?: boolean; trace?: boolean; template?: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new SettingsService(repoPath);
    const minimizeBoth = !options.settings && !options.metadata;

    let effectiveBaseSettings: RepoSettings | undefined;
    let effectiveBaseMetadata: RepoMetadata | undefined;
    let trace: Record<string, string> | null = null;

    if (options.effective) {
      const resolved = await getConfigResolver().resolve({ template: options.template });
      effectiveBaseSettings = buildSettingsFromEffective(resolved.effective);
      effectiveBaseMetadata = resolved.effective.metadata ?? {};
      if (options.trace) {
        trace = {
          template: resolved.trace.template,
          validation: resolved.trace.validation,
          validationRuleConfig: resolved.trace.validationRuleConfig,
          validationDisabledRules: resolved.trace.validationDisabledRules,
          metadata: resolved.trace.metadata,
        };
      }
    }

    if (options.settings || minimizeBoth) {
      const current = effectiveBaseSettings ?? service.loadSettings();
      if (current) {
        const minimized = service.minimizeSettings(current);
        if (options.dryRun) {
          console.log(chalk.dim("# settings.json (minimized)"));
          console.log(JSON.stringify(minimized, null, 2));
        } else {
          service.saveSettings(minimized);
          output.success("Minimized settings.json");
        }
      } else {
        output.warning("No settings.json found");
      }
    }

    if (options.metadata || minimizeBoth) {
      const current = effectiveBaseMetadata ?? service.loadMetadata();
      if (current) {
        const minimized = service.minimizeMetadata(current);
        if (options.dryRun) {
          console.log(chalk.dim("# meta.json (minimized)"));
          console.log(JSON.stringify(minimized, null, 2));
        } else {
          service.saveMetadata(minimized);
          output.success("Minimized meta.json");
        }
      } else {
        output.warning("No meta.json found");
      }
    }

    if (trace) {
      console.log();
      output.heading("Configuration Trace");
      console.log(`  ${icons.bullet} template: ${trace["template"]}`);
      console.log(`  ${icons.bullet} validation: ${trace["validation"]}`);
      console.log(`  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}`);
      console.log(
        `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}`
      );
      console.log(`  ${icons.bullet} metadata: ${trace["metadata"]}`);
    }
  });

repoConfigCommand
  .command("migrate")
  .description("Migrate repository settings/meta to current schema versions")
  .option("--apply", "Apply migration changes (default is dry-run)")
  .option("--json", "Output migration report as JSON")
  .option("--backup-suffix <suffix>", "Backup suffix for apply mode", ".bak")
  .action(
    async (options: { apply?: boolean; json?: boolean; backupSuffix?: string }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const migration = new ConfigMigrationService(repoPath);
      const result = migration.migrate({
        apply: options.apply,
        backupSuffix: options.backupSuffix,
      });

      if (options.json) {
        console.log(JSON.stringify(result, null, 2));
        return;
      }

      output.heading("Repository Migration");
      console.log();
      console.log(
        `  ${icons.bullet} Mode: ${result.dryRun ? chalk.yellow("dry-run") : chalk.green("apply")}`
      );

      if (!result.settings && !result.metadata) {
        console.log(`  ${icons.bullet} No settings/meta files found to migrate`);
      }

      if (result.settings) {
        console.log();
        console.log(`  ${icons.bullet} settings.json`);
        console.log(
          `    ${icons.arrow} ${result.settings.fromVersion} -> ${result.settings.toVersion}`
        );
        console.log(
          `    ${icons.bullet} Changed: ${result.settings.changed ? chalk.yellow("yes") : chalk.dim("no")}`
        );
        for (const note of result.settings.notes) {
          console.log(`    ${icons.bullet} ${note}`);
        }
      }

      if (result.metadata) {
        console.log();
        console.log(`  ${icons.bullet} meta.json`);
        console.log(
          `    ${icons.arrow} ${result.metadata.fromVersion} -> ${result.metadata.toVersion}`
        );
        console.log(
          `    ${icons.bullet} Changed: ${result.metadata.changed ? chalk.yellow("yes") : chalk.dim("no")}`
        );
        for (const note of result.metadata.notes) {
          console.log(`    ${icons.bullet} ${note}`);
        }
      }

      if (!result.dryRun && result.backups.length > 0) {
        console.log();
        output.heading("Backups");
        for (const backup of result.backups) {
          console.log(`  ${icons.bullet} ${backup}`);
        }
      }

      if (result.dryRun) {
        console.log();
        output.warning("Dry-run only. Use --apply to write migrated files.");
      } else {
        console.log();
        output.success("Migration applied.");
      }
    }
  );

configCommand.addCommand(repoConfigCommand);
