"""AST caching for markdown parsing performance optimization.

Provides caching layer for parsed markdown AST to avoid redundant parsing
when multiple validators process the same files. Uses content hash to
detect changes and invalidate cache entries automatically.
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from markdown_it.token import Token

from cmrlab.core.markdown_ast import MarkdownASTParser


class ASTCache:
    """Cache for parsed markdown AST with automatic invalidation.
    
    Maintains a mapping of (file_path, content_hash) -> tokens to avoid
    re-parsing files that haven't changed. Particularly beneficial when
    multiple validators process the same document.
    
    Example:
        cache = ASTCache()
        parser = MarkdownASTParser()
        
        # First call parses
        tokens1 = cache.get_or_parse(path, content, parser)
        
        # Second call with same content returns cached tokens
        tokens2 = cache.get_or_parse(path, content, parser)
        
        assert tokens1 is tokens2  # Same object from cache
    """
    
    def __init__(self):
        """Initialize empty cache."""
        self._cache: Dict[str, Tuple[str, List[Token]]] = {}
        self._hits = 0
        self._misses = 0
    
    def get_or_parse(
        self,
        file_path: Path,
        content: str,
        parser: Optional[MarkdownASTParser] = None
    ) -> List[Token]:
        """Get cached tokens or parse if not cached or content changed.
        
        Args:
            file_path: Path to markdown file (used as cache key)
            content: Current file content
            parser: MarkdownASTParser instance (creates new if None)
            
        Returns:
            List of markdown-it tokens (cached or freshly parsed)
        """
        if parser is None:
            parser = MarkdownASTParser()
        
        # Create cache key
        cache_key = str(file_path)
        content_hash = self._hash_content(content)
        
        # Check cache
        if cache_key in self._cache:
            cached_hash, cached_tokens = self._cache[cache_key]
            
            if cached_hash == content_hash:
                self._hits += 1
                return cached_tokens
        
        # Cache miss - parse and store
        self._misses += 1
        tokens = parser.parse(content)
        self._cache[cache_key] = (content_hash, tokens)
        
        return tokens
    
    def invalidate(self, file_path: Optional[Path] = None):
        """Invalidate cache entries.
        
        Args:
            file_path: Specific file to invalidate, or None to clear all
        """
        if file_path is None:
            self._cache.clear()
        else:
            cache_key = str(file_path)
            self._cache.pop(cache_key, None)
    
    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics.
        
        Returns:
            Dict with hits, misses, size, and hit_rate
        """
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0.0
        
        return {
            "hits": self._hits,
            "misses": self._misses,
            "size": len(self._cache),
            "hit_rate": round(hit_rate, 2)
        }
    
    def reset_stats(self):
        """Reset hit/miss counters (keeps cache entries)."""
        self._hits = 0
        self._misses = 0
    
    @staticmethod
    def _hash_content(content: str) -> str:
        """Generate hash of content for cache key.
        
        Args:
            content: File content string
            
        Returns:
            SHA256 hash (first 16 chars for compactness)
        """
        return hashlib.sha256(content.encode()).hexdigest()[:16]


# Global singleton instance for shared caching across validators
_global_cache: Optional[ASTCache] = None


def get_ast_cache() -> ASTCache:
    """Get global AST cache instance (singleton).
    
    Returns:
        Shared ASTCache instance
    """
    global _global_cache
    if _global_cache is None:
        _global_cache = ASTCache()
    return _global_cache


def clear_ast_cache():
    """Clear global AST cache (useful for testing)."""
    global _global_cache
    if _global_cache is not None:
        _global_cache.invalidate()
        _global_cache.reset_stats()
