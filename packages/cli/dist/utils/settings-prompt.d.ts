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
import type { RepoSettings } from "@chimera-lab/core";
export declare function resetSettingsWarnings(): void;
/**
 * Emit a one-time notice for a missing settings key. Caller is expected
 * to only invoke this when the key is meaningfully important (use
 * `isImportantSettingsKey` for the check).
 */
export declare function warnMissingSetting(key: string, options?: {
    source?: string;
    suggestion?: string;
}): void;
/**
 * Conditional warn — silently no-ops when `key` is not registered as an
 * important settings field. Convenient for the var-resolution loop.
 */
export declare function maybeWarnMissingSetting(key: string, options?: {
    source?: string;
}): void;
export interface PromptForMissingSettingsOptions {
    onlyImportant?: boolean;
    only?: string[];
    nonInteractive?: boolean;
    current?: RepoSettings | null;
}
export interface PromptForMissingSettingsResult {
    settings: RepoSettings;
    filled: string[];
    skipped: string[];
}
export declare function promptForMissingSettings(options: PromptForMissingSettingsOptions): Promise<PromptForMissingSettingsResult>;
//# sourceMappingURL=settings-prompt.d.ts.map