/**
 * I18n Resolver Service
 *
 * Resolves i18n directives to localized content from JSON files.
 * Directory structure: docs/lang/{locale}/{file}.json
 */

import { existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { readdirSync, statSync } from "node:fs";
import type { I18nDirective } from "@chimera-lab/core";
import { z } from "zod";
import { readValidatedJsonFile } from "./json-io.js";

const I18N_SCHEMA = z.record(z.unknown());

/**
 * Result of resolving an i18n directive
 */
export interface I18nResolveResult {
  /** Whether resolution was successful */
  success: boolean;
  /** Resolved content (if successful) */
  content?: string;
  /** Error message (if failed) */
  error?: string;
  /** The directive that was resolved */
  directive: I18nDirective;
}

/**
 * Available locale info
 */
export interface LocaleInfo {
  /** Locale code (e.g., "pt", "en") */
  code: string;
  /** Available files in this locale */
  files: string[];
}

/**
 * I18n Resolver
 *
 * Resolves i18n directives by loading JSON files from docs/lang/{locale}/.
 * Caches loaded JSON files for session performance.
 */
export class I18nResolver {
  private readonly repoRoot: string;
  private readonly langDir: string;
  private readonly cache = new Map<string, Record<string, unknown>>();

  constructor(repoRoot: string) {
    this.repoRoot = repoRoot;
    this.langDir = join(repoRoot, "docs", "lang");
  }

  /**
   * Resolve an i18n directive to its content
   */
  resolve(directive: I18nDirective): I18nResolveResult {
    const { locale, file, key } = directive.parsed;
    const filePath = join(this.langDir, locale, `${file}.json`);

    // Check if file exists
    if (!existsSync(filePath)) {
      return {
        success: false,
        error: `Locale file not found: ${filePath}`,
        directive,
      };
    }

    // Load JSON (with cache)
    const json = this.loadJson(filePath);
    if (!json) {
      return {
        success: false,
        error: `Failed to parse JSON: ${filePath}`,
        directive,
      };
    }

    // Navigate to key
    const value = this.getNestedValue(json, key);
    if (value === undefined) {
      return {
        success: false,
        error: `Key not found: ${key} in ${filePath}`,
        directive,
      };
    }

    // Convert to string
    const content = typeof value === "string" ? value : JSON.stringify(value);

    return {
      success: true,
      content,
      directive,
    };
  }

  /**
   * Resolve multiple directives
   */
  resolveAll(directives: I18nDirective[]): I18nResolveResult[] {
    return directives.map((d) => this.resolve(d));
  }

  /**
   * Check if all directives can be resolved
   */
  validateAll(directives: I18nDirective[]): I18nResolveResult[] {
    return this.resolveAll(directives).filter((r) => !r.success);
  }

  /**
   * Get available locales
   */
  getLocales(): LocaleInfo[] {
    if (!existsSync(this.langDir)) {
      return [];
    }

    const locales: LocaleInfo[] = [];
    const entries = readdirSync(this.langDir);

    for (const entry of entries) {
      const entryPath = join(this.langDir, entry);
      if (statSync(entryPath).isDirectory()) {
        const files = readdirSync(entryPath)
          .filter((f) => f.endsWith(".json"))
          .map((f) => f.replace(".json", ""));

        locales.push({
          code: entry,
          files,
        });
      }
    }

    return locales;
  }

  /**
   * Get all keys in a specific locale/file
   */
  getKeys(locale: string, file: string): string[] {
    const filePath = join(this.langDir, locale, `${file}.json`);
    const json = this.loadJson(filePath);
    if (!json) return [];

    return this.flattenKeys(json);
  }

  /**
   * Clear the cache
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * Load JSON file with caching
   */
  private loadJson(filePath: string): Record<string, unknown> | null {
    // Check cache
    if (this.cache.has(filePath)) {
      return this.cache.get(filePath)!;
    }

    const result = readValidatedJsonFile(filePath, I18N_SCHEMA);
    if (result.data) {
      const json = result.data;
      this.cache.set(filePath, json);
      return json;
    }

    return null;
  }

  /**
   * Get nested value from object using dot notation
   * e.g., getNestedValue({a: {b: {c: 1}}}, "a.b.c") -> 1
   */
  private getNestedValue(obj: Record<string, unknown>, path: string): unknown {
    const parts = path.split(".");
    let current: unknown = obj;

    for (const part of parts) {
      if (current === null || current === undefined) {
        return undefined;
      }
      if (typeof current !== "object") {
        return undefined;
      }
      current = (current as Record<string, unknown>)[part];
    }

    return current;
  }

  /**
   * Flatten object keys to dot notation paths
   */
  private flattenKeys(
    obj: Record<string, unknown>,
    prefix = ""
  ): string[] {
    const keys: string[] = [];

    for (const [key, value] of Object.entries(obj)) {
      const fullKey = prefix ? `${prefix}.${key}` : key;

      if (value !== null && typeof value === "object" && !Array.isArray(value)) {
        keys.push(...this.flattenKeys(value as Record<string, unknown>, fullKey));
      } else {
        keys.push(fullKey);
      }
    }

    return keys;
  }
}

/**
 * Create I18n resolver for a repository
 */
export function createI18nResolver(repoRoot: string): I18nResolver {
  return new I18nResolver(repoRoot);
}
