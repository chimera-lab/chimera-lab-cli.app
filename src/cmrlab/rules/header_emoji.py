"""Header emoji prefix rule - AST-based element dispatch.

Uses AST Header elements for type-safe validation.
"""

import re
from pathlib import Path
from typing import Optional

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import Header


class HeaderEmojiRule(DocumentRule):
    """Ensures headers have emoji prefixes.
    
    AST-based element dispatch:
    - test_header() called for each Header element
    - fix() adds the emoji prefix
    - No manual parsing needed
    """
    
    DEFAULT_EMOJIS = {
        1: ':file_folder:',
        2: ':book:',
    }
    
    @property
    def rule_id(self) -> str:
        return "header-emoji-prefix"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.ERROR
    
    def test_header(self, header: Header, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single header for missing emoji prefix.
        
        Args:
            header: Header element from AST
            ctx: Document context
            
        Returns:
            Issue if emoji missing, None otherwise
        """
        # Only check H1 and H2
        if header.level > 2:
            return None
        
        # Check if emoji already present (AST parser extracts this)
        if header.emoji:
            return None
        
        return Issue(
            rule_id=self.rule_id,
            severity=self.severity,
            line=header.line,
            column=1,
            message=f"H{header.level} header missing emoji prefix",
            fix_available=True,
            context={
                'level': header.level,
                'header_text': header.text,
                'raw_text': header.raw_text or header.text
            }
        )
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Add emoji prefix to header.
        
        Args:
            content: Current content
            issue: Issue to fix
            ctx: Document context
            
        Returns:
            Modified content with emoji added
        """
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        level = issue.context.get('level', 2)
        emoji = self.DEFAULT_EMOJIS.get(level, ':book:')
        
        # Replace header
        old_line = lines[line_idx]
        hashes = '#' * level
        lines[line_idx] = re.sub(rf'^{hashes}\s+', f'{hashes} {emoji} ', old_line)
        
        return '\n'.join(lines)
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled via config."""
        return (
            hasattr(self.config, 'validation_rules') and
            hasattr(self.config.validation_rules, 'headers') and
            self.config.validation_rules.headers.enabled
        )
