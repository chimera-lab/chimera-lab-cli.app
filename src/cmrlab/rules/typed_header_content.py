"""Typed header content rule - validates H2 headers against typed registry.

Enforces that H2 headers match the typed headers registry. Supports both
fixed headers (exact match) and variable headers (pattern match like "Step: X").
"""

from typing import List, Optional

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.core.typed_headers import (
    TYPED_HEADERS,
    ContentType,
    get_typed_header,
    match_variable_header,
    strip_emoji,
)
from cmrlab.types.markdown import Header


class TypedHeaderContentRule(DocumentRule):
    """Validates H2 headers against the typed headers registry.
    
    Element-level rule:
    - test_header() called for each Header element
    - Only validates H2 headers (H1, H3+ are skipped)
    - Reports unknown headers when enforce_typed_headers=true
    
    Supports:
    - Fixed headers: Must match exactly (e.g., "Overview", "Requirements")
    - Variable headers: Must match pattern (e.g., "Step: Configure", "Chapter: Introduction")
    """
    
    @property
    def rule_id(self) -> str:
        return "typed-header-content"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.ERROR
    
    def test_header(self, header: Header, ctx: DocumentContext) -> Optional[Issue]:
        """Test if H2 header matches typed headers registry.
        
        Args:
            header: Header element from AST
            ctx: Document context
            
        Returns:
            Issue if header not in registry, None if valid
        """
        # Only validate H2 headers
        if header.level != 2:
            return None
        
        # Check if enforcement is enabled
        if not self._is_enforcement_enabled():
            return None
        
        # Strip emoji and get clean header text
        clean_text = strip_emoji(header.text).strip()
        
        # Skip Table of Contents (special case)
        if clean_text.lower() in ("table of contents", "toc"):
            return None
        
        # Check against typed headers
        typed_header = get_typed_header(clean_text)
        if typed_header:
            # Fixed header - exact match is valid
            return None
        
        # Check for variable headers (e.g., "Step: Configure")
        var_header = match_variable_header(clean_text)
        if var_header:
            # Variable header with valid prefix
            return None
        
        # Check if custom headers are allowed
        if self._allow_custom_headers():
            return None
        
        # Unknown header - generate helpful message
        suggestions = self._get_suggestions(clean_text)
        message = f"H2 header '{clean_text}' is not a recognized typed header"
        if suggestions:
            message += f". Did you mean: {', '.join(suggestions)}?"
        
        return Issue(
            rule_id=self.rule_id,
            severity=self.severity,
            line=header.line,
            column=1,
            message=message,
            fix_available=False,  # Can't auto-fix - need user decision
            context={
                'header_text': clean_text,
                'raw_text': header.raw_text or header.text,
                'suggestions': suggestions,
            }
        )
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Typed header issues cannot be auto-fixed (require manual decision)."""
        return content
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled via config."""
        return (
            hasattr(self.config, 'validation_rules') and
            hasattr(self.config.validation_rules, 'headers') and
            self.config.validation_rules.headers.enabled
        )
    
    def _is_enforcement_enabled(self) -> bool:
        """Check if typed header enforcement is enabled."""
        if not hasattr(self.config, 'validation_rules'):
            return True  # Default to enabled
        if not hasattr(self.config.validation_rules, 'headers'):
            return True
        return getattr(self.config.validation_rules.headers, 'enforce_typed_headers', True)
    
    def _allow_custom_headers(self) -> bool:
        """Check if custom headers are allowed."""
        if not hasattr(self.config, 'validation_rules'):
            return False
        if not hasattr(self.config.validation_rules, 'headers'):
            return False
        return getattr(self.config.validation_rules.headers, 'allow_custom_headers', False)
    
    def _get_suggestions(self, text: str, max_suggestions: int = 3) -> List[str]:
        """Get suggestions for similar typed headers.
        
        Uses simple prefix matching and Levenshtein-like scoring.
        
        Args:
            text: Header text to find suggestions for
            max_suggestions: Maximum number of suggestions
            
        Returns:
            List of similar header names
        """
        text_lower = text.lower()
        suggestions = []
        
        for name, header in TYPED_HEADERS.items():
            # Check prefix match
            if name.lower().startswith(text_lower[:3]) if len(text_lower) >= 3 else False:
                suggestions.append(name)
                continue
            
            # Check if text contains header name or vice versa
            if text_lower in name.lower() or name.lower() in text_lower:
                suggestions.append(name)
                continue
            
            # Check for variable headers - suggest pattern
            if header.content_type == ContentType.VARIABLE:
                if ':' in text:
                    prefix = text.split(':')[0].strip().lower()
                    if name.lower() == prefix:
                        suggestions.append(f"{name}: <description>")
        
        return suggestions[:max_suggestions]
