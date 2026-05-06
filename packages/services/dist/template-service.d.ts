/**
 * Template Service
 *
 * Template discovery, manifest loading, and file operations.
 */
import { type TemplateManifest, type ValidationRulesConfig, type RepoSuffix } from "@chimera-lab/core";
/**
 * Template detection result
 */
export interface TemplateDetectionResult {
    /** Detected template name */
    templateName: string | null;
    /** Path to template repository */
    templatePath: string | null;
    /** Template manifest if found */
    manifest: TemplateManifest | null;
}
/**
 * Template validation result
 */
export interface TemplateValidationResult {
    /** Whether validation passed */
    isValid: boolean;
    /** Files missing from repository */
    missingFiles: string[];
    /** Files that differ from template */
    outdatedFiles: string[];
    /** Extra files not in template */
    extraFiles: string[];
}
/**
 * Template operation result
 */
export interface TemplateOperationResult {
    /** Files that were reset/added */
    resetFiles: string[];
    /** Files that were added */
    addedFiles: string[];
    /** Files that were updated */
    updatedFiles: string[];
    /** Files that were skipped */
    skippedFiles: string[];
    /** Files that were deleted (removed from template) */
    deletedFiles: string[];
}
/**
 * Apply options
 */
export interface TemplateApplyOptions {
    /** Dry run mode */
    dryRun?: boolean;
    /** Overwrite existing files */
    overwrite?: boolean;
    /** Glob pattern to restrict which managed files are processed (reset only) */
    pattern?: string;
    /** Delete repo files that were removed from template (upgrade only) */
    delete?: boolean;
    /** Allowlist of specific file paths to process (for interactive mode) */
    files?: string[];
}
/**
 * Full status of a repository relative to its template
 */
export interface TemplateStatusResult {
    /** Template name */
    templateName: string;
    /** Path to template directory */
    templatePath: string;
    /** Tracked branch from .gitmodules (null if not a submodule) */
    branch: string | null;
    /** Hash saved in meta.json (last applied) */
    localHash: string | null;
    /** Current hash of the template directory */
    upstreamHash: string | null;
    /** Whether localHash matches upstreamHash */
    isUpToDate: boolean;
    /** Whether the template has a manifest.json */
    manifestPresent: boolean;
    /** Number of managed files in the template */
    managedFileCount: number;
    /** Number of files that differ between template and repository */
    divergedFileCount: number; /** Number of managed files that contain pending directives */
    unresolvedFileCount: number;
}
/**
 * Pending changes between repository and template (check-only, no writes)
 */
export interface TemplateCheckResult {
    /** Whether any pending changes were detected */
    hasUpdates: boolean;
    /** Files present in template but missing from repository */
    addableFiles: string[];
    /** Files present in both but with differing content */
    updatableFiles: string[];
    /** Files in repository managed-candidates no longer in template */
    deletableFiles: string[];
    /** Current local hash of the template (HEAD or content-hash) */
    localHash: string | null;
    /** Remote hash fetched from origin (null if not a git repo or fetch failed) */
    upstreamHash: string | null;
}
/**
 * Template Service
 */
export declare class TemplateService {
    private readonly orgPath;
    constructor(orgPath: string);
    /**
     * Detect template for a repository
     */
    detect(repoPath: string): TemplateDetectionResult;
    /**
     * Read an explicitly installed template reference, including fake templates.
     */
    readInstalledTemplateName(repoPath: string): string | null;
    private detectTemplateFromSuffix;
    /**
     * Find template repository path
     */
    findTemplatePath(templateName: string): string | null;
    /**
     * Load template manifest
     */
    loadManifest(templatePath: string): TemplateManifest | null;
    /**
     * Get validation rules from template
     */
    getValidationRules(templatePath: string): ValidationRulesConfig | null;
    /**
     * List available templates
     *
     * Discovers templates by scanning the known template directories (template.topic/
     * and .templates/) for subdirectories ending in ".template", then falls back to
     * SUFFIX_TO_TEMPLATE entries located at the org root. This ensures templates that
     * have no corresponding repo-type suffix (e.g. laravel_app.template) are included.
     */
    listTemplates(): Array<{
        name: string;
        path: string;
    }>;
    /**
     * List managed files available from a template.
     */
    listTemplateFiles(templatePath: string): Array<{
        name: string;
        path: string;
    }>;
    /**
     * Get template for suffix
     */
    getTemplateForSuffix(suffix: RepoSuffix): string | undefined;
    /**
     * Validate repository against template
     */
    validate(repoPath: string, templatePath: string): Promise<TemplateValidationResult>;
    /**
     * Reset repository files from template
     */
    reset(repoPath: string, templatePath: string, options?: TemplateApplyOptions): TemplateOperationResult;
    /**
     * Apply template updates to repository (only add/update changed files).
     * Use `checkUpdates` to preview pending changes before calling this.
     * Respects manifest.files when present (manifest-aware managed file list).
     */
    upgrade(repoPath: string, templatePath: string, options?: TemplateApplyOptions): TemplateOperationResult;
    resolveTemplateHash(templatePath: string): Promise<string | null>;
    /**
     * Apply template with manifest and variable substitution
     */
    apply(repoPath: string, templatePath: string, options?: TemplateApplyOptions): TemplateOperationResult;
    /**
     * Check if two files have matching content
     */
    private filesMatch;
    /**
     * Calculate file hash
     */
    private fileHash;
    /**
     * Get the canonical list of managed files for a template.
     * Uses manifest.files when present (targets only); otherwise discovers via filesystem defaults.
     */
    private getManagedFiles;
    /**
     * Read the templateHash saved in meta.json (last applied hash).
     */
    private readTemplateHashFromMeta;
    /**
     * Determine whether a managed file should be scanned for unresolved placeholders.
     * Files marked as mode:"copy" in the manifest are skipped (binary content).
     */
    private isRenderMode;
    /**
     * Count pending directives in a file's content.
     * Returns the number of matches found.
     */
    private countUnresolvedPlaceholders;
    /**
     * Get the full status of a repository relative to its template.
     * Shows local hash (last applied), current template hash, branch, and diverged file count.
     */
    getStatus(repoPath: string, templateName: string, templatePath: string): Promise<TemplateStatusResult>;
    /**
     * Check for pending updates between repository and template (read-only, no file writes).
     * Fetches the template remote when the template is a git repository/submodule.
     * Returns lists of addable, updatable, and deletable files.
     */
    checkUpdates(repoPath: string, templatePath: string): Promise<TemplateCheckResult>;
}
//# sourceMappingURL=template-service.d.ts.map