"""Fixer for code block language specification in markdown files.

This fixer adds language specifiers to code blocks when the language
can be reliably detected using pygments.
"""

from pathlib import Path
from typing import Tuple, Optional, List
import re

from cmrlab.utils.fixers.base import BaseFixer

# Optional: Try to import pygments for language detection
try:
    from pygments.lexers import guess_lexer
    from pygments.util import ClassNotFound
    PYGMENTS_AVAILABLE = True
except ImportError:
    PYGMENTS_AVAILABLE = False


class CodeBlockFormatFixer(BaseFixer):
    """Fixes code blocks by adding language specifiers.
    
    Only adds language when detection is confident (pygments available
    and clear match). Does not modify blocks that already have a language.
    """
    
    CODE_FENCE_PATTERN = r'^```(\w*)$'
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Add language specifiers to code blocks.
        
        Args:
            content: Original file content
            
        Returns:
            Tuple of (fixed_content, number_of_fixes)
        """
        if not self.is_enabled():
            return content, 0
        
        if not PYGMENTS_AVAILABLE:
            # Cannot fix without language detection
            return content, 0
        
        lines = content.split('\n')
        fixed_lines = []
        fixes_count = 0
        
        fence_pattern = self.compile_pattern(self.CODE_FENCE_PATTERN)
        in_code_block = False  # Track if we're inside a code block
        
        i = 0
        while i < len(lines):
            line = lines[i]
            match = fence_pattern.match(line)
            
            if match and line.startswith('```'):
                language = match.group(1)
                
                # Check if this is a closing fence (we're already in a block)
                if in_code_block:
                    # This is a closing fence, just add it and toggle state
                    fixed_lines.append(line)
                    in_code_block = False
                    i += 1
                    continue
                
                # This is an opening fence
                in_code_block = True
                
                # Only fix if language is missing
                if not language or language.strip() == '':
                    # Extract code block
                    block_start = i + 1
                    block_end = self._find_code_block_end(lines, block_start)
                    
                    if block_end is not None:
                        code_content = '\n'.join(lines[block_start:block_end])
                        detected_lang = self._detect_language(code_content)
                        
                        if detected_lang:
                            # Fix: add detected language
                            fixed_lines.append(f'```{detected_lang}')
                            fixes_count += 1
                        else:
                            # No confident detection, keep original
                            fixed_lines.append(line)
                        
                        # Add code content
                        fixed_lines.extend(lines[block_start:block_end + 1])
                        in_code_block = False  # Block is now closed
                        i = block_end + 1
                        continue
                
                fixed_lines.append(line)
            else:
                fixed_lines.append(line)
            
            i += 1
        
        fixed_content = '\n'.join(fixed_lines)
        return fixed_content, fixes_count
    
    def _find_code_block_end(
        self,
        lines: List[str],
        start: int
    ) -> Optional[int]:
        """Find the closing fence of a code block.
        
        Args:
            lines: All file lines
            start: Line index where code block content starts
            
        Returns:
            Line index of closing fence, or None if not found
        """
        for i in range(start, len(lines)):
            if lines[i].strip() == '```':
                return i
        return None
    
    def _detect_language(self, code: str) -> Optional[str]:
        """Detect code language using pygments.
        
        Args:
            code: Code block content
            
        Returns:
            Detected language alias or None
        """
        if not PYGMENTS_AVAILABLE or not code.strip():
            return None
        
        try:
            lexer = guess_lexer(code.strip())
            
            # Reject generic "Text only" matches
            if lexer.name.lower() in ['text only', 'text']:
                return None
            
            # Return primary alias
            if lexer.aliases:
                return lexer.aliases[0]
            
            return None
        except (ClassNotFound, Exception):
            return None
    
    def is_enabled(self) -> bool:
        """Check if code block format fixing is enabled.
        
        Returns:
            True if enabled in template configuration
        """
        try:
            return self.config.validation_rules.code_block_format.enabled
        except AttributeError:
            return True
