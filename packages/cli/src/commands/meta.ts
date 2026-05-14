/**
 * Meta command group
 *
 * Manage repository metadata (meta.json) explicitly.
 */

import { Command } from "commander";
import { basename } from "node:path";
import {
  ConfigService,
  getPathResolver,
  GitClient,
  METADATA_FIELD_BY_KEY,
  applyFieldAnswer,
  parseGitHubRemote,
} from "@chimera-lab/services";
import {
  RepoMetadataSchema,
  type RepoMetadata,
  inferRepoType as inferFromRegistry,
} from "@chimera-lab/core";
import { output, icons } from "../utils/console.js";
import { promptForMissingMetadata } from "../utils/metadata-prompt.js";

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
 * Detect keys in raw data that are not defined in a Zod schema shape.
 */
function detectUnknownKeys(raw: unknown, schemaShape: Record<string, unknown>): string[] {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return [];
  const schemaKeys = new Set(Object.keys(schemaShape));
  return Object.keys(raw).filter((k) => !schemaKeys.has(k));
}

// Known metadata extensions used across chimera-lab repositories.
// These are intentionally supported even when not explicitly modeled in RepoMetadataSchema.
const KNOWN_TOP_LEVEL_META_KEYS = new Set([
  "name",
  "template",
  "parent",
  "level",
  "is_template",
  "created_at",
  "updated_at",
  "org",
  "validation",
]);

const KNOWN_REPO_META_KEYS = new Set(["issues", "labels", "milestones"]);

export const metaCommand = new Command("meta").description("Metadata management");

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

export function inferRepoType(repoName: string): string {
  return inferFromRegistry(repoName);
}

metaCommand
  .command("show")
  .description("Show repository metadata")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const metadata = service.loadMetadata();

    if (options.json) {
      process.stdout.write(JSON.stringify(metadata ?? {}, null, 2) + "\n");
      return;
    }

    output.heading("Repository Metadata");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Repository: ${basename(repoPath)}\n`);

    if (!metadata) {
      process.stdout.write(`  ${icons.info} No meta.json found\n`);
      return;
    }

    const repo = asRecord(metadata.repo);
    const repoTemplate =
      typeof repo["template"] === "string" || repo["template"] === null
        ? repo["template"]
        : undefined;
    const repoTemplateHash =
      typeof repo["templateHash"] === "string" || repo["templateHash"] === null
        ? repo["templateHash"]
        : undefined;

    process.stdout.write(`  ${icons.bullet} Template: ${String(repoTemplate ?? "(none)")}\n`);
    if (repoTemplateHash) {
      process.stdout.write(`  ${icons.bullet} Template hash: ${repoTemplateHash}\n`);
    }
    if (metadata.description) {
      process.stdout.write(`  ${icons.bullet} Description: ${metadata.description}\n`);
    }
    if (Array.isArray(metadata.tags) && metadata.tags.length > 0) {
      process.stdout.write(`  ${icons.bullet} Tags: ${metadata.tags.join(", ")}\n`);
    }
  });

metaCommand
  .command("validate")
  .description("Validate repository metadata schema")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const { validation, raw } = service.loadMetadataWithValidation();

    // Detect unknown top-level keys
    const repoMetaShapeKeys = RepoMetadataSchema.shape;
    const unknownKeys = detectUnknownKeys(raw, repoMetaShapeKeys).filter(
      (k) => !KNOWN_TOP_LEVEL_META_KEYS.has(k)
    );

    // Detect unknown keys in nested repo object
    const rawRecord = asRecord(raw);
    const rawRepo = rawRecord["repo"];
    const repoShape = RepoMetadataSchema.shape.repo.unwrap().shape;
    const unknownRepoKeys = detectUnknownKeys(rawRepo, repoShape).filter(
      (k) => !KNOWN_REPO_META_KEYS.has(k)
    );

    if (options.json) {
      process.stdout.write(
        JSON.stringify(
          { valid: validation.valid, errors: validation.errors, unknownKeys, unknownRepoKeys },
          null,
          2
        ) + "\n"
      );
      process.exit(validation.valid ? 0 : 1);
    }

    output.heading("Metadata Validation");
    process.stdout.write("\n");

    if (validation.valid) {
      output.success("meta.json is valid");
    } else {
      output.error("meta.json is invalid");
      for (const err of validation.errors) {
        const path = err.path ? `[${err.path}] ` : "";
        process.stdout.write(`  ${icons.bullet} ${path}${err.message}\n`);
      }
    }

    if (unknownKeys.length > 0) {
      process.stdout.write("\n");
      output.warning(`Unknown top-level keys: ${unknownKeys.join(", ")}`);
      process.stdout.write(`  ${icons.info} These keys are not defined in the metadata schema\n`);
    }

    if (unknownRepoKeys.length > 0) {
      process.stdout.write("\n");
      output.warning(`Unknown keys in repo: ${unknownRepoKeys.join(", ")}`);
      process.stdout.write(`  ${icons.info} These keys are not defined in the repo schema\n`);
    }

    if (!validation.valid) {
      process.exit(1);
    }
  });

metaCommand
  .command("infer")
  .description("Infer metadata from repository context")
  .option("--apply", "Write inferred metadata to meta.json")
  .option("--json", "Output as JSON")
  .action(async (options: { apply?: boolean; json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const current = service.loadMetadata() ?? ({} as RepoMetadata);

    const now = new Date().toISOString();
    const repoName = basename(repoPath);
    const currentRepo = asRecord(current.repo);

    // Infer project from path or name prefix
    const existingProject =
      typeof currentRepo["project"] === "string" ? currentRepo["project"] : undefined;
    let inferredProject = existingProject;
    if (!inferredProject) {
      // Path inference: repo under projects.topic/X.project/ → project = X
      const projectMatch = repoPath.match(/([^/]+)\.project\//);
      if (projectMatch?.[1]) {
        inferredProject = projectMatch[1];
      }
    }

    const inferred: RepoMetadata = {
      ...current,
      repo: {
        ...currentRepo,
        name: repoName,
        type: inferRepoType(repoName) || String(currentRepo["type"] ?? ""),
        template:
          typeof currentRepo["template"] === "string" || currentRepo["template"] === null
            ? currentRepo["template"]
            : null,
        ...(inferredProject ? { project: inferredProject } : {}),
      },
      createdAt: current.createdAt ?? now,
      updatedAt: now,
    };

    const parsed = RepoMetadataSchema.safeParse(inferred);
    if (!parsed.success) {
      output.error("Inferred metadata failed schema validation");
      for (const issue of parsed.error.issues) {
        process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
      }
      process.exit(1);
    }

    if (options.json) {
      process.stdout.write(
        JSON.stringify(
          { mode: options.apply ? "apply" : "dry-run", metadata: parsed.data },
          null,
          2
        ) + "\n"
      );
      if (options.apply) {
        service.saveMetadata(parsed.data);
      }
      return;
    }

    output.heading("Metadata Inference");
    process.stdout.write("\n");
    process.stdout.write(`  ${icons.bullet} Mode: ${options.apply ? "apply" : "dry-run"}\n`);
    process.stdout.write(`  ${icons.bullet} Repository: ${repoName}\n`);
    process.stdout.write(
      `  ${icons.bullet} Inferred repo.type: ${String(asRecord(parsed.data.repo)["type"] ?? "")}\n`
    );
    process.stdout.write(
      `  ${icons.bullet} Inferred repo.template: ${String(asRecord(parsed.data.repo)["template"] ?? "")}\n`
    );
    process.stdout.write(
      `  ${icons.bullet} Inferred repo.project: ${String(asRecord(parsed.data.repo)["project"] ?? "")}\n`
    );

    if (options.apply) {
      service.saveMetadata(parsed.data);
      output.success("meta.json updated");
    } else {
      output.info("Dry-run only. Use --apply to persist inferred metadata");
    }
  });

metaCommand
  .command("reset")
  .description("Reset repository metadata to defaults")
  .option("--force", "Skip confirmation prompt")
  .option("--infer", "Re-infer metadata after reset")
  .action(async (options: { force?: boolean; infer?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    if (!options.force) {
      output.warning("This will overwrite meta.json with defaults");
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

    const service = new ConfigService(repoPath);
    service.saveMetadata({} as RepoMetadata);
    output.success("Reset meta.json to defaults");

    if (options.infer) {
      const now = new Date().toISOString();
      const repoName = basename(repoPath);

      const inferred: RepoMetadata = {
        repo: {
          name: repoName,
          type: inferRepoType(repoName),
          template: null,
        },
        createdAt: now,
        updatedAt: now,
      };

      const parsed = RepoMetadataSchema.safeParse(inferred);
      if (parsed.success) {
        service.saveMetadata(parsed.data);
        output.success("Re-inferred metadata applied");
      } else {
        output.error("Inferred metadata failed validation");
        for (const issue of parsed.error.issues) {
          process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
        }
      }
    }
  });

metaCommand
  .command("expand")
  .description("Expand metadata with all default values")
  .option("--dry-run", "Show expanded content without saving")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const expanded = service.expandMetadata();

    if (options.dryRun) {
      process.stdout.write(JSON.stringify(expanded, null, 2) + "\n");
    } else {
      service.saveMetadata(expanded);
      output.success("Expanded meta.json with defaults");
    }
  });

metaCommand
  .command("minimize")
  .description("Remove empty/default values from metadata")
  .option("--dry-run", "Show minimized content without saving")
  .action(async (options: { dryRun?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const current = service.loadMetadata();

    if (!current) {
      output.warning("No meta.json found");
      return;
    }

    const minimized = service.minimizeMetadata(current);

    if (options.dryRun) {
      process.stdout.write(JSON.stringify(minimized, null, 2) + "\n");
    } else {
      service.saveMetadata(minimized as RepoMetadata);
      output.success("Minimized meta.json");
    }
  });

/**
 * Build a MetadataFieldContext for the current repo (path + git remote + path-derived project).
 */
async function buildFieldContext(
  repoPath: string,
  orgName: string | undefined
): Promise<{
  repoPath: string;
  orgName: string | undefined;
  remote: { owner: string; repo: string } | null;
  projectName: string | null;
}> {
  let remote: { owner: string; repo: string } | null = null;
  try {
    const url = await new GitClient(repoPath).getRemoteUrl();
    if (url) remote = parseGitHubRemote(url);
  } catch {
    /* no remote */
  }
  const projectMatch = repoPath.match(/([^/]+)\.project\//);
  return {
    repoPath,
    orgName,
    remote,
    projectName: projectMatch?.[1] ?? null,
  };
}

export interface RunMetaInitOptions {
  importantOnly?: boolean;
  nonInteractive?: boolean;
  dryRun?: boolean;
  silent?: boolean;
}

export interface RunMetaInitResult {
  filled: string[];
  inferred: string[];
  skipped: string[];
  metadata: RepoMetadata;
  saved: boolean;
}

/**
 * Programmatic entry point for the `meta init` flow. Reusable from
 * other commands (e.g. `repo init`, `repo template install`).
 *
 * Returns a structured result instead of exiting; callers decide
 * how to surface errors.
 */
export async function runMetaInit(options: RunMetaInitOptions = {}): Promise<RunMetaInitResult> {
  const resolver = getPathResolver();
  const repoPath = await resolver.getRepoPath();
  if (!repoPath) {
    throw new Error("Not in a git repository");
  }

  const orgPath = await resolver.getOrgPath();
  const orgName = orgPath ? basename(orgPath) : undefined;

  const service = new ConfigService(repoPath);
  const current = service.loadMetadata() ?? ({} as RepoMetadata);
  const ctx = await buildFieldContext(repoPath, orgName);

  const result = await promptForMissingMetadata({
    current,
    context: ctx,
    nonInteractive: options.nonInteractive,
    onlyImportant: options.importantOnly,
  });

  const parsed = RepoMetadataSchema.safeParse({
    ...result.metadata,
    updatedAt: new Date().toISOString(),
    createdAt: result.metadata.createdAt ?? new Date().toISOString(),
  });
  if (!parsed.success) {
    const errs = parsed.error.issues.map((i) => `[${i.path.join(".")}] ${i.message}`).join("; ");
    throw new Error(`Resulting metadata failed schema validation: ${errs}`);
  }

  let saved = false;
  if (!options.dryRun) {
    service.saveMetadata(parsed.data);
    saved = true;
  }

  if (!options.silent) {
    if (result.inferred.length > 0) {
      output.info(`Inferred: ${result.inferred.join(", ")}`);
    }
    if (result.filled.length > 0) {
      output.success(`Filled by user: ${result.filled.join(", ")}`);
    }
    if (result.skipped.length > 0) {
      output.warning(
        `Still missing: ${result.skipped.join(", ")} — re-run \`cmr meta init\` or use \`cmr meta set <key> <value>\``
      );
    }
  }

  return {
    filled: result.filled,
    inferred: result.inferred,
    skipped: result.skipped,
    metadata: parsed.data,
    saved,
  };
}

metaCommand
  .command("init")
  .description("Interactively populate missing metadata (description, tags, …)")
  .option("--important-only", "Only prompt for important fields", false)
  .option("--non-interactive", "Skip prompts; only apply inferences", false)
  .option("--dry-run", "Show what would be written without saving")
  .option("--json", "Output result as JSON")
  .action(
    async (options: {
      importantOnly?: boolean;
      nonInteractive?: boolean;
      dryRun?: boolean;
      json?: boolean;
    }) => {
      try {
        const r = await runMetaInit({
          importantOnly: options.importantOnly,
          nonInteractive: options.nonInteractive,
          dryRun: options.dryRun,
          silent: !!options.json,
        });

        if (options.json) {
          process.stdout.write(
            JSON.stringify(
              {
                mode: options.dryRun ? "dry-run" : "apply",
                filled: r.filled,
                inferred: r.inferred,
                skipped: r.skipped,
                metadata: r.metadata,
              },
              null,
              2
            ) + "\n"
          );
          return;
        }

        output.heading("Metadata Init");
        process.stdout.write("\n");

        if (options.dryRun) {
          output.info("Dry-run only. Re-run without --dry-run to persist.");
          process.stdout.write(JSON.stringify(r.metadata, null, 2) + "\n");
          return;
        }

        if (r.saved) output.success("meta.json updated");
      } catch (err) {
        output.error(err instanceof Error ? err.message : String(err));
        process.exit(1);
      }
    }
  );

metaCommand
  .command("get <key>")
  .description("Get a single metadata field value (dotted path, e.g. `cmr meta get description`)")
  .option("--json", "Output as raw JSON")
  .action(async (key: string, options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const { raw } = service.loadMetadataWithValidation();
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

metaCommand
  .command("set <key> <value>")
  .description(
    'Set a single metadata field non-interactively (e.g. `cmr meta set description "…"`)'
  )
  .action(async (key: string, value: string) => {
    const field = METADATA_FIELD_BY_KEY.get(key);
    if (!field) {
      output.error(`Unknown metadata field: ${key}`);
      const known = Array.from(METADATA_FIELD_BY_KEY.keys()).join(", ");
      process.stdout.write(`  ${icons.info} Known fields: ${known}\n`);
      process.exit(1);
    }

    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const service = new ConfigService(repoPath);
    const current = service.loadMetadata() ?? ({} as RepoMetadata);

    const applied = applyFieldAnswer(field, value);
    if ("error" in applied) {
      output.error(applied.error);
      process.exit(1);
    }

    const next = field.set(current, applied.value);
    const finalMeta: RepoMetadata = {
      ...next,
      createdAt: current.createdAt ?? new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };

    const parsed = RepoMetadataSchema.safeParse(finalMeta);
    if (!parsed.success) {
      output.error("Updated metadata failed schema validation");
      for (const issue of parsed.error.issues) {
        process.stdout.write(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}\n`);
      }
      process.exit(1);
    }

    service.saveMetadata(parsed.data);
    output.success(`Set ${field.label} (\`${field.key}\`)`);
  });

metaCommand
  .command("missing")
  .description("List metadata fields that are missing or empty")
  .option("--important-only", "Only list important fields", false)
  .option("--json", "Output as JSON")
  .action(async (options: { importantOnly?: boolean; json?: boolean }) => {
    const { listMissingFields } = await import("@chimera-lab/services");
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }
    const current = new ConfigService(repoPath).loadMetadata();
    const missing = listMissingFields(current, { onlyImportant: options.importantOnly });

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

    output.heading("Missing metadata");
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
    output.info("Run `cmr meta init` to fill them interactively.");
  });
