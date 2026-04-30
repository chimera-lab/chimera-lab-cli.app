/**
 * Template Service
 *
 * Template discovery, manifest loading, and file operations.
 */

import {
  existsSync,
  readFileSync,
  readdirSync,
  copyFileSync,
  mkdirSync,
  statSync,
  rmSync,
} from "node:fs";
import { join, basename, dirname, relative } from "node:path";
import { createHash } from "node:crypto";
import { minimatch } from "minimatch";
import {
  TemplateManifestSchema,
  ValidationRulesConfigSchema,
  type TemplateManifest,
  type ValidationRulesConfig,
  type RepoSuffix,
} from "@chimera-lab/core";
import {
  DEFAULT_TEMPLATE_DIRS,
  DEFAULT_TEMPLATE_FILES,
  RepoFileSelectionService,
} from "./repo-file-selection-service.js";
import { GitClient } from "./git-client.js";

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
  divergedFileCount: number;  /** Number of managed files that contain pending directives */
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
 * Suffix to template mapping
 */
const SUFFIX_TO_TEMPLATE: Record<RepoSuffix, string> = {
  ".topic": "topic.template",
  ".project": "project.template",
  ".app": "app.template",
  ".package": "package.template",
  ".scaffold": "scaffold.template",
  ".template": "repository.template",
  ".overview": "overview.template",
  ".diy": "diy.template",
  ".org": "org.template",
};

/**
 * Files to always copy from template
 */
const TEMPLATE_FILES = DEFAULT_TEMPLATE_FILES;

/**
 * Directories to sync from template
 */
const TEMPLATE_DIRS = DEFAULT_TEMPLATE_DIRS;

/**
 * Template Service
 */
export class TemplateService {
  private readonly orgPath: string;

  constructor(orgPath: string) {
    this.orgPath = orgPath;
  }

  /**
   * Detect template for a repository
   */
  detect(repoPath: string): TemplateDetectionResult {
    const repoName = basename(repoPath);
    const templateName = this.readInstalledTemplateName(repoPath) ?? this.detectTemplateFromSuffix(repoName);

    if (!templateName) {
      return { templateName: null, templatePath: null, manifest: null };
    }

    // If .chimera-lab/.template exists as an empty/unpopulated directory (submodule not initialised),
    // do not fall through to the org-level template — that would produce misleading results.
    const localTemplateSub = join(repoPath, ".chimera-lab", ".template");
    if (existsSync(localTemplateSub)) {
      try {
        const stat = statSync(localTemplateSub);
        if (stat.isDirectory()) {
          // A populated git submodule always contains a HEAD file or a .git file/dir
          const isGitRepo =
            existsSync(join(localTemplateSub, "HEAD")) ||
            existsSync(join(localTemplateSub, ".git"));
          if (!isGitRepo) {
            // Submodule directory exists but is empty/unpopulated
            return { templateName, templatePath: null, manifest: null };
          }
          // Use the populated local submodule as template path
          const manifest = this.loadManifest(localTemplateSub);
          return { templateName, templatePath: localTemplateSub, manifest };
        }
      } catch {
        // Ignore stat errors — fall through to normal resolution
      }
    }

    // Find template path in org
    const templatePath = this.findTemplatePath(templateName);
    if (!templatePath) {
      return { templateName, templatePath: null, manifest: null };
    }

    // Load manifest
    const manifest = this.loadManifest(templatePath);

    return { templateName, templatePath, manifest };
  }

  /**
   * Read an explicitly installed template reference, including fake templates.
   */
  readInstalledTemplateName(repoPath: string): string | null {
    const templateRefPath = join(repoPath, ".chimera-lab", ".template");

    if (existsSync(templateRefPath)) {
      try {
        const templateRef = readFileSync(templateRefPath, "utf-8").trim();
        if (templateRef.length > 0) {
          return templateRef;
        }
      } catch {
        // If .template is a directory/submodule, fall back to settings-based reference.
      }
    }

    // Read from meta.json → repo.template (Python baseline, source of truth)
    const metaPath = join(repoPath, ".chimera-lab", "meta.json");
    if (existsSync(metaPath)) {
      try {
        const raw: unknown = JSON.parse(readFileSync(metaPath, "utf-8"));
        if (typeof raw === "object" && raw !== null) {
          const repo = (raw as Record<string, unknown>).repo;
          if (
            typeof repo === "object" &&
            repo !== null &&
            "template" in repo &&
            typeof (repo as Record<string, unknown>).template === "string" &&
            ((repo as Record<string, unknown>).template as string).trim().length > 0
          ) {
            return ((repo as Record<string, unknown>).template as string).trim();
          }
        }
      } catch {
        // Ignore malformed meta.json
      }
    }

    return null;
  }

  private detectTemplateFromSuffix(repoName: string): string | null {
    for (const [suffix, template] of Object.entries(SUFFIX_TO_TEMPLATE)) {
      if (repoName.endsWith(suffix)) {
        return template;
      }
    }

    return null;
  }

  /**
   * Find template repository path
   */
  findTemplatePath(templateName: string): string | null {
    // Look in org root
    const directPath = join(this.orgPath, templateName);
    if (existsSync(directPath)) {
      return directPath;
    }

    // Look in template.topic (organization default layout)
    const topicPath = join(this.orgPath, "template.topic", templateName);
    if (existsSync(topicPath)) {
      return topicPath;
    }

    // Look in .templates directory
    const templatesPath = join(this.orgPath, ".templates", templateName);
    if (existsSync(templatesPath)) {
      return templatesPath;
    }

    return null;
  }

  /**
   * Load template manifest
   */
  loadManifest(templatePath: string): TemplateManifest | null {
    const manifestPath = join(templatePath, "manifest.json");
    if (!existsSync(manifestPath)) {
      return null;
    }

    try {
      const content = readFileSync(manifestPath, "utf-8");
      const raw: unknown = JSON.parse(content);
      const parsed = TemplateManifestSchema.safeParse(raw);
      return parsed.success ? parsed.data : null;
    } catch {
      return null;
    }
  }

  /**
   * Get validation rules from template
   */
  getValidationRules(templatePath: string): ValidationRulesConfig | null {
    const manifest = this.loadManifest(templatePath);
    if (!manifest?.validation) {
      return null;
    }

    const parsed = ValidationRulesConfigSchema.safeParse(manifest.validation);
    return parsed.success ? parsed.data : null;
  }

  /**
   * List available templates
   *
   * Discovers templates by scanning the known template directories (template.topic/
   * and .templates/) for subdirectories ending in ".template", then falls back to
   * SUFFIX_TO_TEMPLATE entries located at the org root. This ensures templates that
   * have no corresponding repo-type suffix (e.g. laravel_app.template) are included.
   */
  listTemplates(): Array<{ name: string; path: string }> {
    const seen = new Set<string>();
    const templates: Array<{ name: string; path: string }> = [];

    // Scan known template container directories
    const searchDirs = [
      join(this.orgPath, "template.topic"),
      join(this.orgPath, ".templates"),
    ];

    for (const searchDir of searchDirs) {
      if (!existsSync(searchDir)) continue;
      try {
        const entries = readdirSync(searchDir, { withFileTypes: true });
        for (const entry of entries) {
          if (entry.isDirectory() && entry.name.endsWith(".template") && !seen.has(entry.name)) {
            seen.add(entry.name);
            templates.push({ name: entry.name, path: join(searchDir, entry.name) });
          }
        }
      } catch {
        // Ignore unreadable directories
      }
    }

    // Also include SUFFIX_TO_TEMPLATE entries that live directly at the org root
    for (const templateName of Object.values(SUFFIX_TO_TEMPLATE)) {
      if (!seen.has(templateName)) {
        const orgRootPath = join(this.orgPath, templateName);
        if (existsSync(orgRootPath)) {
          seen.add(templateName);
          templates.push({ name: templateName, path: orgRootPath });
        }
      }
    }

    return templates;
  }

  /**
   * List managed files available from a template.
   */
  listTemplateFiles(templatePath: string): Array<{ name: string; path: string }> {
    const selector = new RepoFileSelectionService(templatePath);
    return selector.listManagedTemplateEntries(templatePath, TEMPLATE_FILES, TEMPLATE_DIRS);
  }

  /**
   * Get template for suffix
   */
  getTemplateForSuffix(suffix: RepoSuffix): string | undefined {
    return SUFFIX_TO_TEMPLATE[suffix];
  }

  /**
   * Validate repository against template
   */
  async validate(repoPath: string, templatePath: string): Promise<TemplateValidationResult> {
    const result: TemplateValidationResult = {
      isValid: true,
      missingFiles: [],
      outdatedFiles: [],
      extraFiles: [],
    };
    const selector = new RepoFileSelectionService(repoPath);
    const managedFiles = this.getManagedFiles(templatePath);

    for (const file of managedFiles) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(repoFile)) {
        result.missingFiles.push(file);
        result.isValid = false;
        continue;
      }

      // Compare file hashes
      if (!this.filesMatch(templateFile, repoFile)) {
        result.outdatedFiles.push(file);
        result.isValid = false;
      }
    }

    const repoFiles = await selector.listRepositoryFiles({
      cached: true,
      others: true,
      excludeStandard: true,
    });
    result.extraFiles = selector.getExtraRepositoryFiles(repoFiles, managedFiles);

    return result;
  }

  /**
   * Reset repository files from template
   */
  reset(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions = {}
  ): TemplateOperationResult {
    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
    };

    let managedFiles = this.getManagedFiles(templatePath);

    if (options.pattern) {
      managedFiles = managedFiles.filter((file) =>
        minimatch(file, options.pattern!, { dot: true })
      );
    }

    for (const file of managedFiles) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (options.dryRun) {
        result.resetFiles.push(file);
        continue;
      }

      // Ensure parent directory exists
      mkdirSync(dirname(repoFile), { recursive: true });

      // Copy template file as-is; var<> directives are resolved later by `cmr docs render`.
      copyFileSync(templateFile, repoFile);
      result.resetFiles.push(file);
    }

    return result;
  }

  /**
   * Apply template updates to repository (only add/update changed files).
   * Use `checkUpdates` to preview pending changes before calling this.
   * Respects manifest.files when present (manifest-aware managed file list).
   */
  upgrade(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions = {}
  ): TemplateOperationResult {
    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
    };

    // Manifest-aware managed file list
    const allManagedFiles = this.getManagedFiles(templatePath);

    // Apply optional files allowlist (for interactive mode)
    const managedFiles =
      options.files && options.files.length > 0
        ? allManagedFiles.filter((f) => options.files!.includes(f))
        : allManagedFiles;

    // Delete files from repo that are no longer in the template
    if (options.delete === true) {
      const managedSet = new Set(allManagedFiles);
      // Use default discovery to find repo-side managed candidates
      const selector = new RepoFileSelectionService(repoPath);
      const repoManagedCandidates = selector.listManagedTemplateFiles(
        templatePath,
        TEMPLATE_FILES,
        TEMPLATE_DIRS
      );
      for (const file of repoManagedCandidates) {
        if (!managedSet.has(file)) {
          const repoFile = join(repoPath, file);
          if (existsSync(repoFile)) {
            if (!options.dryRun) {
              rmSync(repoFile);
            }
            result.deletedFiles.push(file);
          }
        }
      }
    }

    for (const file of managedFiles) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(templateFile)) {
        continue;
      }

      const exists = existsSync(repoFile);
      const changed = exists && !this.filesMatch(templateFile, repoFile);

      if (!exists) {
        if (options.dryRun) {
          result.addedFiles.push(file);
        } else {
          mkdirSync(dirname(repoFile), { recursive: true });
          copyFileSync(templateFile, repoFile);
          result.addedFiles.push(file);
        }
      } else if (changed && options.overwrite !== false) {
        if (options.dryRun) {
          result.updatedFiles.push(file);
        } else {
          copyFileSync(templateFile, repoFile);
          result.updatedFiles.push(file);
        }
      } else if (changed) {
        result.skippedFiles.push(file);
      }
    }

    return result;
  }

  async resolveTemplateHash(templatePath: string): Promise<string | null> {
    const templateGit = new GitClient(templatePath);
    if (await templateGit.isRepo()) {
      const revision = await templateGit.getRevisionHash();
      if (revision) {
        return revision;
      }
    }

    const selector = new RepoFileSelectionService(templatePath);
    return selector.buildTemplateContentHash(
      templatePath,
      this.getManagedFiles(templatePath)
    );
  }

  /**
   * Apply template with manifest and variable substitution
   */
  apply(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions = {}
  ): TemplateOperationResult {
    const manifest = this.loadManifest(templatePath);
    // If no manifest, fall back to standard upgrade
    if (!manifest || !manifest.files) {
      return this.upgrade(repoPath, templatePath, options);
    }

    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
    };

    // Process each file in manifest
    for (const fileEntry of manifest.files) {
      // Normalize file entry
      const file =
        typeof fileEntry === "string"
          ? { source: fileEntry, target: fileEntry, overwrite: false, mode: "render" as const }
          : fileEntry;

      const src = join(templatePath, file.source);
      const dest = join(repoPath, file.target);

      if (!existsSync(src)) {
        continue;
      }

      const exists = existsSync(dest);

      if (exists && !file.overwrite && options.overwrite !== true) {
        result.skippedFiles.push(file.target);
        continue;
      }

      if (options.dryRun) {
        if (exists) {
          result.updatedFiles.push(file.target);
        } else {
          result.addedFiles.push(file.target);
        }
        continue;
      }

      // Ensure directory exists
      mkdirSync(dirname(dest), { recursive: true });

      // Copy template file as-is; var<> directives are resolved later by `cmr docs render`.
      copyFileSync(src, dest);

      if (exists) {
        result.updatedFiles.push(file.target);
      } else {
        result.addedFiles.push(file.target);
      }
    }

    return result;
  }

  /**
   * Check if two files have matching content
   */
  private filesMatch(file1: string, file2: string): boolean {
    try {
      const hash1 = this.fileHash(file1);
      const hash2 = this.fileHash(file2);
      return hash1 === hash2;
    } catch {
      return false;
    }
  }

  /**
   * Calculate file hash
   */
  private fileHash(filePath: string): string {
    const content = readFileSync(filePath, "utf-8");
    return createHash("sha256").update(content).digest("hex");
  }

  /**
   * Get the canonical list of managed files for a template.
   * Uses manifest.files when present (targets only); otherwise discovers via filesystem defaults.
   */
  private getManagedFiles(templatePath: string): string[] {
    const manifest = this.loadManifest(templatePath);
    if (manifest?.files && manifest.files.length > 0) {
      return manifest.files
        .map((f) => (typeof f === "string" ? f : f.target))
        .sort((a, b) => a.localeCompare(b));
    }
    const selector = new RepoFileSelectionService(templatePath);
    return selector.listManagedTemplateFiles(templatePath, TEMPLATE_FILES, TEMPLATE_DIRS);
  }

  /**
   * Read the templateHash saved in meta.json (last applied hash).
   */
  private readTemplateHashFromMeta(repoPath: string): string | null {
    const metaPath = join(repoPath, ".chimera-lab", "meta.json");
    if (!existsSync(metaPath)) return null;
    try {
      const raw = JSON.parse(readFileSync(metaPath, "utf-8")) as Record<string, unknown>;
      const repo = raw.repo as Record<string, unknown> | undefined;
      const hash = repo?.templateHash;
      return typeof hash === "string" && hash.trim() ? hash.trim() : null;
    } catch {
      return null;
    }
  }

  /**
   * Determine whether a managed file should be scanned for unresolved placeholders.
   * Files marked as mode:"copy" in the manifest are skipped (binary content).
   */
  private isRenderMode(file: string, manifest: TemplateManifest | null): boolean {
    if (!manifest?.files) return true;
    const entry = manifest.files.find((f) =>
      typeof f === "string" ? f === file : f.target === file
    );
    if (!entry) return true;
    if (typeof entry === "string") return true;
    return (entry.mode ?? "render") !== "copy";
  }

  /**
   * Count pending directives in a file's content.
   * Returns the number of matches found.
   */
  private countUnresolvedPlaceholders(content: string): number {
    const patterns = [
      /<!--\s*var<[^;>]+>\s*-->/g,
      /<!--\s*fragment<[^>]+>\s*-->/g,
      /<!--\s*i18n<[^>]+>\s*-->/g,
      /<!--\s*llm<[^;>]+>\s*-->/g,
      /<!--\s*cmr:<[^;>]+>\s*-->/g,
      /<!--\s*toc\s*-->/g,
    ];
    let count = 0;
    for (const pattern of patterns) {
      const matches = content.match(pattern);
      if (matches) count += matches.length;
    }
    return count;
  }

  /**
   * Get the full status of a repository relative to its template.
   * Shows local hash (last applied), current template hash, branch, and diverged file count.
   */
  async getStatus(
    repoPath: string,
    templateName: string,
    templatePath: string
  ): Promise<TemplateStatusResult> {
    const manifest = this.loadManifest(templatePath);
    const managedFiles = this.getManagedFiles(templatePath);

    // Hash saved in meta.json (last time upgrade/reset was run)
    const localHash = this.readTemplateHashFromMeta(repoPath);

    // Current hash of the template on disk
    const upstreamHash = await this.resolveTemplateHash(templatePath);

    // Branch tracked in .gitmodules
    const repoGit = new GitClient(repoPath);
    const branch = await repoGit.getSubmoduleBranch(".chimera-lab/.template");

    // Diverged file count
    const validation = await this.validate(repoPath, templatePath);
    const divergedFileCount = validation.missingFiles.length + validation.outdatedFiles.length;

    // Count managed render-mode files that still contain unresolved placeholders
    let unresolvedFileCount = 0;
    for (const file of managedFiles) {
      if (!this.isRenderMode(file, manifest)) continue;
      const filePath = join(repoPath, file);
      if (!existsSync(filePath)) continue;
      try {
        const content = readFileSync(filePath, "utf-8");
        if (this.countUnresolvedPlaceholders(content) > 0) {
          unresolvedFileCount++;
        }
      } catch {
        // skip unreadable files
      }
    }

    return {
      templateName,
      templatePath,
      branch,
      localHash,
      upstreamHash,
      isUpToDate: localHash !== null && localHash === upstreamHash,
      manifestPresent: manifest !== null,
      managedFileCount: managedFiles.length,
      divergedFileCount,
      unresolvedFileCount,
    };
  }

  /**
   * Check for pending updates between repository and template (read-only, no file writes).
   * Fetches the template remote when the template is a git repository/submodule.
   * Returns lists of addable, updatable, and deletable files.
   */
  async checkUpdates(repoPath: string, templatePath: string): Promise<TemplateCheckResult> {
    const templateGit = new GitClient(templatePath);
    let localHash: string | null = null;
    let upstreamHash: string | null = null;

    if (await templateGit.isRepo()) {
      localHash = await templateGit.getRevisionHash("HEAD");
      try {
        // Fetch to update remote-tracking refs without changing working tree
        await templateGit.getRawGit().fetch();
        const repoGit = new GitClient(repoPath);
        const branch = (await repoGit.getSubmoduleBranch(".chimera-lab/.template")) ?? "main";
        upstreamHash = await templateGit.getRevisionHash(`origin/${branch}`);
        if (!upstreamHash) {
          upstreamHash = await templateGit.getRevisionHash("FETCH_HEAD");
        }
      } catch {
        // Fetch failed (offline or no remote) — use current HEAD
        upstreamHash = localHash;
      }
    } else {
      // Non-git template: compare saved hash against content hash
      localHash = this.readTemplateHashFromMeta(repoPath);
      upstreamHash = await this.resolveTemplateHash(templatePath);
    }

    // Determine per-file status against current local template
    const managedFiles = this.getManagedFiles(templatePath);
    const addableFiles: string[] = [];
    const updatableFiles: string[] = [];

    for (const file of managedFiles) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(templateFile)) continue;

      if (!existsSync(repoFile)) {
        addableFiles.push(file);
      } else if (!this.filesMatch(templateFile, repoFile)) {
        updatableFiles.push(file);
      }
    }

    // Files that exist in repo under default managed patterns but are no longer in template
    const selector = new RepoFileSelectionService(repoPath);
    const repoCandidates = selector.listManagedTemplateFiles(
      templatePath,
      TEMPLATE_FILES,
      TEMPLATE_DIRS
    );
    const managedSet = new Set(managedFiles);
    const deletableFiles = repoCandidates.filter(
      (f) => !managedSet.has(f) && existsSync(join(repoPath, f))
    );

    return {
      hasUpdates:
        addableFiles.length > 0 ||
        updatableFiles.length > 0 ||
        (localHash !== null && upstreamHash !== null && localHash !== upstreamHash),
      addableFiles,
      updatableFiles,
      deletableFiles,
      localHash,
      upstreamHash,
    };
  }
}
