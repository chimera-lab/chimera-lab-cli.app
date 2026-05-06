/**
 * Settings Service
 *
 * Load and manage repository settings with Zod validation.
 */
import { type RepoSettings, type RepoMetadata } from "@chimera-lab/core";
/**
 * Validation result for settings/metadata
 */
export interface ValidationResult {
    valid: boolean;
    errors: Array<{
        path: string;
        message: string;
    }>;
}
/**
 * Load result with validation info
 */
export interface LoadResult<T> {
    data: T | null;
    validation: ValidationResult;
    raw?: unknown;
}
/**
 * Settings Service
 */
export declare class SettingsService {
    private static readonly settingsCache;
    private static readonly metadataCache;
    private readonly repoPath;
    constructor(repoPath: string);
    /**
     * Get settings directory path
     */
    getSettingsDir(): string;
    /**
     * Check if settings directory exists
     */
    hasSettingsDir(): boolean;
    /**
     * Ensure settings directory exists
     */
    ensureSettingsDir(): void;
    /**
     * Load repository settings
     */
    loadSettings(): RepoSettings | null;
    /**
     * Load repository settings with validation info
     */
    loadSettingsWithValidation(): LoadResult<RepoSettings>;
    private loadFromPath;
    /**
     * Format JSON I/O error to ValidationResult
     */
    private formatJsonIoError;
    /**
     * Save repository settings
     */
    saveSettings(settings: RepoSettings): void;
    /**
     * Load repository metadata
     */
    loadMetadata(): RepoMetadata | null;
    /**
     * Load repository metadata with validation info
     */
    loadMetadataWithValidation(): LoadResult<RepoMetadata>;
    /**
     * Save repository metadata
     */
    saveMetadata(metadata: RepoMetadata): void;
    /**
     * Clear settings and metadata cache entries for this repository.
     */
    clearCache(): void;
    /**
     * Get a specific setting value
     */
    getSetting<K extends keyof RepoSettings>(key: K): RepoSettings[K] | undefined;
    /**
     * Update a specific setting value
     */
    updateSetting<K extends keyof RepoSettings>(key: K, value: RepoSettings[K]): void;
    /**
     * Get validation rules from settings
     */
    getValidationConfig(): RepoSettings["validation"] | undefined;
    /**
     * Get disabled rules
     */
    getDisabledRules(): string[];
    /**
     * Validate both settings and metadata files
     */
    validate(): {
        settings: ValidationResult;
        metadata: ValidationResult;
    };
    /**
     * Expand metadata with all default values
     */
    expandMetadata(): RepoMetadata;
    /**
     * Minimize settings (remove null/empty/default values)
     */
    minimizeSettings(settings: RepoSettings): Partial<RepoSettings>;
    /**
     * Minimize metadata (remove empty values)
     */
    minimizeMetadata(metadata: RepoMetadata): Partial<RepoMetadata>;
    /**
     * Get header prompt from LLM settings
     */
    getHeaderPrompt(headerName: string): string | undefined;
}
//# sourceMappingURL=settings-service.d.ts.map