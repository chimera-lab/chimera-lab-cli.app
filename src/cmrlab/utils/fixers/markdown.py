"""Markdown formatting fixer.

Applies mdformat linter to automatically fix markdown formatting issues.
Uses mdformat for standardized markdown formatting.
"""

import re
from typing import Tuple, List, Optional
from pathlib import Path

from cmrlab.utils.fixers.base import BaseFixer


class MarkdownFixer(BaseFixer):
    """Fixes markdown formatting issues using mdformat linter.
    
    Applies mdformat to:
    - Standardize list formatting
    - Fix line breaks and spacing
    - Normalize markdown syntax
    - Remove trailing whitespace
    - Fix heading spacing
    
    Note: Skips files with YAML frontmatter (between ---) to preserve metadata.
    """
    
    def _has_yaml_frontmatter(self, content: str) -> bool:
        """Check if content has YAML frontmatter (starts with ---).
        
        Args:
            content: File content to check
            
        Returns:
            True if file has YAML frontmatter
        """
        lines = content.lstrip().split("\n")
        if not lines:
            return False
        
        # Check if first line is --- (YAML frontmatter delimiter)
        first_line = lines[0].strip()
        return first_line == "---"
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Fix markdown formatting issues using mdformat.
        
        Skips files with YAML frontmatter to preserve metadata structure.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, 1 if changes were made else 0)
        """
        if not self.is_enabled():
            return content, 0
        
        # Skip files with YAML frontmatter (e.g., agent files)
        if self._has_yaml_frontmatter(content):
            return content, 0
        
        try:
            import mdformat
            
            # Apply mdformat with conservative options
            fixed_content = mdformat.text(
                content,
                options={
                    "wrap": "no",  # Don't wrap text
                    "number": False,  # Don't renumber ordered lists
                }
            )
            
            # Check if any changes were made
            was_changed = 1 if fixed_content != content else 0
            
            return fixed_content, was_changed
            
        except ImportError:
            # mdformat not installed, return original content
            return content, 0
        except Exception:
            # mdformat failed, return original content
            return content, 0
    
    def is_enabled(self) -> bool:
        """Check if markdown fixing is enabled."""
        return self.config.validation_rules.markdown.enabled

