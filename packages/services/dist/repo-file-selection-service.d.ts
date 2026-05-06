/**
 * Repository file selection service.
 *
 * Centralizes template-managed file discovery and git-aware repository file
 * listing so cmr repo commands do not reimplement traversal logic.
 */
import { type GitListFilesOptions } from "./git-client.js";
export declare const DEFAULT_TEMPLATE_FILES: string[];
export declare const DEFAULT_TEMPLATE_DIRS: string[];
/**
 * Glob patterns for files managed by the template beyond the explicit file/dir lists.
 * Mirrors Python DEFAULT_PATTERNS from utils/patterns.py.
 */
export declare const DEFAULT_TEMPLATE_PATTERNS: string[];
export interface RepoFileSelectionGitClient {
    listFiles(options?: GitListFilesOptions): Promise<string[]>;
    getSubmodulePaths(): Promise<string[]>;
}
export declare class RepoFileSelectionService {
    private readonly gitClient;
    constructor(repoPath: string, gitClient?: RepoFileSelectionGitClient);
    private readonly repoPath;
    /**
     * List all files in the template that match any of the given glob patterns.
     * Patterns are matched against paths relative to templatePath.
     */
    listManagedTemplateFilesByGlobs(templatePath: string, patterns: string[]): string[];
    listManagedTemplateFiles(templatePath: string): string[];
    listManagedTemplateEntries(templatePath: string): Array<{
        name: string;
        path: string;
    }>;
    listRepositoryFiles(options?: GitListFilesOptions): Promise<string[]>;
    getExtraRepositoryFiles(repoFiles: string[], managedFiles: string[]): string[];
    buildTemplateContentHash(templatePath: string, managedFiles?: string[]): string | null;
    normalizePath(filePath: string): string;
    private collectDirectoryFiles;
    private isInsideSubmodule;
}
//# sourceMappingURL=repo-file-selection-service.d.ts.map