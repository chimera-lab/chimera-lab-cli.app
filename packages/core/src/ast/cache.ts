/**
 * AST Cache
 *
 * Content-based caching for parsed AST with SHA256 hashing and TTL support.
 */

import { createHash } from "node:crypto";
import type Token from "markdown-it/lib/token.mjs";
import { MarkdownASTParser } from "./parser.js";

/**
 * Cache entry with metadata
 */
interface CacheEntry {
  /** Parsed tokens */
  tokens: Token[];
  /** Content hash */
  hash: string;
  /** Timestamp when cached */
  cachedAt: number;
  /** Time-to-live in milliseconds */
  ttl: number;
}

/**
 * AST Cache with content-based hashing
 *
 * Caches parsed AST tokens by file path with optional TTL expiration.
 * Uses SHA256 content hash to detect changes.
 */
export class ASTCache {
  private readonly cache = new Map<string, CacheEntry>();
  private readonly parser: MarkdownASTParser;
  private readonly defaultTtl: number;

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
  getOrParse(filePath: string, content: string, ttl?: number): Token[] {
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
  invalidate(filePath: string): boolean {
    return this.cache.delete(filePath);
  }

  /**
   * Invalidate all cache entries matching a pattern
   */
  invalidatePattern(pattern: RegExp): number {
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
  clear(): void {
    this.cache.clear();
  }

  /**
   * Get cache statistics
   */
  getStats(): { size: number; entries: Array<{ path: string; age: number }> } {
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
  prune(): number {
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
  private isExpired(entry: CacheEntry): boolean {
    if (entry.ttl === 0) return false;
    return Date.now() - entry.cachedAt > entry.ttl;
  }

  /**
   * Compute SHA256 hash of content
   */
  private hashContent(content: string): string {
    return createHash("sha256").update(content).digest("hex");
  }
}

/**
 * Singleton cache instance
 */
let cacheInstance: ASTCache | null = null;

/**
 * Get the singleton cache instance
 */
export function getASTCache(): ASTCache {
  if (!cacheInstance) {
    cacheInstance = new ASTCache();
  }
  return cacheInstance;
}
