"""Broken link rule - validates that file references exist.

Checks that local file links point to existing files.
"""

from pathlib import Path
from typing import List, Optional
from urllib.parse import unquote

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import Link


class BrokenLinkRule(DocumentRule):
    """Validates that local file links reference existing files.
    
    Element-level rule:
    - test_link() called for each Link element
    - Only checks local file links (not URLs)
    - Resolves relative paths from document location
    """
    
    @property
    def rule_id(self) -> str:
        return "broken-link"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.ERROR
    
    def test_link(self, link: Link, ctx: DocumentContext) -> Optional[Issue]:
        """Test if a local file link points to an existing file.
        
        Args:
            link: Link element from AST
            ctx: Document context
            
        Returns:
            Issue if file doesn't exist, None otherwise
        """
        # Skip external links (URLs)
        if link.is_external:
            return None
        
        # Skip anchor-only links
        href = link.href
        if href.startswith('#'):
            return None
        
        # Skip empty links
        if not href or href.strip() == '':
            return None
        
        # Handle anchor in link (file.md#section)
        if '#' in href:
            href = href.split('#')[0]
        
        # URL decode the path
        href = unquote(href)
        
        # Skip special URLs (mailto:, javascript:, etc.)
        if ':' in href and not href[0].isalpha():
            return None
        if any(href.startswith(scheme) for scheme in ['mailto:', 'tel:', 'javascript:', 'data:']):
            return None
        
        # Resolve the path relative to the document
        if ctx.file_path:
            doc_dir = ctx.file_path.parent
            target_path = (doc_dir / href).resolve()
        else:
            target_path = Path(href).resolve()
        
        # Check if file exists
        if not target_path.exists():
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=link.line,
                column=1,
                message=f"Broken link: '{href}' does not exist",
                fix_available=False,
                context={
                    'link_text': link.text,
                    'link_href': link.href,
                    'resolved_path': str(target_path),
                }
            )
        
        return None
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Broken links cannot be auto-fixed (require manual correction)."""
        return content
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled."""
        # Always enabled if links validation is enabled
        try:
            return (
                hasattr(self.config, 'validation_rules') and
                hasattr(self.config.validation_rules, 'links') and
                self.config.validation_rules.links.enabled
            )
        except AttributeError:
            return True
