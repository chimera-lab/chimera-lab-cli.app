"""Tests for cache management with TTL support."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cmrlab.core.cache import CacheManager, CacheMetadata, CachedData


class TestCacheMetadata:
    """Tests for CacheMetadata."""
    
    def test_create_metadata(self):
        """Test creating cache metadata."""
        metadata = CacheMetadata(ttl_seconds=300)
        
        assert metadata.ttl_seconds == 300
        assert metadata.source == "local"
        assert metadata.version == "1.0.0"
        assert isinstance(metadata.cached_at, datetime)
    
    def test_is_not_expired_with_valid_ttl(self):
        """Test cache is not expired within TTL."""
        metadata = CacheMetadata(ttl_seconds=300)  # 5 minutes
        
        assert not metadata.is_expired()
    
    def test_is_expired_with_past_ttl(self):
        """Test cache is expired when TTL has passed."""
        # Create metadata with timestamp 10 minutes ago
        past_time = datetime.now(timezone.utc) - timedelta(minutes=10)
        metadata = CacheMetadata(
            cached_at=past_time,
            ttl_seconds=300  # 5 minutes TTL
        )
        
        assert metadata.is_expired()
    
    def test_never_expires_without_ttl(self):
        """Test cache never expires when TTL is None."""
        past_time = datetime.now(timezone.utc) - timedelta(days=365)
        metadata = CacheMetadata(cached_at=past_time, ttl_seconds=None)
        
        assert not metadata.is_expired()
    
    def test_time_until_expiry_valid(self):
        """Test calculating time until expiry."""
        metadata = CacheMetadata(ttl_seconds=300)
        
        time_left = metadata.time_until_expiry()
        assert time_left is not None
        assert 290 < time_left.total_seconds() <= 300
    
    def test_time_until_expiry_expired(self):
        """Test time until expiry for expired cache."""
        past_time = datetime.now(timezone.utc) - timedelta(minutes=10)
        metadata = CacheMetadata(cached_at=past_time, ttl_seconds=300)
        
        time_left = metadata.time_until_expiry()
        assert time_left == timedelta(0)
    
    def test_time_until_expiry_no_ttl(self):
        """Test time until expiry when no TTL set."""
        metadata = CacheMetadata(ttl_seconds=None)
        
        assert metadata.time_until_expiry() is None


class TestCachedData:
    """Tests for CachedData."""
    
    def test_create_cached_data(self):
        """Test creating cached data."""
        test_data = {"items": ["a", "b", "c"]}
        cached = CachedData.create(
            data=test_data,
            ttl_seconds=300,
            source="github"
        )
        
        assert cached.data == test_data
        assert cached.metadata.ttl_seconds == 300
        assert cached.metadata.source == "github"
    
    def test_create_with_defaults(self):
        """Test creating cached data with default values."""
        test_data = {"count": 42}
        cached = CachedData.create(data=test_data)
        
        assert cached.data == test_data
        assert cached.metadata.ttl_seconds is None
        assert cached.metadata.source == "local"


class TestCacheManager:
    """Tests for CacheManager."""
    
    def test_init_creates_cache_directory(self, tmp_path: Path):
        """Test cache manager creates cache directory."""
        manager = CacheManager(tmp_path)
        
        assert manager.cache_dir.exists()
        assert manager.cache_dir == tmp_path / ".chimera-lab" / ".cache"
    
    def test_save_and_load(self, tmp_path: Path):
        """Test saving and loading cached data."""
        manager = CacheManager(tmp_path)
        test_data = {"issues": ["issue1", "issue2"]}
        
        manager.save("issues", test_data, ttl_seconds=300)
        
        cached = manager.load("issues")
        assert cached is not None
        assert cached.data == test_data
        assert cached.metadata.ttl_seconds == 300
    
    def test_save_with_default_ttl(self, tmp_path: Path):
        """Test saving uses default TTL when not specified."""
        manager = CacheManager(tmp_path)
        test_data = {"issues": []}
        
        manager.save("issues", test_data)  # No TTL specified
        
        cached = manager.load("issues")
        assert cached is not None
        assert cached.metadata.ttl_seconds == 300  # Default for "issues"
    
    def test_load_nonexistent_cache(self, tmp_path: Path):
        """Test loading non-existent cache returns None."""
        manager = CacheManager(tmp_path)
        
        cached = manager.load("nonexistent")
        assert cached is None
    
    def test_load_invalid_json(self, tmp_path: Path):
        """Test loading invalid JSON returns None."""
        manager = CacheManager(tmp_path)
        cache_file = manager._get_cache_file("broken")
        cache_file.write_text("{ invalid json }")
        
        cached = manager.load("broken")
        assert cached is None
    
    def test_is_valid_fresh_cache(self, tmp_path: Path):
        """Test is_valid returns True for fresh cache."""
        manager = CacheManager(tmp_path)
        manager.save("issues", {"data": "test"}, ttl_seconds=300)
        
        assert manager.is_valid("issues")
    
    def test_is_valid_expired_cache(self, tmp_path: Path):
        """Test is_valid returns False for expired cache."""
        manager = CacheManager(tmp_path)
        
        # Create expired cache by manually setting old timestamp
        cached_data = CachedData.create(
            data={"data": "test"},
            ttl_seconds=1  # 1 second TTL
        )
        cached_data.metadata.cached_at = datetime.now(timezone.utc) - timedelta(seconds=10)
        
        cache_file = manager._get_cache_file("expired")
        cache_file.write_text(cached_data.model_dump_json())
        
        assert not manager.is_valid("expired")
    
    def test_is_valid_nonexistent(self, tmp_path: Path):
        """Test is_valid returns False for non-existent cache."""
        manager = CacheManager(tmp_path)
        
        assert not manager.is_valid("nonexistent")
    
    def test_invalidate_existing_cache(self, tmp_path: Path):
        """Test invalidating existing cache."""
        manager = CacheManager(tmp_path)
        manager.save("issues", {"data": "test"})
        
        result = manager.invalidate("issues")
        assert result is True
        assert not manager._get_cache_file("issues").exists()
    
    def test_invalidate_nonexistent_cache(self, tmp_path: Path):
        """Test invalidating non-existent cache."""
        manager = CacheManager(tmp_path)
        
        result = manager.invalidate("nonexistent")
        assert result is False
    
    def test_invalidate_all(self, tmp_path: Path):
        """Test invalidating all caches."""
        manager = CacheManager(tmp_path)
        manager.save("issues", {"data": "1"})
        manager.save("labels", {"data": "2"})
        manager.save("milestones", {"data": "3"})
        
        count = manager.invalidate_all()
        assert count == 3
        assert not manager._get_cache_file("issues").exists()
        assert not manager._get_cache_file("labels").exists()
        assert not manager._get_cache_file("milestones").exists()
    
    def test_invalidate_all_empty_dir(self, tmp_path: Path):
        """Test invalidating all when no caches exist."""
        manager = CacheManager(tmp_path)
        
        count = manager.invalidate_all()
        assert count == 0
    
    def test_get_stats_empty(self, tmp_path: Path):
        """Test getting stats when no caches exist."""
        manager = CacheManager(tmp_path)
        
        stats = manager.get_stats()
        assert stats["total_caches"] == 0
        assert stats["valid_caches"] == 0
        assert stats["expired_caches"] == 0
        assert stats["caches"] == []
    
    def test_get_stats_with_caches(self, tmp_path: Path):
        """Test getting stats with valid and expired caches."""
        manager = CacheManager(tmp_path)
        
        # Save fresh cache
        manager.save("issues", {"data": "fresh"}, ttl_seconds=300)
        
        # Create expired cache
        expired_data = CachedData.create(data={"data": "old"}, ttl_seconds=1)
        expired_data.metadata.cached_at = datetime.now(timezone.utc) - timedelta(seconds=10)
        cache_file = manager._get_cache_file("labels")
        cache_file.write_text(expired_data.model_dump_json())
        
        stats = manager.get_stats()
        assert stats["total_caches"] == 2
        assert stats["valid_caches"] == 1
        assert stats["expired_caches"] == 1
        assert len(stats["caches"]) == 2
        
        # Check cache details
        issues_cache = next(c for c in stats["caches"] if c["key"] == "issues")
        assert not issues_cache["expired"]
        assert "expires_in_seconds" in issues_cache
        
        labels_cache = next(c for c in stats["caches"] if c["key"] == "labels")
        assert labels_cache["expired"]
    
    def test_cleanup_expired(self, tmp_path: Path):
        """Test cleaning up expired caches."""
        manager = CacheManager(tmp_path)
        
        # Save fresh cache
        manager.save("issues", {"data": "fresh"}, ttl_seconds=300)
        
        # Create expired cache
        expired_data = CachedData.create(data={"data": "old"}, ttl_seconds=1)
        expired_data.metadata.cached_at = datetime.now(timezone.utc) - timedelta(seconds=10)
        cache_file = manager._get_cache_file("labels")
        cache_file.write_text(expired_data.model_dump_json())
        
        count = manager.cleanup_expired()
        assert count == 1
        assert manager._get_cache_file("issues").exists()
        assert not manager._get_cache_file("labels").exists()
    
    def test_cleanup_expired_none(self, tmp_path: Path):
        """Test cleanup when no expired caches exist."""
        manager = CacheManager(tmp_path)
        manager.save("issues", {"data": "fresh"}, ttl_seconds=300)
        
        count = manager.cleanup_expired()
        assert count == 0
    
    def test_default_ttl_values(self, tmp_path: Path):
        """Test default TTL values for different cache types."""
        manager = CacheManager(tmp_path)
        
        assert manager.DEFAULT_TTL["issues"] == 300
        assert manager.DEFAULT_TTL["labels"] == 600
        assert manager.DEFAULT_TTL["milestones"] == 600
        assert manager.DEFAULT_TTL["github_api"] == 180


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
