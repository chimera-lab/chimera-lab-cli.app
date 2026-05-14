/**
 * Metadata prompt utility
 *
 * Centralized "ask user when missing" helper for repository metadata.
 *
 * - In interactive TTY sessions, prompts via inquirer for any missing
 *   important field that cannot be inferred.
 * - In non-TTY (CI) sessions, falls back to inferred values silently and
 *   emits a warn-once notice for any field still missing.
 * - Provides `warnMissingMetadata` for callers (renderers, validators)
 *   that want to nudge users toward `cmr meta init` without blocking.
 */

import inquirer from "inquirer";
import {
  METADATA_FIELDS,
  applyFieldAnswer,
  listMissingFields,
  type MetadataFieldContext,
  type MetadataFieldDefinition,
} from "@chimera-lab/services";
import type { RepoMetadata } from "@chimera-lab/core";
import { output, icons } from "./console.js";

/** Module-level dedup cache for warnings (one warning per key per process). */
const warnedKeys = new Set<string>();

export function resetMetadataWarnings(): void {
  warnedKeys.clear();
}

export function warnMissingMetadata(
  fieldKey: string,
  options: { source?: string; suggestion?: string } = {}
): void {
  if (warnedKeys.has(fieldKey)) return;
  warnedKeys.add(fieldKey);
  const field = METADATA_FIELDS.find((f) => f.key === fieldKey);
  const label = field?.label ?? fieldKey;
  const where = options.source ? ` while ${options.source}` : "";
  output.warning(`${label} (\`${fieldKey}\`) is missing${where}`);
  console.warn(
    `  ${icons.info} ${options.suggestion ?? "Run `cmr meta init` to fill it in interactively, or `cmr meta set " + fieldKey + ' "…"` to set it directly.'}`
  );
}

export interface PromptForMissingOptions {
  /** Skip prompting even when TTY (used by `--no-prompt`/`--yes`). */
  nonInteractive?: boolean;
  /** Limit prompts to important fields only. */
  onlyImportant?: boolean;
  /** Subset of field keys to consider; defaults to the full registry. */
  only?: string[];
  /** Pre-existing metadata to merge into. */
  current?: RepoMetadata | null;
  /** Repository context for inference. */
  context: MetadataFieldContext;
}

export interface PromptForMissingResult {
  metadata: RepoMetadata;
  filled: string[];
  inferred: string[];
  skipped: string[];
}

function isInteractive(): boolean {
  return Boolean(process.stdin.isTTY && process.stdout.isTTY);
}

export async function promptForMissingMetadata(
  options: PromptForMissingOptions
): Promise<PromptForMissingResult> {
  const current: RepoMetadata = options.current ?? {};
  let working = current;

  const candidates = listMissingFields(current, { onlyImportant: options.onlyImportant });
  const wanted = options.only
    ? candidates.filter((f) => options.only!.includes(f.key))
    : candidates;

  const inferred: string[] = [];
  const filled: string[] = [];
  const skipped: string[] = [];

  // First pass: apply inferences silently.
  const stillMissing: MetadataFieldDefinition<unknown>[] = [];
  for (const field of wanted) {
    const guess = field.infer?.(options.context);
    if (guess !== undefined && guess !== null && !(Array.isArray(guess) && guess.length === 0)) {
      working = field.set(working, guess);
      inferred.push(field.key);
    } else {
      stillMissing.push(field);
    }
  }

  if (stillMissing.length === 0) {
    return { metadata: working, filled, inferred, skipped };
  }

  const interactive = !options.nonInteractive && isInteractive();
  if (!interactive) {
    for (const field of stillMissing) skipped.push(field.key);
    return { metadata: working, filled, inferred, skipped };
  }

  output.heading("Missing metadata");
  process.stdout.write(`  ${icons.info} Press Enter to skip a field.\n`);
  process.stdout.write("\n");

  for (const field of stillMissing) {
    const answer = await inquirer.prompt<{ value: string }>([
      {
        type: "input",
        name: "value",
        message: `${field.label} — ${field.description}`,
      },
    ]);
    const raw = (answer.value ?? "").trim();
    if (raw.length === 0) {
      skipped.push(field.key);
      continue;
    }
    const result = applyFieldAnswer(field, raw);
    if ("error" in result) {
      output.error(result.error);
      skipped.push(field.key);
      continue;
    }
    working = field.set(working, result.value);
    filled.push(field.key);
  }

  return { metadata: working, filled, inferred, skipped };
}
