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
import { type MetadataFieldContext } from "@chimera-lab/services";
import type { RepoMetadata } from "@chimera-lab/core";
export declare function resetMetadataWarnings(): void;
export declare function warnMissingMetadata(fieldKey: string, options?: {
    source?: string;
    suggestion?: string;
}): void;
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
export declare function promptForMissingMetadata(options: PromptForMissingOptions): Promise<PromptForMissingResult>;
//# sourceMappingURL=metadata-prompt.d.ts.map