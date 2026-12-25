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
  writeFileSync,
  mkdtempSync,
} from "node:fs";
import { join, basename, dirname } from "node:path";
import { tmpdir } from "node:os";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { minimatch } from "minimatch";
import {
  TemplateManifestSchema,
  ValidationRulesConfigSchema,
  type TemplateManifest,
  type ValidationRulesConfig,
  type RepoSuffix,
} from "@chimera-lab/core";
import { RepoFileSelectionService } from "./repo-file-selection-service.js";
import { GitClient } from "./git-client.js";
import { mergeTemplateFile } from "./template-merge.js";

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
  /** Files whose three-way merge produced conflicts (written with markers, or not written when binary) */
  conflictedFiles: string[];
}

/**
 * Apply options
 */
export interface TemplateApplyOptions {
  /** Dry run mode */
  dryRun?: boolean;
  /**
   * How locally modified files are handled by upgrade:
   * true = discard local edits and take the template version,
   * false = skip them, undefined = three-way merge (default).
   */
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
/**
 * A file change planned by upgrade. `after` is null when the file is deleted from the repo.
 */
export interface TemplateFileChange {
  file: string;
  /** add: new file; update: overwritten or merged; conflict: merged with markers; delete: removed */
  action: "add" | "update" | "conflict" | "delete";
  /** Local content, or null when the file does not exist yet */
  before: Buffer | null;
  /** Content the file will have, or null when it is deleted */
  after: Buffer | null;
  /** Template file to copy from when `after` is the template content */
  source?: string;
}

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
    const templateName =
      this.readInstalledTemplateName(repoPath) ?? this.detectTemplateFromSuffix(repoName);

    if (!templateName) {
      return { templateName: null, templatePath: null, manifest: null };
    }

    // If .chimera-lab/.template exists as a populated git submodule, use it
    // directly so hashes match the pinned submodule state.
    // If the directory is empty/unpopulated, fall through to the org-level
    // template path so commands like update/upgrade still work.
    const localTemplateSub = join(repoPath, ".chimera-lab", ".template");
    if (existsSync(localTemplateSub)) {
      try {
        const stat = statSync(localTemplateSub);
        if (stat.isDirectory()) {
          // A populated git submodule always contains a HEAD file or a .git file/dir
          const isGitRepo =
            existsSync(join(localTemplateSub, "HEAD")) ||
            existsSync(join(localTemplateSub, ".git"));
          if (isGitRepo) {
            // Use the populated local submodule as template path
            const manifest = this.loadManifest(localTemplateSub);
            return { templateName, templatePath: localTemplateSub, manifest };
          }
          // Submodule directory exists but is empty/unpopulated — fall through
          // to org-level resolution below so downstream commands still work.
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
    const searchDirs = [join(this.orgPath, "template.topic"), join(this.orgPath, ".templates")];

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
    return selector.listManagedTemplateEntries(templatePath);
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
      conflictedFiles: [],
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
   * Locally modified files are three-way merged (base = last applied template hash) unless
   * `overwrite` is set; conflicting merges are written with git-style markers.
   */
  upgrade(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions = {}
  ): TemplateOperationResult {
    const { result, changes } = this.planUpgrade(repoPath, templatePath, options);
    if (options.dryRun !== true) {
      this.applyChanges(repoPath, changes);
    }
    return result;
  }

  /**
   * Preview the file changes that `upgrade` would make with the same options, without writing.
   */
  previewUpgrade(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions = {}
  ): TemplateFileChange[] {
    return this.planUpgrade(repoPath, templatePath, options).changes;
  }

  /**
   * Preview `upgrade` against an upstream revision that the local template checkout has not
   * pulled yet. A temporary detached worktree is used so the checkout itself is not moved.
   * Non-git templates have no revision to read, so the local template is used.
   */
  async previewUpstreamUpgrade(
    repoPath: string,
    templatePath: string,
    upstreamRev: string | null,
    options: TemplateApplyOptions = {}
  ): Promise<TemplateFileChange[]> {
    const git = new GitClient(templatePath);
    if (!upstreamRev || !(await git.isRepo())) {
      return this.previewUpgrade(repoPath, templatePath, options);
    }

    const worktree = mkdtempSync(join(tmpdir(), "cmr-template-preview-"));
    const raw = git.getRawGit();
    try {
      await raw.raw(["worktree", "add", "--detach", worktree, upstreamRev]);
      return this.previewUpgrade(repoPath, worktree, options);
    } finally {
      await raw.raw(["worktree", "remove", "--force", worktree]).catch(() => undefined);
      rmSync(worktree, { recursive: true, force: true });
    }
  }

  /**
   * Decide what upgrade does to each managed file. Pure: nothing is written.
   * Locally modified files are three-way merged (base = template at the last applied hash) unless
   * `overwrite` is set; merges with conflicts keep git-style markers.
   */
  private planUpgrade(
    repoPath: string,
    templatePath: string,
    options: TemplateApplyOptions
  ): { result: TemplateOperationResult; changes: TemplateFileChange[] } {
    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
      conflictedFiles: [],
    };
    const changes: TemplateFileChange[] = [];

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
      const repoManagedCandidates = selector.listManagedTemplateFiles(templatePath);
      for (const file of repoManagedCandidates) {
        if (!managedSet.has(file)) {
          const repoFile = join(repoPath, file);
          if (existsSync(repoFile)) {
            result.deletedFiles.push(file);
            changes.push({ file, action: "delete", before: readFileSync(repoFile), after: null });
          }
        }
      }
    }

    const baseHash = this.readTemplateHashFromMeta(repoPath);

    for (const file of managedFiles) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(templateFile)) {
        continue;
      }

      const exists = existsSync(repoFile);
      const changed = exists && !this.filesMatch(templateFile, repoFile);

      if (!exists) {
        result.addedFiles.push(file);
        changes.push({
          file,
          action: "add",
          before: null,
          after: readFileSync(templateFile),
          source: templateFile,
        });
      } else if (changed && options.overwrite === true) {
        result.updatedFiles.push(file);
        changes.push({
          file,
          action: "update",
          before: readFileSync(repoFile),
          after: readFileSync(templateFile),
          source: templateFile,
        });
      } else if (changed && options.overwrite === false) {
        result.skippedFiles.push(file);
      } else if (changed) {
        const ours = readFileSync(repoFile);
        const merged = mergeTemplateFile({
          file,
          base: this.readTemplateBase(templatePath, baseHash, file),
          ours,
          theirs: readFileSync(templateFile),
        });
        const differs = merged.content !== null && !merged.content.equals(ours);
        if (merged.conflicts > 0) {
          result.conflictedFiles.push(file);
        } else if (differs) {
          result.updatedFiles.push(file);
        }
        if (differs) {
          changes.push({
            file,
            action: merged.conflicts > 0 ? "conflict" : "update",
            before: ours,
            after: merged.content,
          });
        }
      }
    }

    return { result, changes };
  }

  /**
   * Write planned changes to the repository. Deletions have `after` set to null.
   */
  private applyChanges(repoPath: string, changes: TemplateFileChange[]): void {
    for (const change of changes) {
      const repoFile = join(repoPath, change.file);
      if (change.after === null) {
        rmSync(repoFile);
        continue;
      }
      mkdirSync(dirname(repoFile), { recursive: true });
      if (change.source) {
        // Copy template files as-is so their file mode is kept
        copyFileSync(change.source, repoFile);
      } else {
        writeFileSync(repoFile, change.after);
      }
    }
  }

  /**
   * Template content at the last applied commit, read from the template's git history.
   * Empty when unknown (no recorded hash, non-git template, or file absent at that commit).
   */
  private readTemplateBase(templatePath: string, baseHash: string | null, file: string): Buffer {
    if (!baseHash) return Buffer.alloc(0);
    const run = spawnSync("git", ["-C", templatePath, "show", `${baseHash}:${file}`], {
      maxBuffer: 64 * 1024 * 1024,
    });
    return run.status === 0 ? run.stdout : Buffer.alloc(0);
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
    return selector.buildTemplateContentHash(templatePath, this.getManagedFiles(templatePath));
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
    if (!manifest?.files) {
      return this.upgrade(repoPath, templatePath, options);
    }

    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
      conflictedFiles: [],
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
    return selector.listManagedTemplateFiles(templatePath);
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
      // Use meta.json applied hash as "local" so this aligns with template status "Applied".
      // Fall back to git HEAD when no meta hash is recorded (fresh install).
      localHash =
        this.readTemplateHashFromMeta(repoPath) ?? (await templateGit.getRevisionHash("HEAD"));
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
        upstreamHash = (await templateGit.getRevisionHash("HEAD")) ?? localHash;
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
    const repoCandidates = selector.listManagedTemplateFiles(templatePath);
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
