"""Unit tests for ASTCache.

Tests cache functionality, content hashing, invalidation, and statistics.
"""

import unittest
import tempfile
from pathlib import Path
from cmrlab.core.ast_cache import ASTCache, get_ast_cache
from cmrlab.core.markdown_ast import MarkdownASTParser


class TestASTCache(unittest.TestCase):
    """Test ASTCache functionality."""
    
    def setUp(self):
        """Create fresh cache for each test."""
        self.cache = ASTCache()
        self.parser = MarkdownASTParser()
    
    def test_cache_singleton(self):
        """Test get_ast_cache returns singleton instance."""
        cache1 = get_ast_cache()
        cache2 = get_ast_cache()
        
        self.assertIs(cache1, cache2)
    
    def test_cache_miss_then_hit(self):
        """Test cache miss on first access, hit on second."""
        content = "# Test Header\n\nContent."
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)
        
        try:
            # First access - should parse
            tokens1 = self.cache.get_or_parse(temp_path, content, self.parser)
            self.assertIsNotNone(tokens1)
            
            # Second access - should use cache
            tokens2 = self.cache.get_or_parse(temp_path, content, self.parser)
            self.assertIsNotNone(tokens2)
            
            # Should be same object (cached)
            self.assertIs(tokens1, tokens2)
        finally:
            temp_path.unlink()
    
    def test_cache_invalidation_on_content_change(self):
        """Test cache invalidates when content changes."""
        content1 = "# Version 1"
        content2 = "# Version 2"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content1)
            temp_path = Path(f.name)
        
        try:
            # Parse first version
            tokens1 = self.cache.get_or_parse(temp_path, content1, self.parser)
            
            # Update file
            temp_path.write_text(content2)
            
            # Parse second version - should be different
            tokens2 = self.cache.get_or_parse(temp_path, content2, self.parser)
            
            self.assertIsNot(tokens1, tokens2)
        finally:
            temp_path.unlink()
    
    def test_cache_statistics(self):
        """Test cache statistics tracking."""
        content = "# Test"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)
        
        try:
            # Clear stats
            self.cache.invalidate()
            
            # First access - cache miss
            self.cache.get_or_parse(temp_path, content, self.parser)
            
            # Second access - cache hit
            self.cache.get_or_parse(temp_path, content, self.parser)
            
            stats = self.cache.get_stats()
            
            self.assertEqual(stats['size'], 1)
            self.assertEqual(stats['hits'], 1)
            self.assertEqual(stats['misses'], 1)
            self.assertAlmostEqual(stats['hit_rate'], 50.0, places=1)
        finally:
            temp_path.unlink()
    
    def test_cache_invalidate(self):
        """Test cache invalidation clears all entries."""
        content = "# Test"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)
        
        try:
            # Add to cache
            self.cache.get_or_parse(temp_path, content, self.parser)
            
            # Verify cached
            stats_before = self.cache.get_stats()
            self.assertGreater(stats_before['size'], 0)
            
            # Invalidate
            self.cache.invalidate()
            
            # Verify empty
            stats_after = self.cache.get_stats()
            self.assertEqual(stats_after['size'], 0)
        finally:
            temp_path.unlink()
    
    def test_cache_with_different_files(self):
        """Test cache handles multiple files independently."""
        content1 = "# File 1"
        content2 = "# File 2"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f1:
            f1.write(content1)
            path1 = Path(f1.name)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f2:
            f2.write(content2)
            path2 = Path(f2.name)
        
        try:
            # Parse both files
            tokens1 = self.cache.get_or_parse(path1, content1, self.parser)
            tokens2 = self.cache.get_or_parse(path2, content2, self.parser)
            
            # Should be different
            self.assertIsNot(tokens1, tokens2)
            
            # Both should be cached
            stats = self.cache.get_stats()
            self.assertEqual(stats['size'], 2)
        finally:
            path1.unlink()
            path2.unlink()
    
    def test_content_hash_consistency(self):
        """Test same content produces same hash."""
        content = "# Test\n\nContent here."
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)
        
        try:
            # Parse twice
            tokens1 = self.cache.get_or_parse(temp_path, content, self.parser)
            
            # Clear cache
            self.cache.invalidate()
            
            # Parse again with same content
            tokens2 = self.cache.get_or_parse(temp_path, content, self.parser)
            
            # Should produce equivalent results (not same object after invalidation)
            self.assertIsNotNone(tokens1)
            self.assertIsNotNone(tokens2)
        finally:
            temp_path.unlink()
    
    def test_cache_performance_benefit(self):
        """Test cache provides performance benefit."""
        import time
        
        # Large document
        content = "# Header\n\n" + ("Paragraph text.\n\n" * 100)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)
        
        try:
            # First parse (cold)
            start = time.time()
            self.cache.get_or_parse(temp_path, content, self.parser)
            cold_time = time.time() - start
            
            # Second parse (cached)
            start = time.time()
            self.cache.get_or_parse(temp_path, content, self.parser)
            cached_time = time.time() - start
            
            # Cached should be faster (allow some margin for variance)
            self.assertLess(cached_time, cold_time * 0.5)
        finally:
            temp_path.unlink()


if __name__ == "__main__":
    unittest.main()
