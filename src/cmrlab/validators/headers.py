"""Header validation for markdown documentation.

Validates markdown headers for emoji prefix usage, hierarchy,
and template compliance.
"""

from pathlib import Path
from typing import List, Dict

from cmrlab.validators.base import BaseValidator, ValidationIssue
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.types.markdown import Header


class HeaderValidator(BaseValidator):
    """Validates markdown headers according to template rules."""
    
    def __init__(self, *args, **kwargs):
        """Initialize validator with AST parser and cache."""
        super().__init__(*args, **kwargs)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()

    def validate(self) -> List[ValidationIssue]:
        """
        Validate all markdown headers.

        Returns:
            List of validation issues found in headers
        """
        if not self.is_enabled():
            return []

        issues = []
        for md_file in self.get_markdown_files():
            issues.extend(self._validate_file_headers(md_file))

        return issues

    def _validate_file_headers(self, md_file: Path) -> List[ValidationIssue]:
        """
        Validate headers in a single markdown file.

        Args:
            md_file: Path to markdown file

        Returns:
            List of validation issues
        """
        issues = []

        # Early exit: skip if file is empty or minimal
        if self.is_empty_or_minimal(md_file):
            return issues
        
        # Early exit: skip files without headers
        if not self.has_headers(md_file):
            return issues

        try:
            content = self.read_file(md_file, raise_on_error=True)
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="header.read_error",
                    file_path=self._relpath(md_file),
                    line_number=0,
                    message=f"Failed to read file: {e}",
                    fixable=False,
                )
            )
            return issues

        # Use AST parser with caching for performance
        tokens = self._cache.get_or_parse(md_file, content, self._parser)
        headers = self._parser.extract_headers(tokens)

        # Validate hierarchy
        if self.config.validation_rules.headers.check_hierarchy:
            issues.extend(
                self._check_hierarchy(md_file, headers)
            )

        # Validate emoji prefixes
        if self.config.validation_rules.headers.require_emoji_prefix:
            issues.extend(
                self._check_emoji_prefixes(md_file, headers)
            )

        # Check for duplicate headers (semantic, ignoring emojis)
        # NOTE: Complementary to MarkdownLint MD024
        # - HeaderValidator: Compares headers ignoring emoji prefixes (semantic duplicates)
        # - MarkdownLint MD024: Compares exact text including emojis
        # Example: ":book: Overview" vs ":telescope: Overview" - CLI detects, MD024 doesn't
        if self.config.validation_rules.headers.check_duplicates:
            issues.extend(
                self._check_duplicates(md_file, headers)
            )

        # Check for missing H1
        if self.config.validation_rules.headers.require_h1:
            issues.extend(
                self._check_missing_h1(md_file, headers)
            )

        return issues

    def _check_hierarchy(
        self,
        md_file: Path,
        headers: List[Header],
    ) -> List[ValidationIssue]:
        """
        Check header hierarchy (no level skipping).

        Args:
            md_file: Path to markdown file
            headers: List of Header objects

        Returns:
            List of validation issues
        """
        issues = []
        prev_level = 0

        for header in headers:
            if header.level > prev_level + 1:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="header.hierarchy",
                    file_path=self._relpath(md_file),
                    line_number=header.line,
                    message=(
                            f"Header level {header.level} skips hierarchy "
                            f"(previous was {prev_level}): {header.text}"
                        ),
                    fixable=False,
                )
                )
            prev_level = header.level

        return issues

    def _check_emoji_prefixes(
        self,
        md_file: Path,
        headers: List[Header],
    ) -> List[ValidationIssue]:
        """
        Check if headers start with emoji when required.

        Args:
            md_file: Path to markdown file
            headers: List of Header objects

        Returns:
            List of validation issues
        """
        issues = []

        for header in headers:
            # Skip level 1 headers (file title)
            if header.level == 1:
                continue

            # Check for emoji prefix (already extracted by parser)
            if not header.emoji:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="header.emoji_prefix",
                    file_path=self._relpath(md_file),
                    line_number=header.line,
                    message=(
                            f"Header missing emoji prefix: {header.text}"
                        ),
                    fixable=False,
                )
                )

        return issues

    def _check_duplicates(
        self,
        md_file: Path,
        headers: List[Header],
    ) -> List[ValidationIssue]:
        """
        Check for duplicate header text.

        Args:
            md_file: Path to markdown file
            headers: List of Header objects

        Returns:
            List of validation issues
        """
        issues = []
        seen: Dict[str, List[int]] = {}

        for header in headers:
            # Use raw_text (without emoji) for comparison, or slug
            normalized = (header.raw_text or header.text).lower()

            if normalized in seen:
                seen[normalized].append(header.line)
            else:
                seen[normalized] = [header.line]

        # Report duplicates
        for text, lines in seen.items():
            if len(lines) > 1:
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="header.duplicate",
                        file_path=self._relpath(md_file),
                        line_number=lines[0],
                        message=(
                            f"Duplicate header text '{text}' "
                            f"found at lines: {', '.join(map(str, lines))}"
                        ),
                        fixable=False,
                    )
                )

        return issues

    def _check_missing_h1(
        self,
        md_file: Path,
        headers: List[Header],
    ) -> List[ValidationIssue]:
        """
        Check if document has at least one H1 header.

        Args:
            md_file: Path to markdown file
            headers: List of Header objects

        Returns:
            List of validation issues
        """
        issues = []
        
        # Check if there's at least one H1 header
        has_h1 = any(header.level == 1 for header in headers)
        
        if not has_h1:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="header.missing_h1",
                    file_path=self._relpath(md_file),
                    line_number=1,
                    message="Document is missing a level 1 header (H1)",
                    fixable=False,
                )
            )

        return issues

    def is_enabled(self) -> bool:
        """Check if header validation is enabled."""
        return self.config.validation_rules.headers.enabled
