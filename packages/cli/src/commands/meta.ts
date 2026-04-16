/**
 * Meta command group
 *
 * Manage repository metadata (meta.json) explicitly.
 */

import { Command } from "commander";
import { basename } from "node:path";
import { SettingsService, getPathResolver } from "@chimera-lab/services";
import { RepoMetadataSchema, type RepoMetadata } from "@chimera-lab/core";
import { output, icons } from "../utils/console.js";

/**
 * Detect keys in raw data that are not defined in a Zod schema shape.
 */
function detectUnknownKeys(raw: unknown, schemaShape: Record<string, unknown>): string[] {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return [];
  const schemaKeys = new Set(Object.keys(schemaShape));
  return Object.keys(raw).filter(k => !schemaKeys.has(k));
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

const KNOWN_REPO_META_KEYS = new Set([
  "issues",
  "labels",
  "milestones",
]);

export const metaCommand = new Command("meta").description(
  "Metadata management"
);

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

export function inferRepoType(repoName: string): string {
  const parts = repoName.split(".");
  const suffix = parts.length > 1 ? parts[parts.length - 1] : undefined;
  const knownTypes = new Set([
    "topic",
    "project",
    "app",
    "package",
    "scaffold",
    "template",
    "overview",
  ]);

  return suffix && knownTypes.has(suffix) ? suffix : "";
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

    const service = new SettingsService(repoPath);
    const metadata = service.loadMetadata();

    if (options.json) {
      console.log(JSON.stringify(metadata ?? {}, null, 2));
      return;
    }

    output.heading("Repository Metadata");
    console.log();
    console.log(`  ${icons.bullet} Repository: ${basename(repoPath)}`);

    if (!metadata) {
      console.log(`  ${icons.info} No meta.json found`);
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

    console.log(`  ${icons.bullet} Template: ${String(repoTemplate ?? "(none)")}`);
    if (repoTemplateHash) {
      console.log(`  ${icons.bullet} Template hash: ${repoTemplateHash}`);
    }
    if (metadata.description) {
      console.log(`  ${icons.bullet} Description: ${metadata.description}`);
    }
    if (Array.isArray(metadata.tags) && metadata.tags.length > 0) {
      console.log(`  ${icons.bullet} Tags: ${metadata.tags.join(", ")}`);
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

    const service = new SettingsService(repoPath);
    const { validation, raw } = service.loadMetadataWithValidation();

    // Detect unknown top-level keys
    const repoMetaShapeKeys = RepoMetadataSchema.shape;
    const unknownKeys = detectUnknownKeys(raw, repoMetaShapeKeys).filter(
      k => !KNOWN_TOP_LEVEL_META_KEYS.has(k)
    );

    // Detect unknown keys in nested repo object
    const rawRecord = asRecord(raw);
    const rawRepo = rawRecord["repo"];
    const repoShape = RepoMetadataSchema.shape.repo.unwrap().shape;
    const unknownRepoKeys = detectUnknownKeys(rawRepo, repoShape).filter(
      k => !KNOWN_REPO_META_KEYS.has(k)
    );

    if (options.json) {
      console.log(JSON.stringify({
        valid: validation.valid,
        errors: validation.errors,
        unknownKeys,
        unknownRepoKeys,
      }, null, 2));
      process.exit(validation.valid ? 0 : 1);
    }

    output.heading("Metadata Validation");
    console.log();

    if (validation.valid) {
      output.success("meta.json is valid");
    } else {
      output.error("meta.json is invalid");
      for (const err of validation.errors) {
        const path = err.path ? `[${err.path}] ` : "";
        console.log(`  ${icons.bullet} ${path}${err.message}`);
      }
    }

    if (unknownKeys.length > 0) {
      console.log();
      output.warning(`Unknown top-level keys: ${unknownKeys.join(", ")}`);
      console.log(`  ${icons.info} These keys are not defined in the metadata schema`);
    }

    if (unknownRepoKeys.length > 0) {
      console.log();
      output.warning(`Unknown keys in repo: ${unknownRepoKeys.join(", ")}`);
      console.log(`  ${icons.info} These keys are not defined in the repo schema`);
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

    const service = new SettingsService(repoPath);
    const current = service.loadMetadata() ?? ({} as RepoMetadata);
    const settings = service.loadSettings() ?? {};

    const now = new Date().toISOString();
    const repoName = basename(repoPath);
    const currentRepo = asRecord(current.repo);

    // Infer project from path or name prefix
    const existingProject = typeof currentRepo["project"] === "string" ? currentRepo["project"] : undefined;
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
          settings.template ??
          (typeof currentRepo["template"] === "string" || currentRepo["template"] === null
            ? currentRepo["template"]
            : null),
        ...(inferredProject ? { project: inferredProject } : {}),
      },
      createdAt: current.createdAt ?? now,
      updatedAt: now,
    };

    const parsed = RepoMetadataSchema.safeParse(inferred);
    if (!parsed.success) {
      output.error("Inferred metadata failed schema validation");
      for (const issue of parsed.error.issues) {
        console.log(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}`);
      }
      process.exit(1);
    }

    if (options.json) {
      console.log(
        JSON.stringify(
          {
            mode: options.apply ? "apply" : "dry-run",
            metadata: parsed.data,
          },
          null,
          2
        )
      );
      if (options.apply) {
        service.saveMetadata(parsed.data);
      }
      return;
    }

    output.heading("Metadata Inference");
    console.log();
    console.log(`  ${icons.bullet} Mode: ${options.apply ? "apply" : "dry-run"}`);
    console.log(`  ${icons.bullet} Repository: ${repoName}`);
    console.log(
      `  ${icons.bullet} Inferred repo.type: ${String(asRecord(parsed.data.repo)["type"] ?? "")}`
    );
    console.log(
      `  ${icons.bullet} Inferred repo.template: ${String(asRecord(parsed.data.repo)["template"] ?? "")}`
    );
    console.log(
      `  ${icons.bullet} Inferred repo.project: ${String(asRecord(parsed.data.repo)["project"] ?? "")}`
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
      const answer = await new Promise<string>(resolve => rl.question("  Are you sure? [y/N] ", resolve));
      rl.close();
      if (answer.toLowerCase() !== "y") {
        output.info("Cancelled");
        return;
      }
    }

    const service = new SettingsService(repoPath);
    service.saveMetadata({} as RepoMetadata);
    output.success("Reset meta.json to defaults");

    if (options.infer) {
      const settings = service.loadSettings() ?? {};
      const now = new Date().toISOString();
      const repoName = basename(repoPath);

      const inferred: RepoMetadata = {
        repo: {
          name: repoName,
          type: inferRepoType(repoName),
          template: settings.template ?? null,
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
          console.log(`  ${icons.bullet} [${issue.path.join(".")}] ${issue.message}`);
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

    const service = new SettingsService(repoPath);
    const expanded = service.expandMetadata();

    if (options.dryRun) {
      console.log(JSON.stringify(expanded, null, 2));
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

    const service = new SettingsService(repoPath);
    const current = service.loadMetadata();

    if (!current) {
      output.warning("No meta.json found");
      return;
    }

    const minimized = service.minimizeMetadata(current);

    if (options.dryRun) {
      console.log(JSON.stringify(minimized, null, 2));
    } else {
      service.saveMetadata(minimized as RepoMetadata);
      output.success("Minimized meta.json");
    }
  });
