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

    console.log(`  ${icons.bullet} Template: ${String(repoTemplate ?? "(none)")}`);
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
    const validation = service.loadMetadataWithValidation().validation;

    if (options.json) {
      console.log(JSON.stringify(validation, null, 2));
      process.exit(validation.valid ? 0 : 1);
    }

    output.heading("Metadata Validation");
    console.log();

    if (validation.valid) {
      output.success("meta.json is valid");
      return;
    }

    output.error("meta.json is invalid");
    for (const err of validation.errors) {
      const path = err.path ? `[${err.path}] ` : "";
      console.log(`  ${icons.bullet} ${path}${err.message}`);
    }
    process.exit(1);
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

    if (options.apply) {
      service.saveMetadata(parsed.data);
      output.success("meta.json updated");
    } else {
      output.info("Dry-run only. Use --apply to persist inferred metadata");
    }
  });
