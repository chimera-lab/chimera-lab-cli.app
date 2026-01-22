"""Validator for ordered list numbering in markdown files.

This validator ensures that ordered lists follow proper sequential numbering:
- Lists should start at 1
- Numbers should be sequential (1, 2, 3...) or all 1s (1, 1, 1...)
- New lists after paragraphs should restart at 1
- Nested lists follow the same rules
"""

from pathlib import Path
from typing import List, Tuple
import re

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue, ValidationSeverity


class OrderedListValidator(BaseValidator):
    """Validates ordered list numbering follows sequential patterns.
    
    Checks for:
    - Lists starting with number other than 1
    - Non-sequential numbering (e.g., 1, 3, 2)
    - Lists that should restart but don't (after blank line/paragraph)
    
    Supports both strict sequential (1, 2, 3...) and lazy numbering (1, 1, 1...).
    """
    
    # Regex to match ordered list items: "  1. " or "1. "
    ORDERED_LIST_PATTERN = r'^(\s*)(\d+)\.\s+(.*)$'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._compiled_pattern = None
    
    @property
    def list_pattern(self) -> re.Pattern:
        """Get compiled pattern for ordered lists."""
        if self._compiled_pattern is None:
            self._compiled_pattern = self.compile_pattern(
                self.ORDERED_LIST_PATTERN,
                re.MULTILINE
            )
        return self._compiled_pattern
    
    def validate(self) -> List[ValidationIssue]:
        """Validate ordered list numbering across all markdown files.
        
        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []
        
        issues = []
        md_files = self.get_markdown_files()
        
        for md_file in md_files:
            content = self.read_file(md_file)
            if not content or self.is_empty_or_minimal(md_file):
                continue
            
            file_issues = self._validate_file_lists(md_file, content)
            issues.extend(file_issues)
        
        return issues
    
    def _validate_file_lists(
        self,
        file_path: Path,
        content: str
    ) -> List[ValidationIssue]:
        """Validate all ordered lists in a file.
        
        Args:
            file_path: Path to markdown file
            content: File content
            
        Returns:
            List of validation issues
        """
        issues = []
        lines = content.split('\n')
        
        current_list: List[Tuple[int, int, str]] = []  # (line_num, number, indent)
        list_indent = None
        had_blank_line = False
        
        for i, line in enumerate(lines, 1):
            match = self.list_pattern.match(line)
            
            if match:
                indent = match.group(1)
                number = int(match.group(2))
                
                # Check if this is a new list or continuation
                # New list if: different indentation level or was separated by blank+header/content
                is_new_list = (
                    list_indent is None or 
                    indent != list_indent or 
                    had_blank_line
                )
                
                if is_new_list:
                    # Validate previous list if exists
                    if current_list:
                        issues.extend(
                            self._validate_list_sequence(
                                file_path,
                                current_list
                            )
                        )
                    
                    # Start new list
                    current_list = [(i, number, indent)]
                    list_indent = indent
                    
                    # Check if new list starts at 1
                    if number != 1:
                        issues.append(
                            ValidationIssue(
                                severity=ValidationSeverity.WARNING,
                                check_type="ordered_list_start",
                                file_path=self._relpath(file_path),
                                line_number=i,
                                message=f"Ordered list should start at 1, found {number}",
                                fixable=True,
                                validator=self.name
                            )
                        )
                else:
                    # Continue current list
                    current_list.append((i, number, indent))
                
                had_blank_line = False
            elif line.strip() == '':
                # Don't immediately end list on blank
                pass
            else:
                # Non-list, non-blank line
                # Check if this ends the current list
                if line.startswith('#'):
                    # Header always ends list
                    if current_list:
                        issues.extend(
                            self._validate_list_sequence(
                                file_path,
                                current_list
                            )
                        )
                        current_list = []
                        list_indent = None
                    had_blank_line = True
                elif current_list and list_indent is not None:
                    # Check if line is indented (part of list content)
                    min_indent = len(list_indent) + 1
                    if not line.startswith(' ' * min_indent):
                        # Not indented = ends the list
                        had_blank_line = True
                else:
                    had_blank_line = True
        
        # Validate final list if exists
        if current_list:
            issues.extend(
                self._validate_list_sequence(
                    file_path,
                    current_list
                )
            )
        
        return issues
        
        return issues
    
    def _validate_list_sequence(
        self,
        file_path: Path,
        list_items: List[Tuple[int, int, str]]
    ) -> List[ValidationIssue]:
        """Validate that a list follows sequential numbering.
        
        Accepts two patterns depending on configuration:
        - Sequential: 1, 2, 3, 4... (always valid)
        - Lazy: 1, 1, 1, 1... (valid only if enforce_sequential=False)
        
        Args:
            file_path: Path to file
            list_items: List of (line_num, number, indent) tuples
            
        Returns:
            List of validation issues
        """
        if len(list_items) <= 1:
            return []
        
        issues = []
        
        # Check if enforce_sequential is enabled
        enforce_sequential = False
        try:
            enforce_sequential = self.config.validation_rules.ordered_lists.enforce_sequential
        except AttributeError:
            pass
        
        # Check if it's lazy numbering (all 1s)
        is_lazy = all(num == 1 for _, num, _ in list_items)
        
        # If enforce_sequential is True, reject lazy numbering
        if enforce_sequential and is_lazy:
            for line_num, number, _ in list_items[1:]:  # Skip first item
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        check_type="ordered_list_sequence",
                        file_path=self._relpath(file_path),
                        line_number=line_num,
                        message=(
                            f"Lazy numbering not allowed with enforce_sequential. "
                            f"Use sequential numbering (1,2,3...)."
                        ),
                        fixable=True,
                        validator=self.name
                    )
                )
        elif not is_lazy:
            # Check for sequential numbering (not lazy, so must be sequential)
            for idx, (line_num, number, _) in enumerate(list_items, 1):
                expected = idx
                if number != expected:
                    issues.append(
                        ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            check_type="ordered_list_sequence",
                            file_path=self._relpath(file_path),
                            line_number=line_num,
                            message=(
                                f"Ordered list number should be {expected}, found {number}. "
                                f"Use sequential (1,2,3...) or lazy (1,1,1...) numbering."
                            ),
                            fixable=True,
                            validator=self.name
                        )
                    )
        
        return issues
    
    def is_enabled(self) -> bool:
        """Check if ordered list validation is enabled.
        
        Returns:
            True if enabled in template configuration
        """
        try:
            return self.config.validation_rules.ordered_lists.enabled
        except AttributeError:
            # Default to enabled if not configured
            return True
