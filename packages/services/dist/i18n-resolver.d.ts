/**
 * I18n Resolver Service
 *
 * Resolves i18n directives to localized content from JSON files.
 * Directory structure: docs/lang/{locale}/{file}.json
 */
import type { I18nDirective } from "@chimera-lab/core";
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
export declare class I18nResolver {
    private readonly repoRoot;
    private readonly langDir;
    private readonly cache;
    constructor(repoRoot: string);
    /**
     * Resolve an i18n directive to its content
     */
    resolve(directive: I18nDirective): I18nResolveResult;
    /**
     * Resolve multiple directives
     */
    resolveAll(directives: I18nDirective[]): I18nResolveResult[];
    /**
     * Check if all directives can be resolved
     */
    validateAll(directives: I18nDirective[]): I18nResolveResult[];
    /**
     * Get available locales
     */
    getLocales(): LocaleInfo[];
    /**
     * Get all keys in a specific locale/file
     */
    getKeys(locale: string, file: string): string[];
    /**
     * Clear the cache
     */
    clearCache(): void;
    /**
     * Load JSON file with caching
     */
    private loadJson;
    /**
     * Get nested value from object using dot notation
     * e.g., getNestedValue({a: {b: {c: 1}}}, "a.b.c") -> 1
     */
    private getNestedValue;
    /**
     * Flatten object keys to dot notation paths
     */
    private flattenKeys;
}
/**
 * Create I18n resolver for a repository
 */
export declare function createI18nResolver(repoRoot: string): I18nResolver;
//# sourceMappingURL=i18n-resolver.d.ts.map