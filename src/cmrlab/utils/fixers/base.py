"""Abstract base class for documentation fixers.

This module provides BaseFixer, which defines the standard interface
that all fixers must implement. Fixers are responsible for automatically
correcting documentation issues found by validators.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple, Pattern
import re

from cmrlab.core.file_processor import UnifiedFileProcessor
from cmrlab.core.template_config import TemplateConfig


class BaseFixer(ABC):
    """Abstract base class for all documentation fixers.
    
    All fixers should inherit from this class and implement the fix()
    method. This ensures a consistent interface and allows the DocsFixerOrchestrator
    to manage all fixers uniformly.
    
    Fixers transform file content to correct issues found by validators,
    respecting template-specific rules.
    
    Attributes:
        repo_path: Absolute path to the repository being fixed
        config: Template configuration with validation rules
    
    Example usage:
    
        class MyFixer(BaseFixer):
            def fix(self, content: str) -> Tuple[str, int]:
                if not self.is_enabled():
                    return content, 0
                
                # Apply fixes
                fixed_content = content
                issues_fixed = 0
                # ... fixing logic ...
                return fixed_content, issues_fixed
            
            def is_enabled(self) -> bool:
                return self.config.validation_rules.my_feature.enabled
    """
    
    def __init__(self, repo_path: Path, config: TemplateConfig):
        """Initialize fixer with repository path and configuration.
        
        Args:
            repo_path: Absolute path to repository root
            config: Template configuration with validation rules
        """
        self.repo_path = repo_path.resolve()
        self.config = config
        
        # Use shared file processor for caching (same as validators)
        self._file_processor = UnifiedFileProcessor(repo_path, config)
    
    @abstractmethod
    def fix(self, content: str) -> Tuple[str, int]:
        """Apply fixes to content and return fixed content with count.
        
        Args:
            content: Original file content
            
        Returns:
            Tuple of (fixed_content, number_of_fixes_applied)
            
        Raises:
            Exception: If fixing fails
        """
    
    def is_enabled(self) -> bool:
        """Check if this fixer should run for current template.
        
        Returns:
            True if fixer is enabled, False otherwise
        """
        return True
    
    def compile_pattern(self, pattern: str, flags: int = 0) -> Pattern[str]:
        """Compile regex pattern with caching.
        
        Args:
            pattern: Regex pattern string
            flags: Optional regex flags
            
        Returns:
            Compiled regex pattern
        """
        return self._file_processor.compile_pattern(pattern, flags)
    
    def get_cached_content(self, file_path: Path) -> str:
        """Get file content with caching.
        
        Args:
            file_path: Path to file to read
            
        Returns:
            File content as string
        """
        try:
            return self._file_processor.get_cached_content(file_path)
        except (FileNotFoundError, UnicodeDecodeError):
            return ""
    
    def has_headers(self, file_path: Path) -> bool:
        """Check if file contains headers (early exit optimization).
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            True if file contains markdown headers
        """
        return self._file_processor.has_headers(file_path)
    
    def has_links(self, file_path: Path) -> bool:
        """Check if file contains links (early exit optimization).
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            True if file contains markdown links
        """
        return self._file_processor.has_links(file_path)
    
    def has_emojis(self, file_path: Path) -> bool:
        """Check if file contains emojis (early exit optimization).
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            True if file contains emoji characters
        """
        return self._file_processor.has_emojis(file_path)
    
    def is_empty_or_minimal(self, file_path: Path) -> bool:
        """Check if file is empty or minimal (early exit optimization).
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            True if file has minimal content
        """
        return self._file_processor.is_empty_or_minimal(file_path)
    
    def fix_file(self, file_path: Path) -> Tuple[bool, int]:
        """Apply fixes to a file and save it.
        
        Args:
            file_path: Path to file to fix
            
        Returns:
            Tuple of (was_modified, number_of_fixes_applied)
            
        Raises:
            Exception: If file operations fail
        """
        try:
            content = self.get_cached_content(file_path)
            fixed_content, issues_fixed = self.fix(content)
            
            if fixed_content != content:
                file_path.write_text(fixed_content, encoding="utf-8")
                return (True, issues_fixed)
            
            return (False, 0)
        
        except Exception as e:
            raise Exception(
                f"Failed to fix {file_path.name}: {e}"
            ) from e
    
    def dry_run_file(self, file_path: Path) -> Tuple[str, int]:
        """Show what fixes would be applied without saving.
        
        Args:
            file_path: Path to file to analyze
            
        Returns:
            Tuple of (fixed_content, number_of_fixes)
            
        Raises:
            Exception: If file operations fail
        """
        try:
            content = self.get_cached_content(file_path)
            fixed_content, issues_fixed = self.fix(content)
            return (fixed_content, issues_fixed)
        
        except Exception as e:
            raise Exception(
                f"Failed to dry-run {file_path.name}: {e}"
            ) from e
