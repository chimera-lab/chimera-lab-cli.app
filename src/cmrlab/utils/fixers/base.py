"""Abstract base class for documentation fixers.

This module provides BaseFixer, which defines the standard interface
that all fixers must implement. Fixers are responsible for automatically
correcting documentation issues found by validators.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple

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
        pass
    
    def is_enabled(self) -> bool:
        """Check if this fixer should run for current template.
        
        Returns:
            True if fixer is enabled, False otherwise
        """
        return True
    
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
            content = file_path.read_text(encoding="utf-8")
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
            content = file_path.read_text(encoding="utf-8")
            fixed_content, issues_fixed = self.fix(content)
            return (fixed_content, issues_fixed)
        
        except Exception as e:
            raise Exception(
                f"Failed to dry-run {file_path.name}: {e}"
            ) from e
