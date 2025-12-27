"""Markdown formatting validation.

Validates markdown formatting rules like MD032 (blank lines
around lists) and other spacing/style conventions.
"""

import re
from pathlib import Path
from typing import List

from cmrlab.validators.base import BaseValidator, ValidationIssue


class MarkdownValidator(BaseValidator):
    """Validates markdown formatting and style rules."""

    def validate(self) -> List[ValidationIssue]:
        """
        Validate markdown formatting in all files.

        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []

        issues = []
        for md_file in self.get_markdown_files():
            issues.extend(self._validate_file_formatting(md_file))

        return issues

    def _validate_file_formatting(
        self, md_file: Path
    ) -> List[ValidationIssue]:
        """
        Validate formatting in a single markdown file.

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
                    check_type="markdown.read_error",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=0,
                    message=f"Failed to read file: {e}",
                    fixable=False,
                )
            )
            return issues

        lines = content.split("\n")

        # Check MD032: Blank lines around lists
        if self.config.validation_rules.markdown.check_list_spacing:
            issues.extend(
                self._check_md032_list_spacing(md_file, lines)
            )

        # Check trailing whitespace
        if self.config.validation_rules.markdown.check_trailing_whitespace:
            issues.extend(
                self._check_trailing_whitespace(md_file, lines)
            )

        # Check consistent list markers
        if self.config.validation_rules.markdown.check_list_markers:
            issues.extend(
                self._check_list_markers(md_file, lines)
            )

        return issues

    def _check_md032_list_spacing(
        self, md_file: Path, lines: List[str]
    ) -> List[ValidationIssue]:
        """
        Check MD032: Lists should be surrounded by blank lines.

        Args:
            md_file: Path to markdown file
            lines: File lines

        Returns:
            List of validation issues
        """
        issues = []

        list_pattern = re.compile(r"^\s*[-*+]\s+.+$")
        ordered_list_pattern = re.compile(r"^\s*\d+\.\s+.+$")

        in_list = False
        list_start = 0

        for i, line in enumerate(lines, start=1):
            is_list_item = (
                list_pattern.match(line)
                or ordered_list_pattern.match(line)
            )

            if is_list_item and not in_list:
                # List starting
                in_list = True
                list_start = i

                # Check blank line before (skip if first line)
                if i > 1 and lines[i - 2].strip() != "":
                    issues.append(
                        ValidationIssue(
                    severity="WARNING",
                    check_type="markdown.md032",
                    file_path=str(
                                md_file.relative_to(self.repo_path)
                            ),
                    line_number=i,
                    message=(
                                "MD032: List should be preceded by "
                                "blank line"
                            ),
                    fixable=False,
                )
                    )

            elif not is_list_item and in_list:
                # List ending
                in_list = False

                # Check blank line after (skip if last line)
                if i <= len(lines) and line.strip() != "":
                    issues.append(
                        ValidationIssue(
                    severity="WARNING",
                    check_type="markdown.md032",
                    file_path=str(
                                md_file.relative_to(self.repo_path)
                            ),
                    line_number=i - 1,
                    message=(
                                "MD032: List should be followed by "
                                "blank line"
                            ),
                    fixable=False,
                )
                    )

        return issues

    def _check_trailing_whitespace(
        self, md_file: Path, lines: List[str]
    ) -> List[ValidationIssue]:
        """
        Check for trailing whitespace at end of lines.

        Args:
            md_file: Path to markdown file
            lines: File lines

        Returns:
            List of validation issues
        """
        issues = []

        for i, line in enumerate(lines, start=1):
            if line.endswith(" ") or line.endswith("\t"):
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="markdown.trailing_whitespace",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=i,
                    message="Trailing whitespace at end of line",
                    fixable=False,
                )
                )

        return issues

    def _check_list_markers(
        self, md_file: Path, lines: List[str]
    ) -> List[ValidationIssue]:
        """
        Check for consistent list markers (all -, *, or +).

        Args:
            md_file: Path to markdown file
            lines: File lines

        Returns:
            List of validation issues
        """
        issues = []

        list_pattern = re.compile(r"^\s*([-*+])\s+.+$")

        markers_used = set()
        marker_lines = {}

        for i, line in enumerate(lines, start=1):
            match = list_pattern.match(line)
            if match:
                marker = match.group(1)
                markers_used.add(marker)
                if marker not in marker_lines:
                    marker_lines[marker] = []
                marker_lines[marker].append(i)

        # Report inconsistency
        if len(markers_used) > 1:
            marker_summary = ", ".join(
                f"'{m}' ({len(marker_lines[m])} times)"
                for m in sorted(markers_used)
            )
            issues.append(
                ValidationIssue(
                    severity="INFO",
                    check_type="markdown.list_marker_consistency",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=0,
                    message=(
                        f"Inconsistent list markers used: "
                        f"{marker_summary}"
                    ),
                    fixable=False,
                )
            )

        return issues

    def is_enabled(self) -> bool:
        """Check if markdown validation is enabled."""
        return self.config.validation_rules.markdown.enabled
