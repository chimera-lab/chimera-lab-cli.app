/**
 * AST Cache
 *
 * Content-based caching for parsed AST with SHA256 hashing and TTL support.
 */
import { createHash } from "node:crypto";
import { MarkdownASTParser } from "./parser.js";
/**
 * AST Cache with content-based hashing
 *
 * Caches parsed AST tokens by file path with optional TTL expiration.
 * Uses SHA256 content hash to detect changes.
 */
export class ASTCache {
    cache = new Map();
    parser;
    defaultTtl;
    /**
     * Create cache instance
     * @param defaultTtl Default time-to-live in milliseconds (0 = no expiration)
     */
    constructor(defaultTtl = 0) {
        this.parser = new MarkdownASTParser();
        this.defaultTtl = defaultTtl;
    }
    /**
     * Get or parse content
     *
     * Returns cached tokens if content hash matches and not expired,
     * otherwise parses and caches new result.
     */
    getOrParse(filePath, content, ttl) {
        const hash = this.hashContent(content);
        const entry = this.cache.get(filePath);
        if (entry && entry.hash === hash && !this.isExpired(entry)) {
            return entry.tokens;
        }
        const tokens = this.parser.parse(content);
        this.cache.set(filePath, {
            tokens,
            hash,
            cachedAt: Date.now(),
            ttl: ttl ?? this.defaultTtl,
        });
        return tokens;
    }
    /**
     * Invalidate cache for a file
     */
    invalidate(filePath) {
        return this.cache.delete(filePath);
    }
    /**
     * Invalidate all cache entries matching a pattern
     */
    invalidatePattern(pattern) {
        let count = 0;
        for (const key of this.cache.keys()) {
            if (pattern.test(key)) {
                this.cache.delete(key);
                count++;
            }
        }
        return count;
    }
    /**
     * Clear all cache entries
     */
    clear() {
        this.cache.clear();
    }
    /**
     * Get cache statistics
     */
    getStats() {
        const now = Date.now();
        const entries = Array.from(this.cache.entries()).map(([path, entry]) => ({
            path,
            age: now - entry.cachedAt,
        }));
        return {
            size: this.cache.size,
            entries,
        };
    }
    /**
     * Prune expired entries
     */
    prune() {
        let count = 0;
        for (const [key, entry] of this.cache.entries()) {
            if (this.isExpired(entry)) {
                this.cache.delete(key);
                count++;
            }
        }
        return count;
    }
    /**
     * Check if entry is expired
     */
    isExpired(entry) {
        if (entry.ttl === 0)
            return false;
        return Date.now() - entry.cachedAt > entry.ttl;
    }
    /**
     * Compute SHA256 hash of content
     */
    hashContent(content) {
        return createHash("sha256").update(content).digest("hex");
    }
}
/**
 * Singleton cache instance
 */
let cacheInstance = null;
/**
 * Get the singleton cache instance
 */
export function getASTCache() {
    if (!cacheInstance) {
        cacheInstance = new ASTCache();
    }
    return cacheInstance;
}
//# sourceMappingURL=cache.js.map