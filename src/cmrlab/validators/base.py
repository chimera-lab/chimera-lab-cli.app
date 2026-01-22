"""Abstract base class for all documentation validators.

This module provides BaseValidator, which defines the standard interface
that all validators must implement. This ensures consistency and allows
for easy addition of new validators.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Pattern
import re

from cmrlab.core.file_filter import get_markdown_files
from cmrlab.core.file_processor import UnifiedFileProcessor
from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.validation import ValidationIssue
from cmrlab.utils.emoji import normalize_text_to_shortcodes


class BaseValidator(ABC):
    """Abstract base class for all validators.
    
    All validators should inherit from this class and implement the validate()
    method. This ensures a consistent interface and allows the DocsValidator
    orchestrator to manage all validators uniformly.
    
    Attributes:
        repo_path: Absolute path to the repository being validated
        config: Template configuration with validation rules
    
    Example usage:
    
        class MyValidator(BaseValidator):
            def validate(self) -> List[ValidationIssue]:
                if not self.is_enabled():
                    return []
                
                issues = []
                # Validation logic here
                return issues
            
            def is_enabled(self) -> bool:
                return self.config.validation_rules.my_feature.enabled
    """
    
    def __init__(self, repo_path: Path, config: TemplateConfig):
        """Initialize validator with repository path and configuration.
        
        Args:
            repo_path: Absolute path to repository root
            config: Template configuration with validation rules
        """
        self.repo_path = repo_path.resolve()
        self.config = config
        self._markdown_files: Optional[List[Path]] = None
        
        # Use shared file processor for caching
        self._file_processor = UnifiedFileProcessor(repo_path, config)
    
    @property
    def name(self) -> str:
        """Get validator name for reporting.
        
        Override this property to provide a custom name.
        Default implementation returns the class name without 'Validator' suffix.
        
        Returns:
            Validator name (e.g., 'Link', 'Header', 'TOC')
        """
        class_name = self.__class__.__name__
        # Remove 'Validator' suffix if present
        if class_name.endswith('Validator'):
            return class_name[:-9]
        return class_name
    
    @abstractmethod
    def validate(self) -> List[ValidationIssue]:
        """Run validation and return list of issues.
        
        This method must be implemented by all concrete validators.
        It should check the repository for issues according to the
        template's validation rules and return a list of problems found.
        
        Returns:
            List of ValidationIssue objects describing any problems found.
            Returns empty list if no issues are found.
        
        Example:
            def validate(self) -> List[ValidationIssue]:
                issues = []
                for file in self.get_markdown_files():
                    if self.has_problem(file):
                        issues.append(ValidationIssue(
                            severity="ERROR",
                            check_type="MY_CHECK",
                            file_path=str(file),
                            message="Problem description"
                        ))
                return issues
        """
    
    def is_enabled(self) -> bool:
        """Check if this validator should run for current template.
        
        Override this method to conditionally enable/disable validation
        based on template configuration. By default, all validators are enabled.
        
        Returns:
            True if validator should run, False to skip
        
        Example:
            def is_enabled(self) -> bool:
                # Only run for templates that require emoji headers
                return self.config.validation_rules.headers.require_emoji
        """
        return True
    
    def get_markdown_files(self) -> List[Path]:
        """Get all markdown files in the repository.
        
        Helper method that returns all .md files while excluding common
        directories like .git, .template, node_modules, etc.
        
        Returns:
            List of Path objects for markdown files
        """
        if self._markdown_files is None:
            self._markdown_files = get_markdown_files(self.repo_path, use_gitignore=True)
        return list(self._markdown_files)

    def _relpath(self, file_path: Path) -> str:
        """Return path relative to repo when possible."""
        try:
            return str(file_path.resolve().relative_to(self.repo_path))
        except ValueError:
            return str(file_path.resolve())
    
    def read_file(self, file_path: Path, raise_on_error: bool = False) -> str:
        """Read file content with advanced caching and emoji normalization.
        
        All Unicode emojis are automatically converted to shortcode format
        (e.g., 📖 → :book:) before validation. This ensures consistent
        emoji handling across all validators.
        
        Args:
            file_path: Path to file to read
            raise_on_error: If True, propagate exceptions for caller handling
        
        Returns:
            File content as string with emojis normalized to shortcodes,
            or empty string if file cannot be read
        """
        try:
            content = self._file_processor.get_cached_content(file_path)
            # Convert all Unicode emojis to shortcodes before validation
            return normalize_text_to_shortcodes(content)
        except Exception:
            if raise_on_error:
                raise
            return ""
    
    def compile_pattern(self, pattern: str, flags: int = 0) -> Pattern[str]:
        """Compile regex pattern with caching.
        
        Args:
            pattern: Regex pattern string
            flags: Optional regex flags
            
        Returns:
            Compiled regex pattern
        """
        return self._file_processor.compile_pattern(pattern, flags)
    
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
    
    def __repr__(self) -> str:
        """String representation for debugging.
        
        Returns:
            Human-readable description of validator
        """
        return (
            f"{self.__class__.__name__}("
            f"enabled={self.is_enabled()}, "
            f"template={self.config.template_name})"
        )
