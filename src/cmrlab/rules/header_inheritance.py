"""Header inheritance rule - validates H3+ headers inherit parent emoji.

Enforces that non-typed H3+ headers use their parent H2's emoji, and that
certain typed headers (like Step) can only exist under specific parent sections.
"""

from typing import Dict, List, Optional, Set

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.core.typed_headers import (
    TYPED_HEADERS,
    ContentType,
    get_typed_header,
    match_variable_header,
    strip_emoji,
)
from cmrlab.types.markdown import Header, ParsedDocument


# Typed headers that require specific parent sections
# Maps child header name -> set of allowed parent header names
PARENT_REQUIREMENTS: Dict[str, Set[str]] = {
    "Step": {"Guides"},  # Step can only exist under Guides
}


class HeaderInheritanceRule(DocumentRule):
    """Validates H3+ header emoji inheritance and typed header placement.
    
    Document-level rule (needs parent context):
    - Non-typed H3+ headers must use parent H2's emoji
    - Typed headers like "Step" can only exist under specific parents
    
    Valid structure:
        ## :world_map: Guides
        ### :world_map: How to Set Up    <- matches parent (non-typed)
        ### :compass: Step: First Step   <- typed Step under Guides (valid)
    
    Invalid:
        ## :book: Overview
        ### :compass: Step: Something    <- Step not under Guides (invalid)
        ### :telescope: Random           <- telescope != book (invalid)
    """
    
    @property
    def rule_id(self) -> str:
        return "header-inheritance"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.ERROR
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Check header inheritance and typed header placement.
        
        Args:
            doc: Pre-parsed document with all headers
            ctx: Document context
        
        Returns:
            List of issues found
        """
        if not self.is_enabled():
            return []
        
        if not doc.headers:
            return []
        
        issues: List[Issue] = []
        
        # Track current parent headers at each level
        # parent_at_level[2] = the current H2 header, etc.
        parent_at_level: Dict[int, Header] = {}
        
        for header in doc.headers:
            # Update parent tracking
            parent_at_level[header.level] = header
            # Clear any deeper levels when we see a new header
            for level in list(parent_at_level.keys()):
                if level > header.level:
                    del parent_at_level[level]
            
            # Skip H1 and H2 (they set context, don't inherit)
            if header.level <= 2:
                continue
            
            # Get parent H2 (the section this header belongs to)
            parent_h2 = parent_at_level.get(2)
            if not parent_h2:
                # No parent H2 - hierarchy issue (handled by hierarchy rule)
                continue
            
            # Check if this is a typed header
            clean_text = strip_emoji(header.text).strip()
            typed_header = get_typed_header(clean_text)
            var_header = match_variable_header(clean_text)
            
            if typed_header or var_header:
                # It's a typed header - check placement requirements
                header_name = typed_header.name if typed_header else var_header.name
                issue = self._check_typed_placement(header, header_name, parent_h2)
                if issue:
                    issues.append(issue)
            else:
                # Not a typed header - must inherit parent emoji
                issue = self._check_emoji_inheritance(header, parent_h2)
                if issue:
                    issues.append(issue)
        
        return issues
    
    def _check_typed_placement(
        self, header: Header, header_name: str, parent_h2: Header
    ) -> Optional[Issue]:
        """Check if typed header is under a valid parent section.
        
        Args:
            header: The child header to check
            header_name: Name of the typed header (e.g., "Step")
            parent_h2: The parent H2 header
            
        Returns:
            Issue if placement is invalid, None otherwise
        """
        if header_name not in PARENT_REQUIREMENTS:
            # No placement requirements for this typed header
            return None
        
        allowed_parents = PARENT_REQUIREMENTS[header_name]
        parent_text = strip_emoji(parent_h2.text).strip()
        
        # Check if parent matches any allowed parent
        parent_typed = get_typed_header(parent_text)
        parent_name = parent_typed.name if parent_typed else parent_text
        
        if parent_name not in allowed_parents:
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=header.line,
                column=1,
                message=(
                    f"'{header_name}' header can only exist under "
                    f"{', '.join(sorted(allowed_parents))} section, "
                    f"but found under '{parent_name}'"
                ),
                fix_available=False,
                context={
                    'header_name': header_name,
                    'parent_name': parent_name,
                    'allowed_parents': list(allowed_parents),
                }
            )
        
        return None
    
    def _check_emoji_inheritance(
        self, header: Header, parent_h2: Header
    ) -> Optional[Issue]:
        """Check if non-typed header inherits parent emoji.
        
        Args:
            header: The child header to check
            parent_h2: The parent H2 header
            
        Returns:
            Issue if emoji doesn't match parent, None otherwise
        """
        # Get parent emoji
        parent_emoji = parent_h2.emoji
        if not parent_emoji:
            # Parent has no emoji - can't enforce inheritance
            return None
        
        # Get child emoji
        child_emoji = header.emoji
        if not child_emoji:
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=header.line,
                column=1,
                message=(
                    f"H{header.level} header missing emoji prefix "
                    f"(should inherit '{parent_emoji}' from parent)"
                ),
                fix_available=True,
                context={
                    'expected_emoji': parent_emoji,
                    'header_text': header.text,
                    'header_level': header.level,
                }
            )
        
        # Compare emojis (normalize comparison)
        if child_emoji != parent_emoji:
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=header.line,
                column=1,
                message=(
                    f"H{header.level} header emoji '{child_emoji}' doesn't match "
                    f"parent H2 emoji '{parent_emoji}'"
                ),
                fix_available=True,
                context={
                    'expected_emoji': parent_emoji,
                    'actual_emoji': child_emoji,
                    'header_text': header.text,
                    'header_level': header.level,
                }
            )
        
        return None
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Fix emoji inheritance by replacing with parent emoji.
        
        Args:
            content: Current content
            issue: Issue to fix
            ctx: Document context
            
        Returns:
            Modified content with correct emoji
        """
        if 'expected_emoji' not in issue.context:
            return content
        
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        old_line = lines[line_idx]
        level = issue.context.get('header_level', 3)
        expected_emoji = issue.context['expected_emoji']
        
        # Build the correct header
        hashes = '#' * level
        
        if 'actual_emoji' in issue.context:
            # Replace wrong emoji with correct one
            # Pattern: ### :wrong: text -> ### :correct: text
            import re
            # Match emoji shortcode or unicode emoji after hashes
            pattern = rf'^({hashes}\s+)(:[a-z_]+:|[^\s#]+)(\s+.*)$'
            match = re.match(pattern, old_line)
            if match:
                lines[line_idx] = f"{match.group(1)}{expected_emoji}{match.group(3)}"
        else:
            # Add missing emoji
            import re
            lines[line_idx] = re.sub(
                rf'^{hashes}\s+',
                f'{hashes} {expected_emoji} ',
                old_line
            )
        
        return '\n'.join(lines)
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled via config."""
        return (
            hasattr(self.config, 'validation_rules') and
            hasattr(self.config.validation_rules, 'headers') and
            self.config.validation_rules.headers.enabled
        )
