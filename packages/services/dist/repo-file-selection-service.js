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
import { GitClient } from "./git-client.js";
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
export class RepoFileSelectionService {
    gitClient;
    constructor(repoPath, gitClient) {
        this.repoPath = repoPath;
        this.gitClient = gitClient ?? new GitClient(repoPath);
    }
    repoPath;
    /**
     * List all files in the template that match any of the given glob patterns.
     * Patterns are matched against paths relative to templatePath.
     */
    listManagedTemplateFilesByGlobs(templatePath, patterns) {
        const allFiles = new Set();
        this.collectDirectoryFiles(templatePath, "", allFiles);
        const matched = new Set();
        for (const file of allFiles) {
            const normalized = this.normalizePath(file);
            if (patterns.some((pattern) => minimatch(normalized, pattern, { dot: true }))) {
                matched.add(normalized);
            }
        }
        return Array.from(matched).sort((a, b) => a.localeCompare(b));
    }
    listManagedTemplateFiles(templatePath) {
        const managedFiles = new Set();
        this.collectDirectoryFiles(templatePath, "", managedFiles);
        return Array.from(managedFiles).sort((left, right) => left.localeCompare(right));
    }
    listManagedTemplateEntries(templatePath) {
        return this.listManagedTemplateFiles(templatePath).map((file) => ({
            name: basename(file),
            path: dirname(file) === "." ? "." : dirname(file),
        }));
    }
    async listRepositoryFiles(options = {}) {
        const [files, submodulePaths] = await Promise.all([
            this.gitClient.listFiles(options),
            this.gitClient.getSubmodulePaths(),
        ]);
        return files.filter((file) => !this.isInsideSubmodule(file, submodulePaths));
    }
    getExtraRepositoryFiles(repoFiles, managedFiles) {
        const managedSet = new Set(managedFiles.map((file) => this.normalizePath(file)));
        return repoFiles
            .map((file) => this.normalizePath(file))
            .filter((file) => !managedSet.has(file))
            .sort((left, right) => left.localeCompare(right));
    }
    buildTemplateContentHash(templatePath, managedFiles) {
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
    normalizePath(filePath) {
        return filePath.split("\\").join("/");
    }
    collectDirectoryFiles(dirPath, relativePath, files) {
        const entries = readdirSync(dirPath, { withFileTypes: true });
        for (const entry of entries) {
            if (entry.name === ".git" || entry.name === ".chimera-lab") {
                continue;
            }
            const entryPath = join(dirPath, entry.name);
            const entryRelativePath = relativePath ? join(relativePath, entry.name) : entry.name;
            if (entry.isDirectory()) {
                this.collectDirectoryFiles(entryPath, entryRelativePath, files);
                continue;
            }
            files.add(this.normalizePath(entryRelativePath));
        }
    }
    isInsideSubmodule(filePath, submodulePaths) {
        const normalizedFilePath = this.normalizePath(filePath);
        return submodulePaths.some((submodulePath) => {
            const normalizedSubmodulePath = this.normalizePath(submodulePath);
            return (normalizedFilePath === normalizedSubmodulePath ||
                normalizedFilePath.startsWith(`${normalizedSubmodulePath}/`));
        });
    }
}
//# sourceMappingURL=repo-file-selection-service.js.map