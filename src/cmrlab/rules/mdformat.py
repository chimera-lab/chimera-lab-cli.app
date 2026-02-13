"""Markdown formatting rule using mdformat.

Uses BatchDocumentRule for external tool integration.
"""

from typing import List

from cmrlab.core.document_rule import BatchDocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import ParsedDocument

try:
    import mdformat
    MDFORMAT_AVAILABLE = True
except ImportError:
    MDFORMAT_AVAILABLE = False


class MdformatRule(BatchDocumentRule):
    """Fixes markdown formatting issues using mdformat linter.
    
    BatchDocumentRule (external tool):
    - Standardizes list formatting
    - Fixes line breaks and spacing
    - Normalizes markdown syntax
    - Skips files with YAML frontmatter
    """
    
    @property
    def rule_id(self) -> str:
        return "mdformat"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.INFO
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Check if mdformat would modify the content.
        
        Args:
            doc: Parsed document (uses doc.content)
            ctx: Document context
        
        Returns:
            List with single issue if changes needed, empty list otherwise
        """
        if not self.is_enabled():
            return []
        
        if not MDFORMAT_AVAILABLE:
            return []
        
        content = doc.content
        
        # Skip files with YAML frontmatter
        if self._has_yaml_frontmatter(content):
            return []
        
        try:
            # Apply mdformat and check if content changes
            fixed_content = self._apply_mdformat(content)
            
            if fixed_content != content:
                # Count number of line differences
                original_lines = content.split('\n')
                fixed_lines = fixed_content.split('\n')
                diff_count = sum(1 for a, b in zip(original_lines, fixed_lines) if a != b)
                
                return [
                    Issue(
                        rule_id=self.rule_id,
                        severity=self.severity,
                        line=1,
                        column=1,
                        message=f"Markdown formatting issues detected ({diff_count} lines affected)",
                        fix_available=True,
                        context={'fixed_content': fixed_content},
                    )
                ]
        except Exception:
            # mdformat failed - return no issues
            return []
        
        return []
    
    def fix_all(self, content: str, issues: List[Issue], ctx: DocumentContext) -> str:
        """Apply mdformat to fix all formatting issues.
        
        Args:
            content: Current content (may have been modified by other rules)
            issues: List of issues (should have 1 item from test_document())
            ctx: Document context
        
        Returns:
            Fixed content from mdformat
        
        Note:
            Always applies mdformat to the current content rather than using
            cached content from test_document(), because other rules may have
            modified the content since testing (e.g., TOC updates, list fixes).
        """
        if not issues:
            return content
        
        # Always apply mdformat to current content (not cached)
        # Other rules may have modified content since test_document() ran
        return self._apply_mdformat(content)
    
    def _apply_mdformat(self, content: str) -> str:
        """Apply mdformat with conservative options.
        
        Args:
            content: Markdown content to format
        
        Returns:
            Formatted content
        """
        return mdformat.text(
            content,
            options={
                "wrap": "no",  # Don't wrap text
                "number": True,  # Renumber ordered lists sequentially (1, 2, 3...)
            },
            extensions=["gfm"],  # Enable GFM extension for tables, strikethrough, etc.
        )
    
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
    
    def is_enabled(self) -> bool:
        """Check if mdformat is enabled.
        
        Returns:
            True if markdown.enabled in config and mdformat is available
        """
        if not MDFORMAT_AVAILABLE:
            return False
        
        try:
            return self.config.validation_rules.markdown.enabled
        except AttributeError:
            return True  # Default to enabled
