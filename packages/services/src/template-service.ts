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
  writeFileSync,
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
  /** Variable overrides */
  variables?: Record<string, string>;
  /** Dry run mode */
  dryRun?: boolean;
  /** Overwrite existing files */
  overwrite?: boolean;
  /** Glob pattern to restrict which managed files are processed (reset only) */
  pattern?: string;
  /** Delete repo files that were removed from template (update only) */
  delete?: boolean;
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

    // Find template path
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
   */
  listTemplates(): Array<{ name: string; path: string }> {
    const templates: Array<{ name: string; path: string }> = [];

    for (const templateName of Object.values(SUFFIX_TO_TEMPLATE)) {
      const path = this.findTemplatePath(templateName);
      if (path) {
        templates.push({ name: templateName, path });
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
    const managedFiles = selector.listManagedTemplateFiles(
      templatePath,
      TEMPLATE_FILES,
      TEMPLATE_DIRS
    );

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

    const selector = new RepoFileSelectionService(repoPath);
    let managedFiles = selector.listManagedTemplateFiles(
      templatePath,
      TEMPLATE_FILES,
      TEMPLATE_DIRS
    );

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

      // Copy with variable substitution
      const content = this.processContent(
        readFileSync(templateFile, "utf-8"),
        options.variables ?? {}
      );
      writeFileSync(repoFile, content);
      result.resetFiles.push(file);
    }

    return result;
  }

  /**
   * Update repository from template (only add/update changed files)
   */
  update(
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

    const selector = new RepoFileSelectionService(repoPath);
    const managedFiles = selector.listManagedTemplateFiles(
      templatePath,
      TEMPLATE_FILES,
      TEMPLATE_DIRS
    );

    // Delete files from repo that are no longer in the template
    if (options.delete === true) {
      const managedSet = new Set(managedFiles);
      // All files that could be template-managed (match same file/dir structure)
      const repoManagedCandidates = selector.listManagedTemplateFiles(
        repoPath,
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

      const exists = existsSync(repoFile);
      const changed = exists && !this.filesMatch(templateFile, repoFile);

      if (!exists) {
        if (options.dryRun) {
          result.addedFiles.push(file);
        } else {
          mkdirSync(dirname(repoFile), { recursive: true });
          const content = this.processContent(
            readFileSync(templateFile, "utf-8"),
            options.variables ?? {}
          );
          writeFileSync(repoFile, content);
          result.addedFiles.push(file);
        }
      } else if (changed && options.overwrite !== false) {
        if (options.dryRun) {
          result.updatedFiles.push(file);
        } else {
          const content = this.processContent(
            readFileSync(templateFile, "utf-8"),
            options.variables ?? {}
          );
          writeFileSync(repoFile, content);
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
      selector.listManagedTemplateFiles(templatePath, TEMPLATE_FILES, TEMPLATE_DIRS)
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
    const variables = options.variables ?? {};

    // If no manifest, fall back to simple update
    if (!manifest || !manifest.files) {
      return this.update(repoPath, templatePath, options);
    }

    const result: TemplateOperationResult = {
      resetFiles: [],
      addedFiles: [],
      updatedFiles: [],
      skippedFiles: [],
      deletedFiles: [],
    };

    // Build variable map from manifest defaults and overrides
    const varMap: Record<string, string> = {};
    for (const v of manifest.variables ?? []) {
      if (variables[v.name]) {
        varMap[v.name] = variables[v.name]!;
      } else if (v.default) {
        varMap[v.name] = v.default;
      }
    }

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

      // Copy or render based on mode
      if (file.mode === "copy") {
        copyFileSync(src, dest);
      } else {
        const content = this.processContent(readFileSync(src, "utf-8"), varMap);
        writeFileSync(dest, content);
      }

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
   * Process content with variable substitution
   */
  private processContent(content: string, variables: Record<string, string>): string {
    let result = content;

    // Replace {{variable}} patterns
    for (const [name, value] of Object.entries(variables)) {
      const pattern = new RegExp(`\\{\\{\\s*${name}\\s*\\}\\}`, "g");
      result = result.replace(pattern, value);
    }

    return result;
  }
}
