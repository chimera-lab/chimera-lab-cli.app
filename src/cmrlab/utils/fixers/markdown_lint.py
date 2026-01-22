"""Markdown linting auto-fixer using pymarkdownlnt.

Integrates pymarkdownlnt's fix command into the documentation fixer system,
applying automatic corrections for 18 common markdown formatting issues.
"""

from pathlib import Path
from typing import Tuple

from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.validators.markdown_lint import MarkdownLintValidator


class MarkdownLintFixer(BaseFixer):
    """Auto-fixes markdown formatting issues using pymarkdownlnt.
    
    Applies pymarkdownlnt fix command to correct common issues like:
    - Trailing spaces (MD009)
    - Hard tabs (MD010)
    - Multiple blank lines (MD012)
    - Header spacing (MD022, MD023)
    - List spacing (MD032)
    - And 13+ more formatting rules
    
    This is a file-based fixer (not content-based) because pymarkdownlnt
    operates on files directly.
    """
    
    def __init__(self, repo_path: Path, config):
        """Initialize markdown lint fixer.
        
        Args:
            repo_path: Path to repository root
            config: TemplateConfig instance
        """
        super().__init__(repo_path, config)
        self.validator = MarkdownLintValidator(repo_path, config)
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Not implemented - use fix_file() instead.
        
        This fixer operates on files directly because pymarkdownlnt
        needs file paths, not content strings.
        
        Args:
            content: Markdown content (ignored)
            
        Returns:
            Tuple of (unchanged content, 0 fixes)
        """
        # Content-based fixing not supported for pymarkdownlnt
        # Use fix_file() instead
        return content, 0
    
    def fix_file(self, file_path: Path) -> int:
        """Apply markdown linting fixes to a file.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            Number of issues fixed
        """
        return self.validator.fix_file(file_path)
    
    def is_enabled(self) -> bool:
        """Check if markdown linting is enabled.
        
        Returns:
            True if markdown validation is enabled in config
        """
        return self.validator.is_enabled()
