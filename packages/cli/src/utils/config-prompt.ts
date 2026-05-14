/**
 * Settings prompt utility
 *
 * Counterpart of `metadata-prompt.ts` for `.chimera-lab/settings.json`.
 *
 * - In interactive TTY sessions, prompts via inquirer for any missing
 *   important field within the requested scope (org / repo / both).
 * - In non-TTY (CI) sessions, returns the original document untouched
 *   and reports skipped keys to the caller.
 * - Provides `warnMissingSetting` for callers (the var renderer in
 *   particular) that want to nudge users without blocking.
 */

import inquirer from "inquirer";
import {
  SETTINGS_FIELDS,
  applySettingsFieldAnswer,
  isImportantSettingsKey,
  listMissingSettings,
  type SettingsFieldDefinition,
} from "@chimera-lab/services";
import type { RepoConfig } from "@chimera-lab/core";
import { output, icons } from "./console.js";

const warnedKeys = new Set<string>();

export function resetSettingsWarnings(): void {
  warnedKeys.clear();
}

/**
 * Emit a one-time notice for a missing settings key. Caller is expected
 * to only invoke this when the key is meaningfully important (use
 * `isImportantSettingsKey` for the check).
 */
export function warnMissingSetting(
  key: string,
  options: { source?: string; suggestion?: string } = {}
): void {
  if (warnedKeys.has(key)) return;
  warnedKeys.add(key);
  const field = SETTINGS_FIELDS.find(f => f.key === key);
  const label = field?.label ?? key;
  const where = options.source ? ` while ${options.source}` : "";
  output.warning(`${label} (\`${key}\`) is missing${where}`);
  console.warn(
    `  ${icons.info} ${options.suggestion ?? "Run `cmr config init` to fill it interactively, or `cmr config set " + key + " \"…\"` to set it directly."}`
  );
}

/**
 * Conditional warn — silently no-ops when `key` is not registered as an
 * important settings field. Convenient for the var-resolution loop.
 */
export function maybeWarnMissingSetting(
  key: string,
  options: { source?: string } = {}
): void {
  if (!isImportantSettingsKey(key)) return;
  warnMissingSetting(key, options);
}

export interface PromptForMissingSettingsOptions {
  onlyImportant?: boolean;
  only?: string[];
  nonInteractive?: boolean;
  current?: RepoConfig | null;
}

export interface PromptForMissingSettingsResult {
  settings: RepoConfig;
  filled: string[];
  skipped: string[];
}

function isInteractive(): boolean {
  return Boolean(process.stdin.isTTY && process.stdout.isTTY);
}

export async function promptForMissingSettings(
  options: PromptForMissingSettingsOptions
): Promise<PromptForMissingSettingsResult> {
  const current: RepoConfig = (options.current ?? {});
  let working = current;

  const candidates = listMissingSettings(current, {
    onlyImportant: options.onlyImportant,
  });
  const wanted: SettingsFieldDefinition<unknown>[] = options.only
    ? candidates.filter(f => options.only!.includes(f.key))
    : candidates;

  const filled: string[] = [];
  const skipped: string[] = [];

  if (wanted.length === 0) {
    return { settings: working, filled, skipped };
  }

  const interactive = !options.nonInteractive && isInteractive();
  if (!interactive) {
    for (const f of wanted) skipped.push(f.key);
    return { settings: working, filled, skipped };
  }

  output.heading("Missing settings");
  process.stdout.write(`  ${icons.info} Press Enter to skip a field.\n`);
  process.stdout.write("\n");

  for (const field of wanted) {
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
    const result = applySettingsFieldAnswer(field, raw);
    if ("error" in result) {
      output.error(result.error);
      skipped.push(field.key);
      continue;
    }
    working = field.set(working, result.value);
    filled.push(field.key);
  }

  return { settings: working, filled, skipped };
}
