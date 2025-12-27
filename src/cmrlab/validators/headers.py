"""Header validation for markdown documentation.

Validates markdown headers for emoji prefix usage, hierarchy,
and template compliance.
"""

import re
from pathlib import Path
from typing import List, Dict, Tuple

from cmrlab.validators.base import BaseValidator, ValidationIssue


class HeaderValidator(BaseValidator):
    """Validates markdown headers according to template rules."""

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

        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="header.read_error",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=0,
                    message=f"Failed to read file: {e}",
                    fixable=False,
                )
            )
            return issues

        lines = content.split("\n")

        # Extract headers
        headers = self._extract_headers(lines)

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

        # Check for duplicate headers
        if self.config.validation_rules.headers.check_duplicates:
            issues.extend(
                self._check_duplicates(md_file, headers)
            )

        return issues

    def _extract_headers(
        self, lines: List[str]
    ) -> List[Tuple[int, int, str]]:
        """
        Extract headers from markdown lines.

        Args:
            lines: Markdown file lines

        Returns:
            List of (line_number, level, text) tuples
        """
        headers = []
        header_pattern = re.compile(r"^(#{1,6})\s+(.+)$")

        for line_num, line in enumerate(lines, start=1):
            match = header_pattern.match(line.strip())
            if match:
                level = len(match.group(1))
                text = match.group(2).strip()
                headers.append((line_num, level, text))

        return headers

    def _check_hierarchy(
        self,
        md_file: Path,
        headers: List[Tuple[int, int, str]],
    ) -> List[ValidationIssue]:
        """
        Check header hierarchy (no level skipping).

        Args:
            md_file: Path to markdown file
            headers: List of (line, level, text) tuples

        Returns:
            List of validation issues
        """
        issues = []
        prev_level = 0

        for line_num, level, text in headers:
            if level > prev_level + 1:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="header.hierarchy",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=line_num,
                    message=(
                            f"Header level {level} skips hierarchy "
                            f"(previous was {prev_level}): {text}"
                        ),
                    fixable=False,
                )
                )
            prev_level = level

        return issues

    def _check_emoji_prefixes(
        self,
        md_file: Path,
        headers: List[Tuple[int, int, str]],
    ) -> List[ValidationIssue]:
        """
        Check if headers start with emoji when required.

        Args:
            md_file: Path to markdown file
            headers: List of (line, level, text) tuples

        Returns:
            List of validation issues
        """
        issues = []
        emoji_pattern = re.compile(r"^[:\w]+:")

        for line_num, level, text in headers:
            # Skip level 1 headers (file title)
            if level == 1:
                continue

            # Check for emoji prefix
            if not emoji_pattern.match(text):
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="header.emoji_prefix",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=line_num,
                    message=(
                            f"Header missing emoji prefix: {text}"
                        ),
                    fixable=False,
                )
                )

        return issues

    def _check_duplicates(
        self,
        md_file: Path,
        headers: List[Tuple[int, int, str]],
    ) -> List[ValidationIssue]:
        """
        Check for duplicate header text.

        Args:
            md_file: Path to markdown file
            headers: List of (line, level, text) tuples

        Returns:
            List of validation issues
        """
        issues = []
        seen: Dict[str, List[int]] = {}

        for line_num, _level, text in headers:
            # Normalize text for comparison (remove emoji)
            normalized = re.sub(r"^[:\w]+:\s*", "", text).lower()

            if normalized in seen:
                seen[normalized].append(line_num)
            else:
                seen[normalized] = [line_num]

        # Report duplicates
        for text, lines in seen.items():
            if len(lines) > 1:
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="header.duplicate",
                        file_path=str(md_file.relative_to(self.repo_path)),
                        line_number=lines[0],
                        message=(
                            f"Duplicate header text '{text}' "
                            f"found at lines: {', '.join(map(str, lines))}"
                        ),
                        fixable=False,
                    )
                )

        return issues

    def is_enabled(self) -> bool:
        """Check if header validation is enabled."""
        return self.config.validation_rules.headers.enabled
