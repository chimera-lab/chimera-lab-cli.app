"""Fixer for ordered list numbering in markdown files.

This fixer automatically renumbers ordered lists to follow sequential
numbering (1, 2, 3...) while preserving indentation and content.
"""

from pathlib import Path
from typing import Tuple
import re

from cmrlab.utils.fixers.base import BaseFixer


class OrderedListFixer(BaseFixer):
    """Fixes ordered list numbering to be sequential.
    
    Renumbers lists to start at 1 and increment sequentially,
    while preserving:
    - Indentation levels
    - List item content
    - List separation (blank lines between lists)
    """
    
    ORDERED_LIST_PATTERN = r'^(\s*)(\d+)\.\s+(.*)$'
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Fix ordered list numbering in content.
        
        Args:
            content: Original file content
            
        Returns:
            Tuple of (fixed_content, number_of_fixes)
        """
        if not self.is_enabled():
            return content, 0
        
        lines = content.split('\n')
        fixed_lines = []
        fixes_count = 0
        
        current_list_number = 0
        current_indent = None
        had_blank_line = False
        
        list_pattern = self.compile_pattern(self.ORDERED_LIST_PATTERN)
        
        for line in lines:
            match = list_pattern.match(line)
            
            if match:
                indent = match.group(1)
                old_number = int(match.group(2))
                content_part = match.group(3)
                
                # Check if starting new list (different indent or after blank+content)
                is_new_list = (
                    current_indent is None or 
                    indent != current_indent or 
                    had_blank_line
                )
                
                if is_new_list:
                    current_list_number = 1
                    current_indent = indent
                else:
                    current_list_number += 1
                
                # Check if fix needed
                if old_number != current_list_number:
                    fixed_line = f"{indent}{current_list_number}. {content_part}"
                    fixed_lines.append(fixed_line)
                    fixes_count += 1
                else:
                    fixed_lines.append(line)
                
                had_blank_line = False
            elif line.strip() == '':
                fixed_lines.append(line)
                # Don't immediately mark as blank
            else:
                fixed_lines.append(line)
                # Check if this ends the list
                if line.startswith('#'):
                    # Header ends list
                    current_indent = None
                    current_list_number = 0
                    had_blank_line = True
                elif current_indent is not None:
                    # Check if line is part of list (indented)
                    min_indent = len(current_indent) + 1
                    if not line.startswith(' ' * min_indent):
                        # Not indented = ends list
                        had_blank_line = True
                else:
                    had_blank_line = True
        
        fixed_content = '\n'.join(fixed_lines)
        return fixed_content, fixes_count
    
    def is_enabled(self) -> bool:
        """Check if ordered list fixing is enabled.
        
        Returns:
            True if enabled in template configuration
        """
        try:
            return self.config.validation_rules.ordered_lists.enabled
        except AttributeError:
            return True
