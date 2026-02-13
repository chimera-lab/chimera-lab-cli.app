"""Link format rule - ensures links have emoji prefixes.

Uses document-level dispatch for section context tracking.
"""

import re
from typing import List, Optional

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import ParsedDocument, Link


class LinkFormatRule(DocumentRule):
    """Ensures markdown links have proper emoji prefixes.
    
    Document-level rule (needs section context):
    - File links get :page_facing_up: prefix
    - URL links get :link: prefix
    - Links in list items must have emoji
    """
    
    @property
    def rule_id(self) -> str:
        return "link-format"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.WARNING
    
    def test_link(self, link: Link, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single link for missing emoji prefix.
        
        Args:
            link: Link element from AST
            ctx: Document context
            
        Returns:
            Issue if emoji missing, None otherwise
        """
        # Skip if already has emoji prefix
        if link.text.startswith(':'):
            return None
        
        # Determine link type and required emoji
        required_emoji = ':link:' if link.is_external else ':page_facing_up:'
        link_type = 'URL' if link.is_external else 'file'
        
        return Issue(
            rule_id=self.rule_id,
            severity=self.severity,
            line=link.line,
            column=1,
            message=f"{link_type.capitalize()} link missing emoji prefix (expected {required_emoji})",
            fix_available=True,
            context={
                'link_text': link.text,
                'link_url': link.href,
                'is_external': link.is_external,
                'required_emoji': required_emoji
            }
        )
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Add emoji prefix to link."""
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        # Extract context
        ictx = issue.context
        link_text = ictx['link_text']
        link_url = ictx['link_url']
        required_emoji = ictx['required_emoji']
        
        # Build new link text with emoji
        new_text = f"{required_emoji} {link_text}"
        
        # Replace in line - find the link and update its text
        old_line = lines[line_idx]
        # Match the exact link pattern
        old_link = f"[{link_text}]({link_url})"
        new_link = f"[{new_text}]({link_url})"
        
        if old_link in old_line:
            lines[line_idx] = old_line.replace(old_link, new_link, 1)
        
        return '\n'.join(lines)
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled."""
        try:
            return (
                hasattr(self.config, 'validation_rules') and
                hasattr(self.config.validation_rules, 'links') and
                self.config.validation_rules.links.enabled and
                self.config.validation_rules.links.require_emoji_prefix
            )
        except AttributeError:
            return True
