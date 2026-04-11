/**
 * Template Service
 *
 * Template discovery and manifest loading.
 */

import { existsSync, readFileSync } from "node:fs";
import { join, basename } from "node:path";
import type { TemplateManifest, ValidationRulesConfig, RepoSuffix } from "@chimera-lab/core";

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

    // Find suffix
    let templateName: string | null = null;
    for (const [suffix, template] of Object.entries(SUFFIX_TO_TEMPLATE)) {
      if (repoName.endsWith(suffix)) {
        templateName = template;
        break;
      }
    }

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
   * Find template repository path
   */
  findTemplatePath(templateName: string): string | null {
    // Look in org root
    const directPath = join(this.orgPath, templateName);
    if (existsSync(directPath)) {
      return directPath;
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
      return JSON.parse(content) as TemplateManifest;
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

    return manifest.validation as ValidationRulesConfig;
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
   * Get template for suffix
   */
  getTemplateForSuffix(suffix: RepoSuffix): string | undefined {
    return SUFFIX_TO_TEMPLATE[suffix];
  }
}
