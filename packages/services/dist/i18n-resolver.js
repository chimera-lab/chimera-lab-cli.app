/**
 * I18n Resolver Service
 *
 * Resolves i18n directives to localized content from JSON files.
 * Directory structure: docs/lang/{locale}/{file}.json
 */
import { existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { readdirSync, statSync } from "node:fs";
import { z } from "zod";
import { readValidatedJsonFile } from "./json-io.js";
import { isRecord } from "./type-guards.js";
const I18N_SCHEMA = z.record(z.unknown());
/**
 * I18n Resolver
 *
 * Resolves i18n directives by loading JSON files from docs/lang/{locale}/.
 * Caches loaded JSON files for session performance.
 */
export class I18nResolver {
    repoRoot;
    langDir;
    cache = new Map();
    constructor(repoRoot) {
        this.repoRoot = repoRoot;
        this.langDir = join(repoRoot, "docs", "lang");
    }
    /**
     * Resolve an i18n directive to its content
     */
    resolve(directive) {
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
    resolveAll(directives) {
        return directives.map((d) => this.resolve(d));
    }
    /**
     * Check if all directives can be resolved
     */
    validateAll(directives) {
        return this.resolveAll(directives).filter((r) => !r.success);
    }
    /**
     * Get available locales
     */
    getLocales() {
        if (!existsSync(this.langDir)) {
            return [];
        }
        const locales = [];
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
    getKeys(locale, file) {
        const filePath = join(this.langDir, locale, `${file}.json`);
        const json = this.loadJson(filePath);
        if (!json)
            return [];
        return this.flattenKeys(json);
    }
    /**
     * Clear the cache
     */
    clearCache() {
        this.cache.clear();
    }
    /**
     * Load JSON file with caching
     */
    loadJson(filePath) {
        // Check cache
        if (this.cache.has(filePath)) {
            return this.cache.get(filePath);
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
    getNestedValue(obj, path) {
        const parts = path.split(".");
        let current = obj;
        for (const part of parts) {
            if (current === null || current === undefined) {
                return undefined;
            }
            if (!isRecord(current)) {
                return undefined;
            }
            current = current[part];
        }
        return current;
    }
    /**
     * Flatten object keys to dot notation paths
     */
    flattenKeys(obj, prefix = "") {
        const keys = [];
        for (const [key, value] of Object.entries(obj)) {
            const fullKey = prefix ? `${prefix}.${key}` : key;
            if (isRecord(value)) {
                keys.push(...this.flattenKeys(value, fullKey));
            }
            else {
                keys.push(fullKey);
            }
        }
        return keys;
    }
}
/**
 * Create I18n resolver for a repository
 */
export function createI18nResolver(repoRoot) {
    return new I18nResolver(repoRoot);
}
//# sourceMappingURL=i18n-resolver.js.map