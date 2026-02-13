"""Header hierarchy validation rule.

Uses document-level dispatch for whole-document validation.
"""

from typing import List

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import Header, ParsedDocument


class HeaderHierarchyRule(DocumentRule):
    """Validates header level progression and H1 presence.
    
    Document-level rule (needs all headers):
    - Headers don't skip levels (H1→H2→H3, not H1→H3)
    - Document has at least one H1 header (if required by config)
    """
    
    @property
    def rule_id(self) -> str:
        return "header-hierarchy"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.WARNING
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Check header hierarchy and H1 presence.
        
        Args:
            doc: Pre-parsed document with all headers
            ctx: Document context
        
        Returns:
            List of issues found (empty if valid)
        """
        if not self.is_enabled():
            return []
        
        if not doc.headers:
            return []
        
        issues = []
        
        # Check hierarchy
        if self.config.validation_rules.headers.check_hierarchy:
            issues.extend(self._check_hierarchy(doc.headers))
        
        # Check for missing H1
        if self.config.validation_rules.headers.require_h1:
            issues.extend(self._check_missing_h1(doc.headers))
        
        return issues
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Header hierarchy issues are not auto-fixable."""
        return content
    
    def _check_hierarchy(self, headers: List[Header]) -> List[Issue]:
        """Check that headers don't skip levels."""
        issues = []
        prev_level = 0
        
        for header in headers:
            if header.level > prev_level + 1:
                issues.append(
                    Issue(
                        rule_id=self.rule_id,
                        severity=self.severity,
                        line=header.line,
                        column=1,
                        message=(
                            f"Header level {header.level} skips hierarchy "
                            f"(previous was {prev_level}): {header.text}"
                        ),
                        fix_available=False,
                        context={'header_level': header.level, 'prev_level': prev_level},
                    )
                )
            prev_level = header.level
        
        return issues
    
    def _check_missing_h1(self, headers: List[Header]) -> List[Issue]:
        """Check if document has at least one H1 header."""
        has_h1 = any(header.level == 1 for header in headers)
        
        if not has_h1:
            return [
                Issue(
                    rule_id=self.rule_id,
                    severity=IssueSeverity.ERROR,
                    line=1,
                    column=1,
                    message="Document is missing a level 1 header (H1)",
                    fix_available=False,
                    context={},
                )
            ]
        
        return []
    
    def is_enabled(self) -> bool:
        """Check if header hierarchy validation is enabled."""
        try:
            return self.config.validation_rules.headers.enabled
        except AttributeError:
            return False
