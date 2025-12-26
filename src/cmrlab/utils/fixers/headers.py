"""Header emoji prefix fixer.

Automatically adds emoji prefixes to headers that are missing them,
respecting template-specific emoji rules.
"""

import re
from typing import Tuple

from cmrlab.utils.fixers.base import BaseFixer


class HeaderFixer(BaseFixer):
    """Fixes headers by adding emoji prefixes when required.
    
    Adds emoji prefixes to headers that don't have them, according to
    template validation rules. Skips H1 headers (file title).
    """
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Add emoji prefixes to headers.
        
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
        
        for line in lines:
            fixed_line, was_fixed = self._fix_header_line(line)
            fixed_lines.append(fixed_line)
            if was_fixed:
                fixes_applied += 1
        
        fixed_content = "\n".join(fixed_lines)
        return fixed_content, fixes_applied
    
    def _fix_header_line(self, line: str) -> Tuple[str, bool]:
        """Fix a single line if it's a header without emoji.
        
        Args:
            line: A single line from markdown
            
        Returns:
            Tuple of (fixed_line, was_fixed)
        """
        # Match header pattern
        match = re.match(r"^(#{1,6})\s+(.+)$", line.strip())
        if not match:
            return line, False
        
        level = len(match.group(1))
        text = match.group(2).strip()
        
        # Skip H1 (file title)
        if level == 1:
            return line, False
        
        # Check if already has emoji
        if re.match(r"^[:\w]+:", text):
            return line, False
        
        # Get default emoji based on level
        emoji = self._get_default_emoji(level)
        
        # Build fixed line with proper indentation
        indent = len(line) - len(line.lstrip())
        fixed_line = " " * indent + "#" * level + f" {emoji} {text}"
        
        return fixed_line, True
    
    def _get_default_emoji(self, level: int) -> str:
        """Get default emoji for header level.
        
        Args:
            level: Header level (2-6)
            
        Returns:
            Emoji string (with colons, e.g., ":book:")
        """
        # Common emoji for different header levels
        level_emojis = {
            2: ":book:",
            3: ":memo:",
            4: ":clipboard:",
            5: ":pencil:",
            6: ":small_orange_diamond:",
        }
        
        return level_emojis.get(level, ":small_orange_diamond:")
    
    def is_enabled(self) -> bool:
        """Check if header emoji fixing is enabled."""
        return (
            self.config.validation_rules.headers.enabled
            and self.config.validation_rules.headers.require_emoji_prefix
        )
