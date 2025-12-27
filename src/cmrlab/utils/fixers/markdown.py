"""Markdown formatting fixer.

Automatically fixes markdown formatting issues like MD032 (blank lines
around lists) and trailing whitespace.
"""

import re
from typing import Tuple, List

from cmrlab.utils.fixers.base import BaseFixer


class MarkdownFixer(BaseFixer):
    """Fixes markdown formatting issues.
    
    Fixes:
    - MD032: Missing blank lines around lists
    - Trailing whitespace at end of lines
    - Inconsistent list markers (converts all to -)
    """
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Fix markdown formatting issues.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, number_of_fixes_applied)
        """
        if not self.is_enabled():
            return content, 0
        
        lines = content.split("\n")
        fixed_lines = []
        fixes_applied = 0
        
        # Fix trailing whitespace
        if self.config.validation_rules.markdown.check_trailing_whitespace:
            for line in lines:
                fixed_line = line.rstrip()
                if fixed_line != line:
                    fixes_applied += 1
                fixed_lines.append(fixed_line)
        else:
            fixed_lines = lines
        
        # Fix list spacing (MD032)
        if self.config.validation_rules.markdown.check_list_spacing:
            fixed_lines, spacing_fixes = self._fix_list_spacing(fixed_lines)
            fixes_applied += spacing_fixes
        
        # Normalize list markers
        if self.config.validation_rules.markdown.check_list_markers:
            fixed_lines, marker_fixes = self._normalize_list_markers(
                fixed_lines
            )
            fixes_applied += marker_fixes
        
        fixed_content = "\n".join(fixed_lines)
        return fixed_content, fixes_applied
    
    def _fix_list_spacing(self, lines: List[str]) -> Tuple[List[str], int]:
        """Add blank lines around lists (MD032).
        
        Args:
            lines: List of content lines
            
        Returns:
            Tuple of (fixed_lines, number_of_fixes)
        """
        fixed_lines = []
        fixes = 0
        list_pattern = re.compile(r"^\s*[-*+]\s+.+$|^\s*\d+\.\s+.+$")
        
        in_list = False
        list_start = 0
        
        for i, line in enumerate(lines):
            is_list_item = list_pattern.match(line) is not None
            
            if is_list_item and not in_list:
                # List starting
                in_list = True
                list_start = i
                
                # Add blank line before if needed
                if i > 0 and fixed_lines and fixed_lines[-1].strip() != "":
                    fixed_lines.append("")
                    fixes += 1
            
            elif not is_list_item and in_list and line.strip() != "":
                # List ending - add blank line after if needed
                in_list = False
                fixed_lines.append("")
                fixes += 1
            
            fixed_lines.append(line)
        
        return fixed_lines, fixes
    
    def _normalize_list_markers(
        self, lines: List[str]
    ) -> Tuple[List[str], int]:
        """Normalize list markers to dash (-).
        
        Args:
            lines: List of content lines
            
        Returns:
            Tuple of (fixed_lines, number_of_fixes)
        """
        fixed_lines = []
        fixes = 0
        list_pattern = re.compile(r"^(\s*)([-*+])\s+(.+)$")
        
        for line in lines:
            match = list_pattern.match(line)
            if match and match.group(2) != "-":
                # Convert * or + to -
                indent = match.group(1)
                text = match.group(3)
                fixed_line = f"{indent}- {text}"
                fixed_lines.append(fixed_line)
                fixes += 1
            else:
                fixed_lines.append(line)
        
        return fixed_lines, fixes
    
    def is_enabled(self) -> bool:
        """Check if markdown fixing is enabled."""
        return (
            self.config.validation_rules.markdown.enabled
            and (
                self.config.validation_rules.markdown.check_trailing_whitespace
                or self.config.validation_rules.markdown.check_list_spacing
                or self.config.validation_rules.markdown.check_list_markers
            )
        )
