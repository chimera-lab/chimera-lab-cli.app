"""Header emoji rules fixer.

Automatically fixes header emoji violations according to chimera-lab standards:
1. H1 must use :file_folder: emoji
2. Typed headers must use specific emoji from RULES.md
3. H2 non-typed must use emoji different from H1
4. H3+ must inherit emoji from parent H2
"""

import re
from pathlib import Path
from typing import Tuple, List, Optional

from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.validators.header_emoji_rules import HeaderEmojiRulesValidator
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.types.markdown import Header


class HeaderEmojiRulesFixer(BaseFixer):
    """Fixes header emoji rule violations."""
    
    @property
    def name(self) -> str:
        """Fixer name."""
        return "HeaderEmojiRules"
    
    def _find_parent_header(self, headers: List[Header], current_index: int, target_level: int) -> Optional[Header]:
        """Find parent header at target level.
        
        Args:
            headers: List of all headers
            current_index: Index of current header
            target_level: Level of parent to find (e.g., 2 for H2)
            
        Returns:
            Parent header or None if not found
        """
        for j in range(current_index - 1, -1, -1):
            if headers[j].level == target_level:
                return headers[j]
        return None
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Apply header emoji fixes to content.
        
        Args:
            content: Original content
            
        Returns:
            Tuple of (fixed_content, fixes_count)
        """
        # This method is required by BaseFixer
        # Use internal fix_content method
        return self.fix_content(content, Path("unknown"))
    
    def fix_content(self, content: str, file_path: Path) -> Tuple[str, int]:
        """Fix header emoji violations in content.
        
        Args:
            content: Original markdown content
            file_path: Path to file being fixed
            
        Returns:
            Tuple of (fixed_content, number_of_fixes)
        """
        if not self.is_enabled():
            return content, 0
            
        # Use AST parser to extract headers
        parser = MarkdownASTParser()
        cache = get_ast_cache()
        tokens = cache.get_or_parse(file_path, content, parser)
        headers = parser.extract_headers(tokens)
        
        # Create validator instance to access TYPED_HEADERS dictionary
        validator = HeaderEmojiRulesValidator(self.repo_path, self.config)
        
        if not headers:
            return content, 0
        
        # Apply fixes to content
        lines = content.split('\n')
        fixes_count = 0
        
        for i, header in enumerate(headers):
            original_line = lines[header.line - 1]
            new_line = original_line
            fix_applied = False
            
            if header.level == 1:
                # Fix H1 to use :file_folder:
                if header.emoji != ':file_folder:':
                    if header.emoji:
                        # Replace existing emoji
                        new_line = re.sub(r':([\w_]+):', ':file_folder:', original_line, count=1)
                    else:
                        # Add emoji
                        new_line = re.sub(r'^(#)\s+(.+)$', r'\1 :file_folder: \2', original_line)
                    fix_applied = True
                    
            elif header.level == 2:
                # Fix typed H2 headers
                content_lower = header.raw_text.lower().strip() if header.raw_text else ''
                
                if content_lower in validator.TYPED_HEADERS:
                    expected_emoji, is_variable = validator.TYPED_HEADERS[content_lower]
                    if header.emoji != expected_emoji:
                        if header.emoji:
                            # Replace existing emoji
                            new_line = re.sub(r':([\w_]+):', expected_emoji, original_line, count=1)
                        else:
                            # Add emoji
                            new_line = re.sub(r'^(##)\s+(.+)$', rf'\1 {expected_emoji} \2', original_line)
                        fix_applied = True
                else:
                    # Non-typed H2 without emoji - cannot auto-fix without knowing intended emoji
                    # This should remain as a validation error for manual correction
                    pass                        
            elif header.level >= 3:
                # Fix H3+ - first check if it's typed, then check inheritance
                content_lower = header.raw_text.lower().strip() if header.raw_text else ''
                
                if content_lower in validator.TYPED_HEADERS:
                    # H3+ typed header must use specific emoji
                    expected_emoji, is_variable = validator.TYPED_HEADERS[content_lower]
                    if header.emoji != expected_emoji:
                        if header.emoji:
                            # Replace existing emoji
                            new_line = re.sub(r':([\w_]+):', expected_emoji, original_line, count=1)
                        else:
                            # Add emoji
                            level_markers = '#' * header.level
                            new_line = re.sub(rf'^({level_markers})\s+(.+)$', rf'\1 {expected_emoji} \2', original_line)
                        fix_applied = True
                else:
                    # H3+ non-typed header - can only inherit from typed parent H2
                    parent = self._find_parent_header(headers, i, 2)
                    if parent:
                        parent_content_lower = parent.raw_text.lower().strip() if parent.raw_text else ''
                        parent_is_typed = parent_content_lower in validator.TYPED_HEADERS
                        
                        if parent_is_typed and parent.emoji and header.emoji != parent.emoji:
                            # Parent is typed and has emoji - can inherit
                            if header.emoji:
                                # Replace existing emoji
                                new_line = re.sub(r':([\w_]+):', parent.emoji, original_line, count=1)
                            else:
                                # Add emoji
                                level_markers = '#' * header.level
                                new_line = re.sub(rf'^({level_markers})\s+(.+)$', rf'\1 {parent.emoji} \2', original_line)
                            fix_applied = True
                        elif parent_is_typed and not header.emoji:
                            # Parent is typed but doesn't have emoji yet - this should be fixed in parent first
                            # Will be handled by parent correction, then inheritance can work
                            pass
                        # If parent is not typed, this remains a validation error (cannot fix)            
            # Apply the fix if needed
            if fix_applied:
                lines[header.line - 1] = new_line
                fixes_count += 1
        
        return '\n'.join(lines), fixes_count
    
    def is_enabled(self) -> bool:
        """Check if header emoji rules fixing is enabled."""
        return True  # Always enabled for chimera-lab standards
