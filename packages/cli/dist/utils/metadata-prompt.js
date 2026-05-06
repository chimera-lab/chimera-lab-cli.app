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
import { METADATA_FIELDS, applyFieldAnswer, listMissingFields, } from "@chimera-lab/services";
import { output, icons } from "./console.js";
/** Module-level dedup cache for warnings (one warning per key per process). */
const warnedKeys = new Set();
export function resetMetadataWarnings() {
    warnedKeys.clear();
}
export function warnMissingMetadata(fieldKey, options = {}) {
    if (warnedKeys.has(fieldKey))
        return;
    warnedKeys.add(fieldKey);
    const field = METADATA_FIELDS.find(f => f.key === fieldKey);
    const label = field?.label ?? fieldKey;
    const where = options.source ? ` while ${options.source}` : "";
    output.warning(`${label} (\`${fieldKey}\`) is missing${where}`);
    console.warn(`  ${icons.info} ${options.suggestion ?? "Run `cmr meta init` to fill it in interactively, or `cmr meta set " + fieldKey + " \"…\"` to set it directly."}`);
}
function isInteractive() {
    return Boolean(process.stdin.isTTY && process.stdout.isTTY);
}
export async function promptForMissingMetadata(options) {
    const current = (options.current ?? {});
    let working = current;
    const candidates = listMissingFields(current, { onlyImportant: options.onlyImportant });
    const wanted = options.only
        ? candidates.filter(f => options.only.includes(f.key))
        : candidates;
    const inferred = [];
    const filled = [];
    const skipped = [];
    // First pass: apply inferences silently.
    const stillMissing = [];
    for (const field of wanted) {
        const guess = field.infer?.(options.context);
        if (guess !== undefined && guess !== null && !(Array.isArray(guess) && guess.length === 0)) {
            working = field.set(working, guess);
            inferred.push(field.key);
        }
        else {
            stillMissing.push(field);
        }
    }
    if (stillMissing.length === 0) {
        return { metadata: working, filled, inferred, skipped };
    }
    const interactive = !options.nonInteractive && isInteractive();
    if (!interactive) {
        for (const field of stillMissing)
            skipped.push(field.key);
        return { metadata: working, filled, inferred, skipped };
    }
    output.heading("Missing metadata");
    console.log(`  ${icons.info} Press Enter to skip a field.`);
    console.log();
    for (const field of stillMissing) {
        const answer = await inquirer.prompt([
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
//# sourceMappingURL=metadata-prompt.js.map