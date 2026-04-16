/**
 * Repository file selection service.
 *
 * Centralizes template-managed file discovery and git-aware repository file
 * listing so cmr repo commands do not reimplement traversal logic.
 */

import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { createHash } from "node:crypto";
import { minimatch } from "minimatch";
import { GitClient, type GitListFilesOptions } from "./git-client.js";

export const DEFAULT_TEMPLATE_FILES = [
  "README.md",
  "CHANGELOG.md",
  "CONTRIBUTING.md",
  "CODE_OF_CONDUCT.md",
  "SECURITY.md",
  "SUPPORT.md",
  "LICENSE",
  "Makefile",
  ".gitignore",
  ".editorconfig",
];

export const DEFAULT_TEMPLATE_DIRS = [".github", "docs"];

/**
 * Glob patterns for files managed by the template beyond the explicit file/dir lists.
 * Mirrors Python DEFAULT_PATTERNS from utils/patterns.py.
 */
export const DEFAULT_TEMPLATE_PATTERNS = [
  "**/*.agent.md",
  "**/*.prompt.md",
  "**/*.knowledge.md",
  ".github/skills/*/*.md",
  ".chimera-lab/skills/*/*.md",
];

export interface RepoFileSelectionGitClient {
  listFiles(options?: GitListFilesOptions): Promise<string[]>;
  getSubmodulePaths(): Promise<string[]>;
}

export class RepoFileSelectionService {
  private readonly gitClient: RepoFileSelectionGitClient;

  constructor(repoPath: string, gitClient?: RepoFileSelectionGitClient) {
    this.repoPath = repoPath;
    this.gitClient = gitClient ?? new GitClient(repoPath);
  }

  private readonly repoPath: string;

  /**
   * List all files in the template that match any of the given glob patterns.
   * Patterns are matched against paths relative to templatePath.
   */
  listManagedTemplateFilesByGlobs(templatePath: string, patterns: string[]): string[] {
    const allFiles = new Set<string>();
    this.collectDirectoryFiles(templatePath, "", allFiles);

    const matched = new Set<string>();
    for (const file of allFiles) {
      const normalized = this.normalizePath(file);
      if (patterns.some((pattern) => minimatch(normalized, pattern, { dot: true }))) {
        matched.add(normalized);
      }
    }

    return Array.from(matched).sort((a, b) => a.localeCompare(b));
  }

  listManagedTemplateFiles(
    templatePath: string,
    templateFiles: string[] = DEFAULT_TEMPLATE_FILES,
    templateDirs: string[] = DEFAULT_TEMPLATE_DIRS,
    extraPatterns: string[] = DEFAULT_TEMPLATE_PATTERNS
  ): string[] {
    const managedFiles = new Set<string>();

    for (const file of templateFiles) {
      const fullPath = join(templatePath, file);
      if (existsSync(fullPath) && statSync(fullPath).isFile()) {
        managedFiles.add(this.normalizePath(file));
      }
    }

    for (const dir of templateDirs) {
      const dirPath = join(templatePath, dir);
      if (!existsSync(dirPath) || !statSync(dirPath).isDirectory()) {
        continue;
      }

      this.collectDirectoryFiles(dirPath, dir, managedFiles);
    }

    if (extraPatterns.length > 0) {
      for (const file of this.listManagedTemplateFilesByGlobs(templatePath, extraPatterns)) {
        managedFiles.add(file);
      }
    }

    return Array.from(managedFiles).sort((left, right) => left.localeCompare(right));
  }

  listManagedTemplateEntries(
    templatePath: string,
    templateFiles: string[] = DEFAULT_TEMPLATE_FILES,
    templateDirs: string[] = DEFAULT_TEMPLATE_DIRS,
    extraPatterns: string[] = DEFAULT_TEMPLATE_PATTERNS
  ): Array<{ name: string; path: string }> {
    return this.listManagedTemplateFiles(templatePath, templateFiles, templateDirs, extraPatterns).map((file) => ({
      name: basename(file),
      path: dirname(file) === "." ? "." : dirname(file),
    }));
  }

  async listRepositoryFiles(options: GitListFilesOptions = {}): Promise<string[]> {
    const [files, submodulePaths] = await Promise.all([
      this.gitClient.listFiles(options),
      this.gitClient.getSubmodulePaths(),
    ]);

    return files.filter((file) => !this.isInsideSubmodule(file, submodulePaths));
  }

  getExtraRepositoryFiles(repoFiles: string[], managedFiles: string[]): string[] {
    const managedSet = new Set(managedFiles.map((file) => this.normalizePath(file)));
    return repoFiles
      .map((file) => this.normalizePath(file))
      .filter((file) => !managedSet.has(file))
      .sort((left, right) => left.localeCompare(right));
  }

  buildTemplateContentHash(templatePath: string, managedFiles?: string[]): string | null {
    const files = managedFiles ?? this.listManagedTemplateFiles(templatePath);
    if (files.length === 0) {
      return null;
    }

    const hash = createHash("sha256");
    for (const file of files) {
      const fullPath = join(templatePath, file);
      if (!existsSync(fullPath) || !statSync(fullPath).isFile()) {
        continue;
      }

      hash.update(file);
      hash.update("\0");
      hash.update(readFileSync(fullPath));
      hash.update("\0");
    }

    return hash.digest("hex");
  }

  normalizePath(filePath: string): string {
    return filePath.split("\\").join("/");
  }

  private collectDirectoryFiles(dirPath: string, relativePath: string, files: Set<string>): void {
    const entries = readdirSync(dirPath, { withFileTypes: true });

    for (const entry of entries) {
      const entryPath = join(dirPath, entry.name);
      const entryRelativePath = relativePath ? join(relativePath, entry.name) : entry.name;

      if (entry.isDirectory()) {
        this.collectDirectoryFiles(entryPath, entryRelativePath, files);
        continue;
      }

      files.add(this.normalizePath(entryRelativePath));
    }
  }

  private isInsideSubmodule(filePath: string, submodulePaths: string[]): boolean {
    const normalizedFilePath = this.normalizePath(filePath);
    return submodulePaths.some((submodulePath) => {
      const normalizedSubmodulePath = this.normalizePath(submodulePath);
      return (
        normalizedFilePath === normalizedSubmodulePath ||
        normalizedFilePath.startsWith(`${normalizedSubmodulePath}/`)
      );
    });
  }
}
