"""Test section content validator for development.

This validator tests the SectionContentValidator base class by checking
if README.md has an Installation section with at least one code block.
"""

from pathlib import Path
from typing import List

from cmrlab.validators.section_content import SectionContentValidator
from cmrlab.types.validation import ValidationIssue


class TestSectionValidator(SectionContentValidator):
    """Test validator to verify section content validation works."""
    
    def validate(self) -> List[ValidationIssue]:
        """Validate README.md has Installation section with code block.
        
        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []
        
        issues = []
        
        # Check only README.md for testing
        readme = self.repo_path / "README.md"
        if not readme.exists():
            return issues
        
        try:
            content = self.read_file(readme, raise_on_error=True)
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="test_section.read_error",
                    file_path="README.md",
                    line_number=None,
                    message=f"Failed to read README.md: {e}",
                    fixable=False
                )
            )
            return issues
        
        lines = content.split('\n')
        
        # Find Installation section
        start, end = self._find_section_by_header(
            lines,
            "Installation",
            header_level=2,
            case_sensitive=False
        )
        
        if start == 0:
            # Installation section not found (not an error for all repos)
            return issues
        
        # Extract section content
        section_content = self._extract_section_content(
            lines,
            start,
            end,
            skip_header=True
        )
        
        # Check for code blocks
        code_blocks = self._find_code_blocks(section_content)
        
        if len(code_blocks) == 0:
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    check_type="test_section.missing_code_block",
                    file_path="README.md",
                    line_number=start,
                    message="Installation section should have at least one code block with installation commands",
                    fixable=False
                )
            )
        
        # Count paragraphs
        para_count = self._count_paragraphs(section_content)
        if para_count == 0:
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    check_type="test_section.empty_section",
                    file_path="README.md",
                    line_number=start,
                    message="Installation section appears to be empty",
                    fixable=False
                )
            )
        
        return issues
    
    def is_enabled(self) -> bool:
        """Always enabled for testing."""
        return True
