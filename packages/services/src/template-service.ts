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
} from "node:fs";
import { join, basename, dirname, relative } from "node:path";
import { createHash } from "node:crypto";
import {
  TemplateManifestSchema,
  ValidationRulesConfigSchema,
  type TemplateManifest,
  type ValidationRulesConfig,
  type RepoSuffix,
} from "@chimera-lab/core";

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
const TEMPLATE_FILES = [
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

/**
 * Directories to sync from template
 */
const TEMPLATE_DIRS = [".github", "docs"];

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
    const files: Array<{ name: string; path: string }> = [];

    for (const file of TEMPLATE_FILES) {
      const filePath = join(templatePath, file);
      if (existsSync(filePath) && statSync(filePath).isFile()) {
        files.push({ name: basename(file), path: dirname(file) === "." ? "." : dirname(file) });
      }
    }

    for (const dir of TEMPLATE_DIRS) {
      const dirPath = join(templatePath, dir);
      if (!existsSync(dirPath) || !statSync(dirPath).isDirectory()) {
        continue;
      }

      this.collectDirectoryFiles(dirPath, dir, files);
    }

    files.sort((left, right) => {
      const pathCompare = left.path.localeCompare(right.path);
      return pathCompare !== 0 ? pathCompare : left.name.localeCompare(right.name);
    });

    return files;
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
  validate(repoPath: string, templatePath: string): TemplateValidationResult {
    const result: TemplateValidationResult = {
      isValid: true,
      missingFiles: [],
      outdatedFiles: [],
      extraFiles: [],
    };

    // Check template files
    for (const file of TEMPLATE_FILES) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(templateFile)) {
        continue; // Template doesn't have this file
      }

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

    // Check template directories
    for (const dir of TEMPLATE_DIRS) {
      const templateDir = join(templatePath, dir);
      const repoDir = join(repoPath, dir);

      if (!existsSync(templateDir) || !statSync(templateDir).isDirectory()) {
        continue;
      }

      this.validateDirectory(templateDir, repoDir, dir, result);
    }

    return result;
  }

  /**
   * Validate a directory recursively
   */
  private validateDirectory(
    templateDir: string,
    repoDir: string,
    relativePath: string,
    result: TemplateValidationResult
  ): void {
    if (!existsSync(templateDir)) {
      return;
    }

    const entries = readdirSync(templateDir, { withFileTypes: true });

    for (const entry of entries) {
      const templateEntry = join(templateDir, entry.name);
      const repoEntry = join(repoDir, entry.name);
      const entryRelPath = join(relativePath, entry.name);

      if (entry.isDirectory()) {
        this.validateDirectory(templateEntry, repoEntry, entryRelPath, result);
      } else {
        if (!existsSync(repoEntry)) {
          result.missingFiles.push(entryRelPath);
          result.isValid = false;
        } else if (!this.filesMatch(templateEntry, repoEntry)) {
          result.outdatedFiles.push(entryRelPath);
          result.isValid = false;
        }
      }
    }
  }

  private collectDirectoryFiles(
    sourceDir: string,
    relativeDir: string,
    files: Array<{ name: string; path: string }>
  ): void {
    const entries = readdirSync(sourceDir, { withFileTypes: true });

    for (const entry of entries) {
      const entryPath = join(sourceDir, entry.name);
      const entryRelativePath = join(relativeDir, entry.name);

      if (entry.isDirectory()) {
        this.collectDirectoryFiles(entryPath, entryRelativePath, files);
        continue;
      }

      files.push({
        name: entry.name,
        path: dirname(entryRelativePath) === "." ? "." : dirname(entryRelativePath),
      });
    }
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
    };

    // Reset template files
    for (const file of TEMPLATE_FILES) {
      const templateFile = join(templatePath, file);
      const repoFile = join(repoPath, file);

      if (!existsSync(templateFile)) {
        continue;
      }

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

    // Reset template directories
    for (const dir of TEMPLATE_DIRS) {
      const templateDir = join(templatePath, dir);

      if (!existsSync(templateDir) || !statSync(templateDir).isDirectory()) {
        continue;
      }

      this.resetDirectory(templateDir, join(repoPath, dir), dir, options, result);
    }

    return result;
  }

  /**
   * Reset a directory recursively
   */
  private resetDirectory(
    templateDir: string,
    repoDir: string,
    relativePath: string,
    options: TemplateApplyOptions,
    result: TemplateOperationResult
  ): void {
    if (!existsSync(templateDir)) {
      return;
    }

    if (!options.dryRun) {
      mkdirSync(repoDir, { recursive: true });
    }

    const entries = readdirSync(templateDir, { withFileTypes: true });

    for (const entry of entries) {
      const templateEntry = join(templateDir, entry.name);
      const repoEntry = join(repoDir, entry.name);
      const entryRelPath = join(relativePath, entry.name);

      if (entry.isDirectory()) {
        this.resetDirectory(templateEntry, repoEntry, entryRelPath, options, result);
      } else {
        if (options.dryRun) {
          result.resetFiles.push(entryRelPath);
          continue;
        }

        const content = this.processContent(
          readFileSync(templateEntry, "utf-8"),
          options.variables ?? {}
        );
        writeFileSync(repoEntry, content);
        result.resetFiles.push(entryRelPath);
      }
    }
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
    };

    // Update template files
    for (const file of TEMPLATE_FILES) {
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

    // Update template directories
    for (const dir of TEMPLATE_DIRS) {
      const templateDir = join(templatePath, dir);

      if (!existsSync(templateDir) || !statSync(templateDir).isDirectory()) {
        continue;
      }

      this.updateDirectory(templateDir, join(repoPath, dir), dir, options, result);
    }

    return result;
  }

  /**
   * Update a directory recursively
   */
  private updateDirectory(
    templateDir: string,
    repoDir: string,
    relativePath: string,
    options: TemplateApplyOptions,
    result: TemplateOperationResult
  ): void {
    if (!existsSync(templateDir)) {
      return;
    }

    if (!options.dryRun && !existsSync(repoDir)) {
      mkdirSync(repoDir, { recursive: true });
    }

    const entries = readdirSync(templateDir, { withFileTypes: true });

    for (const entry of entries) {
      const templateEntry = join(templateDir, entry.name);
      const repoEntry = join(repoDir, entry.name);
      const entryRelPath = join(relativePath, entry.name);

      if (entry.isDirectory()) {
        this.updateDirectory(templateEntry, repoEntry, entryRelPath, options, result);
      } else {
        const exists = existsSync(repoEntry);
        const changed = exists && !this.filesMatch(templateEntry, repoEntry);

        if (!exists) {
          if (options.dryRun) {
            result.addedFiles.push(entryRelPath);
          } else {
            mkdirSync(dirname(repoEntry), { recursive: true });
            const content = this.processContent(
              readFileSync(templateEntry, "utf-8"),
              options.variables ?? {}
            );
            writeFileSync(repoEntry, content);
            result.addedFiles.push(entryRelPath);
          }
        } else if (changed && options.overwrite !== false) {
          if (options.dryRun) {
            result.updatedFiles.push(entryRelPath);
          } else {
            const content = this.processContent(
              readFileSync(templateEntry, "utf-8"),
              options.variables ?? {}
            );
            writeFileSync(repoEntry, content);
            result.updatedFiles.push(entryRelPath);
          }
        } else if (changed) {
          result.skippedFiles.push(entryRelPath);
        }
      }
    }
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
