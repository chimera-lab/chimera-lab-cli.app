"""Cache management with TTL (Time-To-Live) support.

Provides caching utilities for GitHub API responses and local state management
with automatic expiration and cache invalidation capabilities.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional, TypeVar, Generic

from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)


class CacheMetadata(BaseModel):
    """Metadata for cached data."""
    
    cached_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ttl_seconds: Optional[int] = None
    source: str = "local"  # "local" or "github"
    version: str = "1.0.0"
    
    def is_expired(self) -> bool:
        """Check if cache has expired based on TTL.
        
        Returns:
            True if cache has expired, False otherwise
        """
        if self.ttl_seconds is None:
            return False  # No TTL means never expires
        
        now = datetime.now(timezone.utc)
        expiry_time = self.cached_at + timedelta(seconds=self.ttl_seconds)
        return now > expiry_time
    
    def time_until_expiry(self) -> Optional[timedelta]:
        """Calculate time remaining until cache expires.
        
        Returns:
            Timedelta until expiry, or None if no TTL set
        """
        if self.ttl_seconds is None:
            return None
        
        now = datetime.now(timezone.utc)
        expiry_time = self.cached_at + timedelta(seconds=self.ttl_seconds)
        return expiry_time - now if now < expiry_time else timedelta(0)


class CachedData(BaseModel, Generic[T]):
    """Wrapper for cached data with metadata."""
    
    metadata: CacheMetadata
    data: Dict[str, Any]  # Stores the actual data as dict for flexibility
    
    @classmethod
    def create(
        cls,
        data: Dict[str, Any],
        ttl_seconds: Optional[int] = None,
        source: str = "local"
    ) -> "CachedData":
        """Create cached data with metadata.
        
        Args:
            data: Data to cache
            ttl_seconds: Time-to-live in seconds (None = never expires)
            source: Source of data ("local" or "github")
        
        Returns:
            CachedData instance
        """
        metadata = CacheMetadata(
            ttl_seconds=ttl_seconds,
            source=source
        )
        return cls(metadata=metadata, data=data)


class CacheManager:
    """Manages caching operations with TTL support.
    
    Provides methods to:
    - Load cached data with expiry checking
    - Save data with TTL metadata
    - Invalidate specific or all caches
    - Get cache statistics
    
    Usage:
        cache_mgr = CacheManager(repo_path)
        
        # Save with 1 hour TTL
        cache_mgr.save("issues", data, ttl_seconds=3600)
        
        # Load and check expiry
        cached = cache_mgr.load("issues")
        if cached and not cached.metadata.is_expired():
            data = cached.data
    """
    
    # Default TTL values (in seconds)
    DEFAULT_TTL = {
        "issues": 300,      # 5 minutes
        "labels": 600,      # 10 minutes  
        "milestones": 600,  # 10 minutes
        "github_api": 180,  # 3 minutes for GitHub API calls
    }
    
    def __init__(self, repo_path: Path):
        """Initialize cache manager.
        
        Args:
            repo_path: Path to repository
        """
        self.repo_path = repo_path
        self.cache_dir = repo_path / ".chimera-lab" / ".cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_file(self, cache_key: str) -> Path:
        """Get path to cache file.
        
        Args:
            cache_key: Cache key (e.g., "issues", "labels")
        
        Returns:
            Path to cache file
        """
        return self.cache_dir / f"{cache_key}.json"
    
    def save(
        self,
        cache_key: str,
        data: Dict[str, Any],
        ttl_seconds: Optional[int] = None,
        source: str = "local"
    ) -> None:
        """Save data to cache with metadata.
        
        Args:
            cache_key: Cache key (e.g., "issues", "labels")
            data: Data to cache
            ttl_seconds: Time-to-live in seconds (uses default if None)
            source: Source of data ("local" or "github")
        """
        if ttl_seconds is None:
            ttl_seconds = self.DEFAULT_TTL.get(cache_key)
        
        cached_data = CachedData.create(
            data=data,
            ttl_seconds=ttl_seconds,
            source=source
        )
        
        cache_file = self._get_cache_file(cache_key)
        cache_file.write_text(cached_data.model_dump_json(indent=2))
    
    def load(self, cache_key: str) -> Optional[CachedData]:
        """Load cached data with metadata.
        
        Args:
            cache_key: Cache key (e.g., "issues", "labels")
        
        Returns:
            CachedData if exists and valid, None otherwise
        """
        cache_file = self._get_cache_file(cache_key)
        if not cache_file.exists():
            return None
        
        try:
            data = json.loads(cache_file.read_text())
            return CachedData.model_validate(data)
        except Exception:
            return None
    
    def is_valid(self, cache_key: str) -> bool:
        """Check if cache exists and is not expired.
        
        Args:
            cache_key: Cache key (e.g., "issues", "labels")
        
        Returns:
            True if cache is valid, False otherwise
        """
        cached = self.load(cache_key)
        if cached is None:
            return False
        return not cached.metadata.is_expired()
    
    def invalidate(self, cache_key: str) -> bool:
        """Invalidate (delete) a specific cache.
        
        Args:
            cache_key: Cache key (e.g., "issues", "labels")
        
        Returns:
            True if cache was deleted, False if didn't exist
        """
        cache_file = self._get_cache_file(cache_key)
        if cache_file.exists():
            cache_file.unlink()
            return True
        return False
    
    def invalidate_all(self) -> int:
        """Invalidate all caches in the repository.
        
        Returns:
            Number of caches invalidated
        """
        count = 0
        if self.cache_dir.exists():
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
                count += 1
        return count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics:
            - total_caches: Number of cache files
            - valid_caches: Number of non-expired caches
            - expired_caches: Number of expired caches
            - caches: List of cache details
        """
        stats = {
            "total_caches": 0,
            "valid_caches": 0,
            "expired_caches": 0,
            "caches": []
        }
        
        if not self.cache_dir.exists():
            return stats
        
        for cache_file in self.cache_dir.glob("*.json"):
            cache_key = cache_file.stem
            cached = self.load(cache_key)
            
            stats["total_caches"] += 1
            
            if cached:
                is_expired = cached.metadata.is_expired()
                cache_info = {
                    "key": cache_key,
                    "cached_at": cached.metadata.cached_at.isoformat(),
                    "ttl_seconds": cached.metadata.ttl_seconds,
                    "source": cached.metadata.source,
                    "expired": is_expired,
                    "size_bytes": cache_file.stat().st_size,
                }
                
                if not is_expired:
                    stats["valid_caches"] += 1
                    time_left = cached.metadata.time_until_expiry()
                    if time_left:
                        cache_info["expires_in_seconds"] = int(time_left.total_seconds())
                else:
                    stats["expired_caches"] += 1
                
                stats["caches"].append(cache_info)
        
        return stats
    
    def cleanup_expired(self) -> int:
        """Remove all expired caches.
        
        Returns:
            Number of expired caches removed
        """
        count = 0
        if not self.cache_dir.exists():
            return count
        
        for cache_file in self.cache_dir.glob("*.json"):
            cache_key = cache_file.stem
            cached = self.load(cache_key)
            
            if cached and cached.metadata.is_expired():
                cache_file.unlink()
                count += 1
        
        return count
