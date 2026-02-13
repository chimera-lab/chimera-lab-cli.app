"""Ordered list numbering rule - ensures sequential numbering.

Uses document-level dispatch for list group tracking.
"""

import re
from typing import List

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import ParsedDocument


class OrderedListRule(DocumentRule):
    """Ensures ordered lists use sequential numbering (1, 2, 3...).
    
    Document-level rule (needs list grouping context):
    - Renumbers lists to start at 1
    - Increments sequentially within each list group
    """
    
    ORDERED_LIST_PATTERN = r'^(\s*)(\d+)\.\s+(.*)$'
    
    @property
    def rule_id(self) -> str:
        return "ordered-list-numbering"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.INFO
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Find ordered lists with incorrect numbering.
        
        Args:
            doc: Pre-parsed document
            ctx: Document context
            
        Returns:
            List of numbering issues
        """
        if not self.is_enabled():
            return []
        
        issues = []
        lines = doc.content.split('\n')
        
        current_list_number = 0
        current_indent = None
        had_blank_line = False
        list_pattern = re.compile(self.ORDERED_LIST_PATTERN)
        
        for line_num, line in enumerate(lines, start=1):
            match = list_pattern.match(line)
            
            if match:
                indent = match.group(1)
                old_number = int(match.group(2))
                content_part = match.group(3)
                
                # Check if starting new list
                is_new_list = (
                    current_indent is None or 
                    indent != current_indent or 
                    had_blank_line
                )
                
                if is_new_list:
                    current_list_number = 1
                    current_indent = indent
                else:
                    current_list_number += 1
                
                # Check if fix needed
                if old_number != current_list_number:
                    issues.append(Issue(
                        rule_id=self.rule_id,
                        severity=self.severity,
                        line=line_num,
                        column=1,
                        message=f"List item has number {old_number}, expected {current_list_number}",
                        fix_available=True,
                        context={
                            'indent': indent,
                            'expected_number': current_list_number,
                            'content_part': content_part
                        }
                    ))
                
                had_blank_line = False
            elif line.strip() == '':
                pass  # Blank line
            else:
                # Non-list content
                if line.startswith('#'):
                    # Header ends list
                    current_indent = None
                    current_list_number = 0
                    had_blank_line = True
                elif current_indent is not None:
                    # Check if line is part of list (indented)
                    min_indent = len(current_indent) + 1
                    if not line.startswith(' ' * min_indent):
                        # Not indented = ends list
                        had_blank_line = True
                else:
                    had_blank_line = True
        
        return issues
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Fix list item numbering."""
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        # Extract context
        indent = issue.context['indent']
        expected_number = issue.context['expected_number']
        content_part = issue.context['content_part']
        
        # Build fixed line
        lines[line_idx] = f"{indent}{expected_number}. {content_part}"
        return '\n'.join(lines)
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled."""
        try:
            return (
                hasattr(self.config, 'validation_rules') and
                hasattr(self.config.validation_rules, 'ordered_lists') and
                self.config.validation_rules.ordered_lists.enabled
            )
        except AttributeError:
            return True  # Default to enabled
