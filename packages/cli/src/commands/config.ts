/**
 * Config command group
 *
 * Commands: show, github
 */

import { Command } from "commander";
import chalk from "chalk";
import {
  ConfigService,
  checkBackendStatus,
  getPathResolver,
  getConfigResolver,
  SETTINGS_FIELDS,
  SETTINGS_FIELD_BY_KEY,
  applySettingsFieldAnswer,
  listMissingSettings,
} from "@chimera-lab/services";
import {
  ALL_TYPED_HEADERS,
  OrgConfigSchema,
  RepoConfigSchema,
  type RepoConfig,
  renderEmojiText,
} from "@chimera-lab/core";
import { getRuleMetadata } from "@chimera-lab/rules";
import { output, printTable, icons } from "../utils/console.js";
import { promptForMissingSettings } from "../utils/config-prompt.js";

/**
 * Read a value at a dotted path from a plain object.
 * Returns `undefined` when any segment is missing.
 */
function getJsonPath(obj: unknown, path: string): unknown {
  const parts = path.split(".");
  let cur: unknown = obj;
  for (const part of parts) {
    if (cur === null || typeof cur !== "object" || Array.isArray(cur)) return undefined;
    cur = (cur as Record<string, unknown>)[part];
  }
  return cur;
}

/**
 * Set a value at a dotted path in a plain object (mutates a deep copy).
 * Intermediate objects are created as needed.
 */
function setJsonPath(
  obj: Record<string, unknown>,
  path: string,
  value: unknown
): Record<string, unknown> {
  const parts = path.split(".");
  const result: Record<string, unknown> = { ...obj };
  let cur: Record<string, unknown> = result;
  for (let i = 0; i < parts.length - 1; i++) {
    const part = parts[i]!;
    const next = cur[part];
    cur[part] =
      next !== null && typeof next === "object" && !Array.isArray(next)
        ? { ...(next as Record<string, unknown>) }
        : {};
    cur = cur[part] as Record<string, unknown>;
  }
  cur[parts[parts.length - 1]!] = value;
  return result;
}

/**
 * Parse a CLI value string: try JSON.parse for objects/arrays/numbers/booleans,
 * fall back to plain string.
 */
function parseCliValue(raw: string): unknown {
  const trimmed = raw.trim();
  if (
    trimmed.startsWith("{") ||
    trimmed.startsWith("[") ||
    trimmed === "true" ||
    trimmed === "false" ||
    trimmed === "null" ||
    /^-?\d/.test(trimmed)
  ) {
    try {
      return JSON.parse(trimmed);
    } catch {
      /* fallthrough */
    }
  }
  return raw;
}

/**
 * Detect keys in raw data that are not defined in a Zod schema shape.
 */
function detectUnknownKeys(raw: unknown, schemaShape: Record<string, unknown>): string[] {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return [];
  const schemaKeys = new Set(Object.keys(schemaShape));
  return Object.keys(raw).filter((k) => !schemaKeys.has(k));
}

export const configCommand = new Command("config").description("Configuration management");

interface ShowConfig {
  repoPath: string | null;
  orgPath: string | null;
  env: Record<string, string | null>;
  settings?: RepoConfig | null;
  effective?: {
    template?: string;
    validation?: RepoConfig["validation"];
  };
  trace?: {
    template: string;
    validation: string;
    validationRuleConfig: string;
    validationDisabledRules: string;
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
  .action(
    async (options: {
      json?: boolean;
      effective?: boolean;
      trace?: boolean;
      template?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();
      const orgPath = await resolver.getOrgPath();

      const config: ShowConfig = {
        repoPath,
        orgPath,
        env: {
          CHIMERA_LAB_CLI_ORG_PATH: process.env["CHIMERA_LAB_CLI_ORG_PATH"] ?? null,
          CHIMERA_LAB_GITHUB_BACKEND: process.env["CHIMERA_LAB_GITHUB_BACKEND"] ?? null,
          CHIMERA_LAB_CLI_GITHUB_API: process.env["CHIMERA_LAB_CLI_GITHUB_API"] ? "(set)" : null,
        },
      };

      // Load repo settings if available
      if (repoPath) {
        const settings = new ConfigService(repoPath);
        config["settings"] = settings.loadConfig();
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
        process.stdout.write(JSON.stringify(config, null, 2) + "\n");
        return;
      }

      output.heading("Configuration");
      process.stdout.write("\n");

      process.stdout.write(
        `  ${icons.bullet} Repository: ${repoPath ?? chalk.dim("(not in repo)")}\n`
      );
      process.stdout.write(
        `  ${icons.bullet} Organization: ${orgPath ?? chalk.dim("(not found)")}\n`
      );
      process.stdout.write("\n");

      output.heading("Environment");
      for (const [key, value] of Object.entries(config.env)) {
        const display = value ?? chalk.dim("(not set)");
        process.stdout.write(`  ${icons.bullet} ${key}: ${display}\n`);
      }

      if (options.effective || options.trace || options.template) {
        process.stdout.write("\n");
        output.heading("Effective Configuration");
        const effective = config.effective;
        process.stdout.write(
          `  ${icons.bullet} Template: ${String(effective?.template ?? "(none)")}\n`
        );
        process.stdout.write(
          `  ${icons.bullet} Validation: ${effective?.validation ? chalk.green("configured") : chalk.dim("(none)")}\n`
        );
        process.stdout.write(`  ${icons.bullet} Settings: ${chalk.green("configured")}\n`);

        if (options.trace) {
          process.stdout.write("\n");
          output.heading("Configuration Trace");
          const trace = config.trace;
          process.stdout.write(`  ${icons.bullet} template: ${trace?.template ?? "default"}\n`);
          process.stdout.write(`  ${icons.bullet} validation: ${trace?.validation ?? "default"}\n`);
          process.stdout.write(
            `  ${icons.bullet} validation.ruleConfig: ${trace?.validationRuleConfig ?? "default"}\n`
          );
          process.stdout.write(
            `  ${icons.bullet} validation.disabledRules: ${trace?.validationDisabledRules ?? "default"}\n`
          );
        }
      }
    }
  );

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
    process.stdout.write("\n");

    process.stdout.write(
      `  ${status.cli ? icons.check : icons.cross} CLI backend (gh): ${status.cli ? chalk.green("available") : chalk.red("not available")}\n`
    );
    process.stdout.write(
      `  ${status.api ? icons.check : icons.cross} API backend: ${status.api ? chalk.green("token set") : chalk.red("not configured")}\n`
    );
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.arrow} Preferred: ${chalk.bold(status.preferred)}\n`);

    if (status.preferred === "none") {
      process.stdout.write("\n");
      output.warning("No GitHub backend available. Either:");
      process.stdout.write("    1. Run: gh auth login" + "\n");
      process.stdout.write("    2. Set: CHIMERA_LAB_CLI_GITHUB_API=<token>" + "\n");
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
      process.stdout.write(JSON.stringify(rules, null, 2) + "\n");
      return;
    }

    output.heading("Validation Rules");
    process.stdout.write("\n");

    const headers = ["Name", "Category", "Severity", "Description"];
    const rows = rules.map((r) => [r.name, r.category, r.defaultSeverity, r.description]);

    printTable(headers, rows, [20, 12, 10, 50]);
  });

/**
 * config headers - subgroup for typed headers
 */
const headersCommand = new Command("headers").description("Typed headers configuration");

headersCommand
  .command("list")
  .description("List all typed headers")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const headers = Object.values(ALL_TYPED_HEADERS);

    if (options.json) {
      process.stdout.write(JSON.stringify(headers, null, 2) + "\n");
      return;
    }

    output.heading("Typed Headers");
    process.stdout.write("\n");

    const tableHeaders = ["Name", "Emoji", "Variable", "Description"];
    const rows = headers.map((h) => [
      h.name,
      renderEmojiText(h.emoji, "emoji"),
      h.variable ? "yes" : "no",
      h.description ?? "",
    ]);

    printTable(tableHeaders, rows, [25, 20, 10, 40]);
  });

headersCommand
  .command("prompts")
  .description("Show configured header prompt mappings from settings")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const cwd = process.cwd();
    const service = new ConfigService(cwd);
    const headerPrompts = service.loadConfig()?.llm?.headerPrompts ?? {};

    if (options.json) {
      process.stdout.write(JSON.stringify(headerPrompts, null, 2) + "\n");
      return;
    }

    const entries = Object.entries(headerPrompts);

    if (entries.length === 0) {
      output.warning("No header prompts configured");
      process.stdout.write("\n");
      process.stdout.write(chalk.dim("Add to config.json:") + "\n");
      process.stdout.write(
        chalk.dim(
          '  { "llm": { "headerPrompts": { "Overview": "Write a concise overview..." } } }'
        ) + "\n"
      );
      return;
    }

    output.heading(`Header Prompts (${entries.length})`);
    process.stdout.write("\n");

    const tableHeaders = ["Header", "Prompt"];
    const rows = entries.map(([header, prompt]) => [
      header,
      prompt.length > 60 ? prompt.slice(0, 57) + "..." : prompt,
    ]);

    printTable(tableHeaders, rows, [25, 70]);
  });

configCommand.addCommand(headersCommand);

/**
 * config org - Organization configuration subgroup
 */
const orgConfigCommand = new Command("org").description("Organization configuration");

orgConfigCommand
  .command("init")
  .description("Initialize organization settings")
  .option("--skip-prompts", "Skip interactive prompts and use defaults")
  .action(async (options: { skipPrompts?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { existsSync, writeFileSync, mkdirSync } = await import("fs");
    const { join, basename } = await import("path");

    const configDir = join(orgPath, ".chimera-lab");
    const configFile = join(configDir, "config.json");

    if (existsSync(configFile)) {
      output.warning("Organization config already exists");
      return;
    }

    const orgName = basename(orgPath);

    // Delegate the interactive prompts to the centralized settings prompter,
    // which knows about org.contacts.email.security / org.author.name / .email.
    output.heading("Organization Contact Information");
    process.stdout.write(
      chalk.dim(
        '  These values are stored in metadata and resolve <!-- <var key="…"> --> directives in docs.\n'
      ) + "\n"
    );

    const promptResult = await promptForMissingSettings({
      onlyImportant: true,
      nonInteractive: !!options.skipPrompts,
      current: {} as RepoConfig,
    });

    mkdirSync(configDir, { recursive: true });

    const promptedMetadata =
      ((promptResult.settings as Record<string, unknown>)["vars"] as
        | Record<string, string>
        | undefined) ?? {};

    const defaultConfig: Record<string, unknown> = {
      name: orgName,
      version: "1.0.0",
      templates: [],
      rules: {},
    };
    if (Object.keys(promptedMetadata).length > 0) {
      defaultConfig["vars"] = promptedMetadata;
    }

    writeFileSync(configFile, JSON.stringify(defaultConfig, null, 2) + "\n");
    output.success(`Created ${configFile}`);
    for (const key of promptResult.filled) {
      output.info(`Set ${key}`);
    }
    if (promptResult.skipped.length > 0) {
      output.warning(
        `Skipped: ${promptResult.skipped.join(", ")} — run \`cmr config init\` later or use \`cmr config set <key> <value>\`.`
      );
    }
  });

orgConfigCommand
  .command("show")
  .description("Show organization settings")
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

    const configFile = join(orgPath, ".chimera-lab", "config.json");

    if (!existsSync(configFile)) {
      output.warning("No organization settings found. Run: cmr config org init");
      return;
    }

    const config = JSON.parse(readFileSync(configFile, "utf-8"));

    if (options.json) {
      process.stdout.write(JSON.stringify(config, null, 2) + "\n");
      return;
    }

    output.heading("Organization Settings");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Name: ${config.name ?? "(unknown)"}\n`);
    process.stdout.write(`  ${icons.bullet} Version: ${config.version ?? "(unknown)"}\n`);
    process.stdout.write(`  ${icons.bullet} Path: ${configFile}\n`);
  });

orgConfigCommand
  .command("get <key>")
  .description("Get a configuration field value (dotted path, e.g. org.name)")
  .option("--json", "Output as raw JSON")
  .action(async (key: string, options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();
    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }
    const service = new ConfigService(orgPath);
    const { raw } = service.loadConfigWithValidation();
    const value = getJsonPath(raw, key);
    if (value === undefined) {
      output.error(`Key not found: ${key}`);
      process.exit(1);
    }
    if (options.json || typeof value !== "string") {
      process.stdout.write(JSON.stringify(value, null, 2) + "\n");
    } else {
      process.stdout.write(value + "\n");
    }
  });

orgConfigCommand
  .command("set <key> <value>")
  .description('Set a configuration field value (dotted path, e.g. org.name "chimera-lab")')
  .action(async (key: string, value: string) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();
    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }
    const service = new ConfigService(orgPath);
    const { raw } = service.loadConfigWithValidation();
    const base =
      raw !== null && typeof raw === "object" && !Array.isArray(raw)
        ? (raw as Record<string, unknown>)
        : {};
    const updated = setJsonPath(base, key, parseCliValue(value));
    const parsed = OrgConfigSchema.safeParse(updated);
    if (!parsed.success) {
      output.error("Updated config failed schema validation");
      for (const issue of parsed.error.issues) {
        process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
      }
      process.exit(1);
    }
    service.saveConfig(parsed.data as RepoConfig);
    output.success(`Set ${key} in org config`);
  });

orgConfigCommand
  .command("edit")
  .description("Edit organization settings")
  .action(async () => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const { join } = await import("path");
    const configFile = join(orgPath, ".chimera-lab", "config.json");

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
  .description("Validate organization settings against schema")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const service = new ConfigService(orgPath);
    const { validation, raw } = service.loadConfigWithValidation();
    const unknownKeys = detectUnknownKeys(raw, RepoConfigSchema.shape);

    if (options.json) {
      process.stdout.write(
        JSON.stringify(
          { valid: validation.valid, errors: validation.errors, unknownKeys },
          null,
          2
        ) + "\n"
      );
      process.exit(validation.valid ? 0 : 1);
    }

    output.heading("Organization Settings Validation");
    process.stdout.write("\n");

    if (validation.valid) {
      output.success("Organization settings are valid");
    } else {
      output.error("Organization settings are invalid");
      for (const err of validation.errors) {
        const path = err.path ? `[${err.path}] ` : "";
        process.stdout.write(`  ${icons.bullet} ${path}${err.message}\n`);
      }
    }

    if (unknownKeys.length > 0) {
      process.stdout.write("\n");
      output.warning(`Unknown keys detected: ${unknownKeys.join(", ")}`);
      process.stdout.write(`  ${icons.info} These keys are not defined in the settings schema\n`);
    }

    if (!validation.valid) {
      process.exit(1);
    }
  });

orgConfigCommand
  .command("reset")
  .description("Reset organization settings to defaults")
  .option("--force", "Skip confirmation prompt")
  .action(async (options: { force?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    if (!options.force) {
      output.warning("This will overwrite organization config.json with defaults");
      const readline = await import("readline");
      const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
      const answer = await new Promise<string>((resolve) =>
        rl.question("  Are you sure? [y/N] ", resolve)
      );
      rl.close();
      if (answer.toLowerCase() !== "y") {
        output.info("Cancelled");
        return;
      }
    }

    const service = new ConfigService(orgPath);
    service.saveConfig({
      name: "chimera-lab",
      version: "1.0.0",
      templates: [],
      rules: {},
    } as unknown as RepoConfig);
    output.success("Reset organization config.json to defaults");
  });

orgConfigCommand
  .command("set-contact")
  .description("Set or update organization contact metadata")
  .option(
    "--security-email <email>",
    "Security contact email (resolves var<org.contacts.email.security>)"
  )
  .option("--author-name <name>", "Responsible author name (resolves var<org.author.name>)")
  .option("--author-email <email>", "Responsible author email (resolves var<org.author.email>)")
  .option("--interactive", "Prompt for all contact fields interactively")
  .action(
    async (options: {
      securityEmail?: string;
      authorName?: string;
      authorEmail?: string;
      interactive?: boolean;
    }) => {
      const resolver = getPathResolver();
      const orgPath = await resolver.getOrgPath();

      if (!orgPath) {
        output.error("Could not find organization root");
        process.exit(1);
      }

      const { basename } = await import("path");

      const svc = new ConfigService(orgPath);

      if (!svc.hasSettingsDir()) {
        output.error("No organization settings found. Run: cmr config org init");
        process.exit(1);
      }

      let securityEmail = options.securityEmail ?? "";
      let authorName = options.authorName ?? "";
      let authorEmail = options.authorEmail ?? "";

      if (options.interactive || (!securityEmail && !authorName && !authorEmail)) {
        const readline = await import("readline");
        const ask = (rl: ReturnType<typeof readline.createInterface>, q: string): Promise<string> =>
          new Promise((resolve) => rl.question(q, resolve));

        const orgName = basename(orgPath);

        // Read current values to show as defaults
        const currentSettings: RepoConfig = svc.loadConfig() ?? {};

        output.heading("Organization Contact Information");
        process.stdout.write(chalk.dim("  Press Enter to keep current value.\n") + "\n");

        const rl = readline.createInterface({ input: process.stdin, output: process.stdout });

        const curSec =
          (SETTINGS_FIELD_BY_KEY.get("org.contacts.email.security")?.get(currentSettings) as
            | string
            | undefined) ?? `security@${orgName.replace(/\.org$/, ".com")}`;
        const rawSec = await ask(rl, `  ${icons.bullet} Security email [${curSec}]: `);
        securityEmail = rawSec.trim() || curSec;

        const curAuthorName =
          (SETTINGS_FIELD_BY_KEY.get("org.author.name")?.get(currentSettings) as
            | string
            | undefined) ?? "";
        const rawAuthorName = await ask(
          rl,
          `  ${icons.bullet} Author name${curAuthorName ? ` [${curAuthorName}]` : ""}: `
        );
        authorName = rawAuthorName.trim() || curAuthorName;

        const curAuthorEmail =
          (SETTINGS_FIELD_BY_KEY.get("org.author.email")?.get(currentSettings) as
            | string
            | undefined) ?? "";
        const rawAuthorEmail = await ask(
          rl,
          `  ${icons.bullet} Author email${curAuthorEmail ? ` [${curAuthorEmail}]` : ""}: `
        );
        authorEmail = rawAuthorEmail.trim() || curAuthorEmail;

        rl.close();
        process.stdout.write("\n");
      }

      // Apply contact fields via ConfigService (writes VarDefinition[] format)
      let settings: RepoConfig = svc.loadConfig() ?? {};
      if (securityEmail)
        settings = SETTINGS_FIELD_BY_KEY.get("org.contacts.email.security")!.set(
          settings,
          securityEmail
        );
      if (authorName)
        settings = SETTINGS_FIELD_BY_KEY.get("org.author.name")!.set(settings, authorName);
      if (authorEmail)
        settings = SETTINGS_FIELD_BY_KEY.get("org.author.email")!.set(settings, authorEmail);
      svc.saveConfig(settings);
      output.success("Updated organization contact metadata");
      if (securityEmail) output.info(`Security email: ${securityEmail}`);
      if (authorName) output.info(`Author: ${authorName}${authorEmail ? ` <${authorEmail}>` : ""}`);
    }
  );

configCommand.addCommand(orgConfigCommand);

function buildSettingsFromEffective(effective: {
  template?: string;
  validation?: RepoConfig["validation"];
}): RepoConfig {
  const parsed = RepoConfigSchema.safeParse({
    ...(effective.template ? { template: effective.template } : {}),
    ...(effective.validation ? { validation: effective.validation } : {}),
  });

  return parsed.success ? parsed.data : {};
}

function formatValidationFromIssues(issues: Array<{ path: string; message: string }>): {
  valid: boolean;
  errors: Array<{ path: string; message: string }>;
} {
  return {
    valid: issues.length === 0,
    errors: issues,
  };
}

/**
 * config repo - Repository configuration subgroup
 */
const repoConfigCommand = new Command("repo").description("Repository configuration");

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
    const settingsFile = join(configDir, "config.json");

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
  .command("reset")
  .description("Reset repository settings to defaults")
  .option("--force", "Skip confirmation prompt")
  .action(async (options: { force?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    if (!options.force) {
      output.warning("This will overwrite config.json with defaults");
      const readline = await import("readline");
      const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
      const answer = await new Promise<string>((resolve) =>
        rl.question("  Are you sure? [y/N] ", resolve)
      );
      rl.close();
      if (answer.toLowerCase() !== "y") {
        output.info("Cancelled");
        return;
      }
    }

    const { basename } = await import("path");
    const service = new ConfigService(repoPath);
    service.saveConfig({ name: basename(repoPath) } as RepoConfig);
    output.success("Reset config.json to defaults");
  });

repoConfigCommand
  .command("show")
  .description("Show repository configuration")
  .option("--json", "Output as JSON")
  .option("--effective", "Show effective merged configuration")
  .option("--trace", "Show field source trace for effective configuration")
  .option("--template <template>", "Override template for effective config preview")
  .action(
    async (options: {
      json?: boolean;
      effective?: boolean;
      trace?: boolean;
      template?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const settings = new ConfigService(repoPath);
      const config = settings.loadConfig();
      const shouldResolveEffective = options.effective || options.trace || options.template;
      const resolved = shouldResolveEffective
        ? await getConfigResolver().resolve({ template: options.template })
        : null;

      if (options.json) {
        process.stdout.write(
          JSON.stringify(
            {
              settings: config,
              ...(resolved ? { effective: resolved.effective } : {}),
              ...(options.trace && resolved ? { trace: resolved.trace } : {}),
            },
            null,
            2
          ) + "\n"
        );
        return;
      }

      output.heading("Repository Configuration");
      process.stdout.write("\n");

      const { basename } = await import("path");
      const repoName = basename(repoPath);

      if (config) {
        process.stdout.write(`  ${icons.bullet} Name: ${repoName}\n`);

        if (resolved) {
          process.stdout.write("\n");
          output.heading("Effective Configuration");
          const effective = resolved.effective;
          process.stdout.write(
            `  ${icons.bullet} Template: ${String(effective.template ?? "(none)")}\n`
          );
          process.stdout.write(
            `  ${icons.bullet} Validation: ${effective.validation ? chalk.green("configured") : chalk.dim("(none)")}\n`
          );
          process.stdout.write(`  ${icons.bullet} Settings: ${chalk.green("configured")}\n`);

          if (options.trace) {
            process.stdout.write("\n");
            output.heading("Configuration Trace");
            process.stdout.write(`  ${icons.bullet} template: ${resolved.trace.template}\n`);
            process.stdout.write(`  ${icons.bullet} validation: ${resolved.trace.validation}\n`);
            process.stdout.write(
              `  ${icons.bullet} validation.ruleConfig: ${resolved.trace.validationRuleConfig}\n`
            );
            process.stdout.write(
              `  ${icons.bullet} validation.disabledRules: ${resolved.trace.validationDisabledRules}\n`
            );
          }
        }
        // LLM settings
        const llm = config.llm;
        if (llm?.headerPrompts && Object.keys(llm.headerPrompts).length > 0) {
          process.stdout.write("\n");
          output.heading("LLM Header Prompts");
          for (const [header, prompt] of Object.entries(llm.headerPrompts)) {
            const truncated = prompt.length > 50 ? prompt.slice(0, 47) + "..." : prompt;
            process.stdout.write(
              `  ${icons.bullet} ${chalk.bold(header)}: ${chalk.dim(truncated)}\n`
            );
          }
        }

        // Display settings
        const display = config.display;
        if (display?.colors && Object.keys(display.colors).length > 0) {
          process.stdout.write("\n");
          output.heading("Display Colors");
          for (const [element, color] of Object.entries(display.colors)) {
            process.stdout.write(`  ${icons.bullet} ${chalk.bold(element)}: ${color}\n`);
          }
        }
      } else {
        output.warning("No settings found. Run: cmr config repo init");
      }
    }
  );

repoConfigCommand
  .command("get <key>")
  .description("Get a configuration field value (dotted path, e.g. template)")
  .option("--json", "Output as raw JSON")
  .action(async (key: string, options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }
    const service = new ConfigService(repoPath);
    const { raw } = service.loadConfigWithValidation();
    const value = getJsonPath(raw, key);
    if (value === undefined) {
      output.error(`Key not found: ${key}`);
      process.exit(1);
    }
    if (options.json || typeof value !== "string") {
      process.stdout.write(JSON.stringify(value, null, 2) + "\n");
    } else {
      process.stdout.write(value + "\n");
    }
  });

repoConfigCommand
  .command("set <key> <value>")
  .description("Set a configuration field value (dotted path, e.g. template my.template)")
  .action(async (key: string, value: string) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }
    const service = new ConfigService(repoPath);
    const { raw } = service.loadConfigWithValidation();
    const base =
      raw !== null && typeof raw === "object" && !Array.isArray(raw)
        ? (raw as Record<string, unknown>)
        : {};
    const updated = setJsonPath(base, key, parseCliValue(value));
    const parsed = RepoConfigSchema.safeParse(updated);
    if (!parsed.success) {
      output.error("Updated config failed schema validation");
      for (const issue of parsed.error.issues) {
        process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
      }
      process.exit(1);
    }
    service.saveConfig(parsed.data);
    output.success(`Set ${key} in repo config`);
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
    const settingsFile = join(repoPath, ".chimera-lab", "config.json");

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
  .action(
    async (options: {
      json?: boolean;
      effective?: boolean;
      trace?: boolean;
      template?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const settings = new ConfigService(repoPath);
      const validation = settings.validate();
      const { raw } = settings.loadConfigWithValidation();
      const unknownKeys = detectUnknownKeys(raw, RepoConfigSchema.shape);

      let effectiveValidation: {
        settings: { valid: boolean; errors: Array<{ path: string; message: string }> };
      } | null = null;
      let trace: Record<string, string> | null = null;

      if (options.effective || options.trace || options.template) {
        const resolved = await getConfigResolver().resolve({ template: options.template });
        const effectiveSettingsInput = buildSettingsFromEffective(resolved.effective);
        const parsedSettings = RepoConfigSchema.safeParse(effectiveSettingsInput);

        effectiveValidation = {
          settings: parsedSettings.success
            ? { valid: true, errors: [] }
            : formatValidationFromIssues(
                parsedSettings.error.issues.map((issue) => ({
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
          };
        }
      }

      if (options.json) {
        process.stdout.write(
          JSON.stringify(
            {
              ...validation,
              unknownKeys,
              ...(effectiveValidation ? { effective: effectiveValidation } : {}),
              ...(trace ? { trace } : {}),
            },
            null,
            2
          ) + "\n"
        );
        const baseValid = validation.settings.valid;
        const effectiveValid = !effectiveValidation || effectiveValidation.settings.valid;
        process.exit(baseValid && effectiveValid ? 0 : 1);
      }

      output.heading("Validation Results");
      process.stdout.write("\n");

      // Settings validation
      process.stdout.write(`  ${icons.bullet} config.json:\n`);
      if (validation.settings.valid) {
        process.stdout.write(`    ${icons.check} ${chalk.green("Valid")}\n`);
      } else {
        process.stdout.write(`    ${icons.cross} ${chalk.red("Invalid")}\n`);
        for (const err of validation.settings.errors) {
          const path = err.path ? `[${err.path}] ` : "";
          process.stdout.write(`      ${chalk.red("-")} ${path}${err.message}\n`);
        }
      }

      if (unknownKeys.length > 0) {
        process.stdout.write("\n");
        output.warning(`Unknown keys in config.json: ${unknownKeys.join(", ")}`);
        process.stdout.write(`  ${icons.info} These keys are not defined in the settings schema\n`);
      }

      if (effectiveValidation) {
        process.stdout.write("\n");
        output.heading("Effective Validation Results");

        process.stdout.write(`  ${icons.bullet} effective settings:\n`);
        if (effectiveValidation.settings.valid) {
          process.stdout.write(`    ${icons.check} ${chalk.green("Valid")}\n`);
        } else {
          process.stdout.write(`    ${icons.cross} ${chalk.red("Invalid")}\n`);
          for (const err of effectiveValidation.settings.errors) {
            const path = err.path ? `[${err.path}] ` : "";
            process.stdout.write(`      ${chalk.red("-")} ${path}${err.message}\n`);
          }
        }

        if (trace) {
          process.stdout.write("\n");
          output.heading("Configuration Trace");
          process.stdout.write(`  ${icons.bullet} template: ${trace["template"]}\n`);
          process.stdout.write(`  ${icons.bullet} validation: ${trace["validation"]}\n`);
          process.stdout.write(
            `  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}\n`
          );
          process.stdout.write(
            `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}\n`
          );
        }
      }

      const baseValid = validation.settings.valid;
      const effectiveValid = !effectiveValidation || effectiveValidation.settings.valid;

      if (!baseValid || !effectiveValid) {
        process.exit(1);
      }
    }
  );

repoConfigCommand
  .command("expand")
  .description("Expand settings with all default values")
  .option("--config", "Expand config.json only")
  .option("--dry-run", "Show expanded content without saving")
  .option("--effective", "Use effective merged config as expansion input")
  .option("--trace", "Show field source trace when using --effective")
  .option("--template <template>", "Override template for effective expansion preview")
  .action(
    async (options: {
      config?: boolean;
      dryRun?: boolean;
      effective?: boolean;
      trace?: boolean;
      template?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const service = new ConfigService(repoPath);
      const expandBoth = !options.config;

      let effectiveBaseSettings: RepoConfig | undefined;
      let trace: Record<string, string> | null = null;

      if (options.effective) {
        const resolved = await getConfigResolver().resolve({ template: options.template });
        effectiveBaseSettings = buildSettingsFromEffective(resolved.effective);
        if (options.trace) {
          trace = {
            template: resolved.trace.template,
            validation: resolved.trace.validation,
            validationRuleConfig: resolved.trace.validationRuleConfig,
            validationDisabledRules: resolved.trace.validationDisabledRules,
          };
        }
      }

      if (options.config || expandBoth) {
        const base = effectiveBaseSettings ?? service.loadConfig() ?? {};
        const expanded = RepoConfigSchema.parse({
          validation: {
            disabledRules: base.validation?.disabledRules ?? [],
            ruleConfig: base.validation?.ruleConfig ?? {},
          },
          vars: base.vars ?? {},
        });
        if (options.dryRun) {
          process.stdout.write(chalk.dim("# config.json (expanded)") + "\n");
          process.stdout.write(JSON.stringify(expanded, null, 2) + "\n");
        } else {
          service.saveConfig(expanded);
          output.success("Expanded config.json");
        }
      }

      if (trace) {
        process.stdout.write("\n");
        output.heading("Configuration Trace");
        process.stdout.write(`  ${icons.bullet} template: ${trace["template"]}\n`);
        process.stdout.write(`  ${icons.bullet} validation: ${trace["validation"]}\n`);
        process.stdout.write(
          `  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}\n`
        );
        process.stdout.write(
          `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}\n`
        );
      }
    }
  );

repoConfigCommand
  .command("minimize")
  .description("Remove empty/default values from settings")
  .option("--config", "Minimize config.json only")
  .option("--dry-run", "Show minimized content without saving")
  .option("--effective", "Use effective merged config as minimization input")
  .option("--trace", "Show field source trace when using --effective")
  .option("--template <template>", "Override template for effective minimization preview")
  .action(
    async (options: {
      config?: boolean;
      dryRun?: boolean;
      effective?: boolean;
      trace?: boolean;
      template?: string;
    }) => {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        output.error("Not in a git repository");
        process.exit(1);
      }

      const service = new ConfigService(repoPath);
      const minimizeBoth = !options.config;

      let effectiveBaseSettings: RepoConfig | undefined;
      let trace: Record<string, string> | null = null;

      if (options.effective) {
        const resolved = await getConfigResolver().resolve({ template: options.template });
        effectiveBaseSettings = buildSettingsFromEffective(resolved.effective);
        if (options.trace) {
          trace = {
            template: resolved.trace.template,
            validation: resolved.trace.validation,
            validationRuleConfig: resolved.trace.validationRuleConfig,
            validationDisabledRules: resolved.trace.validationDisabledRules,
          };
        }
      }

      if (options.config || minimizeBoth) {
        const current = effectiveBaseSettings ?? service.loadConfig();
        if (current) {
          const minimized = service.minimizeConfig(current);
          if (options.dryRun) {
            process.stdout.write(chalk.dim("# config.json (minimized)") + "\n");
            process.stdout.write(JSON.stringify(minimized, null, 2) + "\n");
          } else {
            service.saveConfig(minimized);
            output.success("Minimized config.json");
          }
        } else {
          output.warning("No config.json found");
        }
      }

      if (trace) {
        process.stdout.write("\n");
        output.heading("Configuration Trace");
        process.stdout.write(`  ${icons.bullet} template: ${trace["template"]}\n`);
        process.stdout.write(`  ${icons.bullet} validation: ${trace["validation"]}\n`);
        process.stdout.write(
          `  ${icons.bullet} validation.ruleConfig: ${trace["validationRuleConfig"]}\n`
        );
        process.stdout.write(
          `  ${icons.bullet} validation.disabledRules: ${trace["validationDisabledRules"]}\n`
        );
      }
    }
  );

configCommand.addCommand(repoConfigCommand);

/**
 * Resolve which settings document to operate on for the current cwd.
 *
 * - `--at org` writes to `<orgPath>/.chimera-lab/config.json`.
 * - `--at repo` writes to `<repoPath>/.chimera-lab/config.json`.
 * - When omitted, picks `repo` if inside a repo, else `org`.
 */
async function resolveScopeAndService(
  preferredAt?: "org" | "repo"
): Promise<{ scope: "org" | "repo"; service: ConfigService; rootPath: string }> {
  const resolver = getPathResolver();
  const repoPath = await resolver.getRepoPath();
  const orgPath = await resolver.getOrgPath();

  let scope: "org" | "repo" | null = null;
  if (preferredAt === "org" || preferredAt === "repo") scope = preferredAt;
  else if (repoPath) scope = "repo";
  else if (orgPath) scope = "org";

  if (!scope) {
    output.error("Not inside a repository or organization");
    process.exit(1);
  }

  const root = scope === "org" ? orgPath : repoPath;
  if (!root) {
    output.error(`Could not locate ${scope} root`);
    process.exit(1);
  }
  return { scope, service: new ConfigService(root), rootPath: root };
}

/**
 * config init - Interactively populate missing settings (scope-aware).
 */
configCommand
  .command("init")
  .description("Interactively populate missing settings (security email, author info, …)")
  .option("--at <at>", "Target: org | repo (default: auto)")
  .option("--important-only", "Only prompt for important fields", true)
  .option("--non-interactive", "Skip prompts; only validate current document", false)
  .option("--dry-run", "Show what would be written without saving")
  .option("--json", "Output result as JSON")
  .action(
    async (options: {
      at?: "org" | "repo";
      importantOnly?: boolean;
      nonInteractive?: boolean;
      dryRun?: boolean;
      json?: boolean;
    }) => {
      const { scope, service } = await resolveScopeAndService(options.at);
      const current = service.loadConfig() ?? ({} as RepoConfig);

      // When at repo scope, skip fields already covered by org settings so the
      // user isn't prompted for values the org already provides.
      let onlyKeys: string[] | undefined;
      if (scope === "repo") {
        const resolved = await getConfigResolver().resolve();
        const effectiveSettings = resolved.effective.vars?.length
          ? ({ ...current, vars: resolved.effective.vars } as RepoConfig)
          : current;
        onlyKeys = listMissingSettings(effectiveSettings, {
          onlyImportant: options.importantOnly ?? true,
        }).map((f) => f.key);
      }

      const result = await promptForMissingSettings({
        onlyImportant: options.importantOnly,
        nonInteractive: options.nonInteractive,
        current,
        only: onlyKeys,
      });

      const parsed = RepoConfigSchema.safeParse(result.settings);
      if (!parsed.success) {
        output.error("Resulting settings failed schema validation");
        for (const issue of parsed.error.issues) {
          process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
        }
        process.exit(1);
      }

      if (options.json) {
        process.stdout.write(
          JSON.stringify(
            {
              mode: options.dryRun ? "dry-run" : "apply",
              scope,
              filled: result.filled,
              skipped: result.skipped,
              settings: parsed.data,
            },
            null,
            2
          ) + "\n"
        );
        if (!options.dryRun) service.saveConfig(parsed.data);
        return;
      }

      output.heading(`Settings Init (${scope})`);
      process.stdout.write("\n");
      if (result.filled.length > 0) {
        output.success(`Filled by user: ${result.filled.join(", ")}`);
      }
      if (result.skipped.length > 0) {
        output.warning(
          `Still missing: ${result.skipped.join(", ")} — re-run \`cmr config init\` or use \`cmr config set <key> <value>\``
        );
      }

      if (options.dryRun) {
        output.info("Dry-run only. Re-run without --dry-run to persist.");
        process.stdout.write(JSON.stringify(parsed.data, null, 2) + "\n");
        return;
      }

      service.saveConfig(parsed.data);
      output.success("config.json updated");
    }
  );

/**
 * config set - Programmatic single-field setter (scope-aware).
 */
configCommand
  .command("set <key> <value>")
  .description(
    'Set a single settings field (e.g. `cmr config set org.contacts.email.security "…"`)'
  )
  .option("--at <at>", "Target: org | repo (default: auto)")
  .action(async (key: string, value: string, options: { at?: "org" | "repo" }) => {
    const field = SETTINGS_FIELD_BY_KEY.get(key);
    if (!field) {
      output.error(`Unknown settings field: ${key}`);
      const known = Array.from(SETTINGS_FIELD_BY_KEY.keys()).join(", ");
      process.stdout.write(`  ${icons.info} Known fields: ${known}\n`);
      process.exit(1);
    }

    const { scope, service } = await resolveScopeAndService(options.at);

    const current = service.loadConfig() ?? ({} as RepoConfig);
    const applied = applySettingsFieldAnswer(field, value);
    if ("error" in applied) {
      output.error(applied.error);
      process.exit(1);
    }

    const next = field.set(current, applied.value);
    const parsed = RepoConfigSchema.safeParse(next);
    if (!parsed.success) {
      output.error("Updated settings failed schema validation");
      for (const issue of parsed.error.issues) {
        process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
      }
      process.exit(1);
    }

    service.saveConfig(parsed.data);
    output.success(`Set ${field.label} (\`${field.key}\`) in ${scope}/config.json`);
  });

/**
 * config missing - List settings fields missing or empty for the current scope.
 */
configCommand
  .command("missing")
  .description("List settings fields that are missing or empty")
  .option("--at <at>", "Target: org | repo (default: auto)")
  .option("--important-only", "Only list important fields", true)
  .option("--json", "Output as JSON")
  .action(async (options: { at?: "org" | "repo"; importantOnly?: boolean; json?: boolean }) => {
    const { scope, service } = await resolveScopeAndService(options.at);
    const current = service.loadConfig();
    // When at repo scope, check the effective merged config (org + repo) so
    // fields already set at org level don't appear as missing.
    let checkSettings = current;
    if (scope === "repo") {
      const resolved = await getConfigResolver().resolve();
      if (resolved.effective.vars?.length) {
        checkSettings = { ...(current ?? {}), vars: resolved.effective.vars } as RepoConfig;
      }
    }
    const missing = listMissingSettings(checkSettings, {
      onlyImportant: options.importantOnly,
    });

    if (options.json) {
      process.stdout.write(
        JSON.stringify(
          missing.map((f) => ({ key: f.key, label: f.label, important: !!f.important })),
          null,
          2
        ) + "\n"
      );
      return;
    }

    output.heading(`Missing settings (${scope})`);
    process.stdout.write("\n");
    if (missing.length === 0) {
      output.success("All known fields are populated");
      return;
    }
    for (const f of missing) {
      const star = f.important ? "*" : " ";
      process.stdout.write(`  ${star} ${f.key}  — ${f.description}\n`);
    }
    process.stdout.write("\n");
    output.info("Run `cmr config init` to fill them interactively.");
  });

// Surface SETTINGS_FIELDS in JSON for tooling.
configCommand
  .command("fields")
  .description("List all known settings fields registered with the CLI")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    if (options.json) {
      process.stdout.write(
        JSON.stringify(
          SETTINGS_FIELDS.map((f) => ({
            key: f.key,
            label: f.label,
            description: f.description,
            important: !!f.important,
            isList: !!f.isList,
          })),
          null,
          2
        ) + "\n"
      );
      return;
    }
    output.heading("Settings fields");
    process.stdout.write("\n");
    for (const f of SETTINGS_FIELDS) {
      const star = f.important ? "*" : " ";
      process.stdout.write(`  ${star} ${f.key} — ${f.description}\n`);
    }
  });

// ─────────────────────────────────────────────
// config check
// ─────────────────────────────────────────────

interface ConfigCheck {
  id: string;
  label: string;
  status: "ok" | "warn" | "error";
  message?: string;
  hint?: string;
}

/**
 * config check - Health check for CLI configuration.
 *
 * Checks:
 *  1. Org config.json exists and is schema-valid
 *  2. Repo config.json exists and is schema-valid (when inside a repo)
 *  3. No unknown keys in either config
 *  4. No stale settings.json — error when it replaces config.json, warn when it coexists
 *  5. Important vars fields are populated at org level
 *  6. GitHub backend is reachable
 *  7. Required env vars (org path) are discoverable
 *
 * --strict: exits 1 on any warn or error (default: exits 1 only on errors)
 */
configCommand
  .command("check")
  .description("Health check for CLI configuration (schema, vars, env, backend)")
  .option("--strict", "Exit 1 on warnings too, not only on errors")
  .option("--json", "Output as JSON")
  .action(async (options: { strict?: boolean; json?: boolean }) => {
    const { existsSync } = await import("fs");
    const { join } = await import("path");

    const pathResolver = getPathResolver();
    const repoPath = await pathResolver.getRepoPath();
    const orgPath = await pathResolver.getOrgPath();

    const checks: ConfigCheck[] = [];

    // ── 1. Org root discoverable ──────────────────────────────────────────
    if (!orgPath) {
      checks.push({
        id: "org-path",
        label: "Organization root",
        status: "warn",
        message: "Organization root not found",
        hint: "Set CHIMERA_LAB_CLI_ORG_PATH to the org directory, or run from inside the org tree.",
      });
    } else {
      checks.push({ id: "org-path", label: "Organization root", status: "ok", message: orgPath });

      // ── 2. Org config.json exists ────────────────────────────────────────
      const orgConfigPath = join(orgPath, ".chimera-lab", "config.json");
      const orgLegacyPath = join(orgPath, ".chimera-lab", "settings.json");

      if (existsSync(orgLegacyPath) && !existsSync(orgConfigPath)) {
        checks.push({
          id: "org-config-file",
          label: "Org config file",
          status: "error",
          message: "settings.json found instead of config.json",
          hint: `Rename: mv "${orgLegacyPath}" "${orgConfigPath}"`,
        });
      } else if (!existsSync(orgConfigPath)) {
        checks.push({
          id: "org-config-file",
          label: "Org config file",
          status: "warn",
          message: "No config.json found at org level",
          hint: "Run: cmr config org init",
        });
      } else {
        checks.push({
          id: "org-config-file",
          label: "Org config file",
          status: "ok",
          message: orgConfigPath,
        });

        // ── Stale settings.json alongside config.json ───────────────────────
        if (existsSync(orgLegacyPath)) {
          checks.push({
            id: "org-orphan-settings",
            label: "Org orphan settings.json",
            status: "warn",
            message: `Stale settings.json coexists with config.json at ${orgLegacyPath}`,
            hint: "settings.json is dead data — the CLI reads only config.json. Merge any unique keys into config.json then delete settings.json.",
          });
        }

        // ── 3. Org config.json schema valid ─────────────────────────────────
        const orgService = new ConfigService(orgPath);
        const { validation: orgValidation, raw: orgRaw } = orgService.loadConfigWithValidation();

        if (!orgValidation.valid) {
          const errs = orgValidation.errors
            .map((e) => (e.path ? `[${e.path}] ${e.message}` : e.message))
            .join("; ");
          checks.push({
            id: "org-schema",
            label: "Org config schema",
            status: "error",
            message: `Invalid: ${errs}`,
            hint: "Fix the errors in .chimera-lab/config.json or run: cmr config org validate",
          });
        } else {
          checks.push({ id: "org-schema", label: "Org config schema", status: "ok" });
        }

        // ── 4. No unknown keys in org config ────────────────────────────────
        const orgUnknown = detectUnknownKeys(orgRaw, RepoConfigSchema.shape);
        if (orgUnknown.length > 0) {
          checks.push({
            id: "org-unknown-keys",
            label: "Org config unknown keys",
            status: options.strict ? "error" : "warn",
            message: `Unknown keys: ${orgUnknown.join(", ")}`,
            hint: "Remove or rename keys that are not part of ConfigSchema.",
          });
        } else {
          checks.push({ id: "org-unknown-keys", label: "Org config unknown keys", status: "ok" });
        }

        // ── 5. Important vars populated at org level ─────────────────────────
        const orgSettings = orgService.loadConfig();
        const missingVars = listMissingSettings(orgSettings, { onlyImportant: true });
        if (missingVars.length > 0) {
          checks.push({
            id: "org-vars",
            label: "Org important vars",
            status: "warn",
            message: `Missing: ${missingVars.map((f) => f.key).join(", ")}`,
            hint: "Run: cmr config init --at org",
          });
        } else {
          checks.push({ id: "org-vars", label: "Org important vars", status: "ok" });
        }
      }
    }

    // ── 6. Repo config (when inside a repo) ──────────────────────────────
    if (repoPath) {
      const repoConfigPath = join(repoPath, ".chimera-lab", "config.json");
      const repoLegacyPath = join(repoPath, ".chimera-lab", "settings.json");

      if (existsSync(repoLegacyPath) && !existsSync(repoConfigPath)) {
        checks.push({
          id: "repo-config-file",
          label: "Repo config file",
          status: "error",
          message: "settings.json found instead of config.json",
          hint: `Rename: mv "${repoLegacyPath}" "${repoConfigPath}"`,
        });
      } else if (existsSync(repoConfigPath)) {
        checks.push({
          id: "repo-config-file",
          label: "Repo config file",
          status: "ok",
          message: repoConfigPath,
        });

        // ── Stale settings.json alongside config.json ───────────────────────
        if (existsSync(repoLegacyPath)) {
          checks.push({
            id: "repo-orphan-settings",
            label: "Repo orphan settings.json",
            status: "warn",
            message: `Stale settings.json coexists with config.json at ${repoLegacyPath}`,
            hint: "settings.json is dead data — the CLI reads only config.json. Merge any unique keys into config.json then delete settings.json.",
          });
        }

        const repoService = new ConfigService(repoPath);
        const { validation: repoValidation, raw: repoRaw } = repoService.loadConfigWithValidation();

        if (!repoValidation.valid) {
          const errs = repoValidation.errors
            .map((e) => (e.path ? `[${e.path}] ${e.message}` : e.message))
            .join("; ");
          checks.push({
            id: "repo-schema",
            label: "Repo config schema",
            status: "error",
            message: `Invalid: ${errs}`,
            hint: "Fix the errors in .chimera-lab/config.json or run: cmr config repo validate",
          });
        } else {
          checks.push({ id: "repo-schema", label: "Repo config schema", status: "ok" });
        }

        const repoUnknown = detectUnknownKeys(repoRaw, RepoConfigSchema.shape);
        if (repoUnknown.length > 0) {
          checks.push({
            id: "repo-unknown-keys",
            label: "Repo config unknown keys",
            status: options.strict ? "error" : "warn",
            message: `Unknown keys: ${repoUnknown.join(", ")}`,
            hint: "Remove or rename keys that are not part of ConfigSchema.",
          });
        } else {
          checks.push({ id: "repo-unknown-keys", label: "Repo config unknown keys", status: "ok" });
        }
      } else {
        // No repo config is fine — it's optional
        checks.push({
          id: "repo-config-file",
          label: "Repo config file",
          status: "ok",
          message: "(none — inheriting org defaults)",
        });
      }
    }

    // ── 7. GitHub backend ────────────────────────────────────────────────
    try {
      const root = repoPath ?? orgPath ?? process.cwd();
      const backendStatus = await checkBackendStatus(root);
      if (backendStatus.preferred === "none") {
        checks.push({
          id: "github-backend",
          label: "GitHub backend",
          status: "warn",
          message: "No backend available (gh CLI or token)",
          hint: "Run: gh auth login  OR  set CHIMERA_LAB_CLI_GITHUB_TOKEN",
        });
      } else {
        checks.push({
          id: "github-backend",
          label: "GitHub backend",
          status: "ok",
          message: backendStatus.preferred,
        });
      }
    } catch {
      checks.push({
        id: "github-backend",
        label: "GitHub backend",
        status: "warn",
        message: "Could not determine backend status",
      });
    }

    // ── Output ────────────────────────────────────────────────────────────
    const errorCount = checks.filter((c) => c.status === "error").length;
    const warnCount = checks.filter((c) => c.status === "warn").length;
    const allOk = errorCount === 0 && warnCount === 0;

    if (options.json) {
      process.stdout.write(
        JSON.stringify({ checks, errorCount, warnCount, healthy: allOk }, null, 2) + "\n"
      );
      const shouldFail = errorCount > 0 || (options.strict && warnCount > 0);
      process.exit(shouldFail ? 1 : 0);
    }

    output.heading("Config Check");
    process.stdout.write("\n");

    for (const check of checks) {
      const icon =
        check.status === "ok"
          ? icons.check
          : check.status === "warn"
            ? chalk.yellow("!")
            : icons.cross;
      const label =
        check.status === "ok"
          ? chalk.green(check.label)
          : check.status === "warn"
            ? chalk.yellow(check.label)
            : chalk.red(check.label);
      const msg = check.message ? chalk.dim(` — ${check.message}`) : "";
      process.stdout.write(`  ${icon} ${label}${msg}\n`);
      if (check.hint && check.status !== "ok") {
        process.stdout.write(`      ${chalk.dim(check.hint)}\n`);
      }
    }

    process.stdout.write("\n");
    if (allOk) {
      output.success("All checks passed");
    } else {
      if (errorCount > 0) output.error(`${errorCount} error(s) found`);
      if (warnCount > 0) output.warning(`${warnCount} warning(s) found`);
    }

    const shouldFail = errorCount > 0 || (options.strict && warnCount > 0);
    if (shouldFail) process.exit(1);
  });
