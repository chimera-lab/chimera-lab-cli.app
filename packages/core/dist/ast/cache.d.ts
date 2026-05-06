/**
 * AST Cache
 *
 * Content-based caching for parsed AST with SHA256 hashing and TTL support.
 */
import type Token from "markdown-it/lib/token.mjs";
/**
 * AST Cache with content-based hashing
 *
 * Caches parsed AST tokens by file path with optional TTL expiration.
 * Uses SHA256 content hash to detect changes.
 */
export declare class ASTCache {
    private readonly cache;
    private readonly parser;
    private readonly defaultTtl;
    /**
     * Create cache instance
     * @param defaultTtl Default time-to-live in milliseconds (0 = no expiration)
     */
    constructor(defaultTtl?: number);
    /**
     * Get or parse content
     *
     * Returns cached tokens if content hash matches and not expired,
     * otherwise parses and caches new result.
     */
    getOrParse(filePath: string, content: string, ttl?: number): Token[];
    /**
     * Invalidate cache for a file
     */
    invalidate(filePath: string): boolean;
    /**
     * Invalidate all cache entries matching a pattern
     */
    invalidatePattern(pattern: RegExp): number;
    /**
     * Clear all cache entries
     */
    clear(): void;
    /**
     * Get cache statistics
     */
    getStats(): {
        size: number;
        entries: Array<{
            path: string;
            age: number;
        }>;
    };
    /**
     * Prune expired entries
     */
    prune(): number;
    /**
     * Check if entry is expired
     */
    private isExpired;
    /**
     * Compute SHA256 hash of content
     */
    private hashContent;
}
/**
 * Get the singleton cache instance
 */
export declare function getASTCache(): ASTCache;
//# sourceMappingURL=cache.d.ts.map