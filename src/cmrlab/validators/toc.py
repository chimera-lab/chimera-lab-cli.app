"""Table of Contents validation for markdown documentation.

Validates TOC structure, completeness, and link accuracy.
"""

import re
from pathlib import Path
from typing import List, Set, Tuple

from cmrlab.validators.base import BaseValidator, ValidationIssue


class TOCValidator(BaseValidator):
    """Validates Table of Contents in markdown files."""

    def validate(self) -> List[ValidationIssue]:
        """
        Validate TOC in all markdown files.

        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []

        issues = []
        for md_file in self.get_markdown_files():
            issues.extend(self._validate_file_toc(md_file))

        return issues

    def _validate_file_toc(self, md_file: Path) -> List[ValidationIssue]:
        """
        Validate TOC in a single markdown file.

        Args:
            md_file: Path to markdown file

        Returns:
            List of validation issues
        """
        issues = []

        try:
            content = self.read_file(md_file, raise_on_error=True)
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="toc.read_error",
                    file_path=self._relpath(md_file),
                    line_number=0,
                    message=f"Failed to read file: {e}",
                    fixable=False,
                )
            )
            return issues

        lines = content.split("\n")

        # Find TOC section
        toc_start, toc_end = self._find_toc_section(lines)

        if toc_start == -1:
            # TOC not found
            if self.config.validation_rules.toc.require_toc:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="toc.missing",
                    file_path=self._relpath(md_file),
                    line_number=0,
                    message="Table of Contents not found",
                    fixable=False,
                )
                )
            return issues

        # Extract headers
        headers = self._extract_headers(lines)

        # Extract TOC entries
        toc_entries = self._extract_toc_entries(
            lines[toc_start:toc_end]
        )

        # Validate TOC completeness
        if self.config.validation_rules.toc.check_completeness:
            issues.extend(
                self._check_completeness(
                    md_file, headers, toc_entries, toc_start
                )
            )

        # Validate TOC links
        if self.config.validation_rules.toc.check_links:
            issues.extend(
                self._check_toc_links(
                    md_file, toc_entries, headers, toc_start
                )
            )

        return issues

    def _find_toc_section(
        self, lines: List[str]
    ) -> Tuple[int, int]:
        """
        Find the TOC section in markdown.

        Args:
            lines: Markdown file lines

        Returns:
            (start_line, end_line) tuple, (-1, -1) if not found
        """
        toc_patterns = [
            r"^##\s+:book:\s+Table\s+of\s+Content",
            r"^##\s+Table\s+of\s+Content",
            r"^##\s+:book:\s+Índice",
            r"^##\s+Índice",
        ]

        start = -1
        for i, line in enumerate(lines):
            for pattern in toc_patterns:
                if re.match(pattern, line.strip(), re.IGNORECASE):
                    start = i
                    break
            if start != -1:
                break

        if start == -1:
            return (-1, -1)

        # Find end of TOC (next header or end of file)
        end = len(lines)
        for i in range(start + 1, len(lines)):
            if lines[i].strip().startswith("#"):
                end = i
                break

        return (start, end)

    def _find_code_block_ranges(self, lines: List[str]) -> List[Tuple[int, int]]:
        """Find code block ranges (between ``` or ~~~ delimiters).
        
        Args:
            lines: Markdown file lines
            
        Returns:
            List of (start_line, end_line) tuples for code blocks (1-indexed)
        """
        code_ranges = []
        in_code = False
        code_start = -1
        
        for line_num, line in enumerate(lines, start=1):
            stripped = line.strip()
            # Check for code block delimiter (``` or ~~~)
            if stripped.startswith("```") or stripped.startswith("~~~"):
                if not in_code:
                    # Start of code block
                    in_code = True
                    code_start = line_num
                else:
                    # End of code block
                    code_ranges.append((code_start, line_num))
                    in_code = False
                    code_start = -1
        
        return code_ranges
    
    def _is_in_code_block(self, line_num: int, code_ranges: List[Tuple[int, int]]) -> bool:
        """Check if line number is within any code block range.
        
        Args:
            line_num: Line number to check (1-indexed)
            code_ranges: List of (start, end) tuples for code blocks
            
        Returns:
            True if line is within a code block
        """
        for start, end in code_ranges:
            if start < line_num < end:  # Exclude delimiter lines
                return True
        return False

    def _extract_headers(
        self, lines: List[str]
    ) -> List[Tuple[int, int, str, str]]:
        """
        Extract headers from markdown, excluding those in code blocks.

        Args:
            lines: Markdown file lines

        Returns:
            List of (line, level, text, anchor) tuples
        """
        headers = []
        header_pattern = re.compile(r"^(#{1,6})\s+(.+)$")
        code_ranges = self._find_code_block_ranges(lines)

        for line_num, line in enumerate(lines, start=1):
            # Skip headers inside code blocks
            if self._is_in_code_block(line_num, code_ranges):
                continue
                
            match = header_pattern.match(line.strip())
            if match:
                level = len(match.group(1))
                text = match.group(2).strip()

                # Generate anchor (GitHub style)
                anchor = self._generate_anchor(text)

                headers.append((line_num, level, text, anchor))

        return headers

    def _generate_anchor(self, text: str) -> str:
        """
        Generate GitHub-style anchor from header text.

        Args:
            text: Header text

        Returns:
            Anchor string (lowercase, hyphenated)
        """
        # Convert emoji shortcodes to text tokens (e.g., :book: -> book)
        anchor = re.sub(r":([a-z0-9_+-]+):", r"\1", text)
        anchor = re.sub(r"[^\w\s-]", "", anchor)
        anchor = anchor.lower().strip()
        anchor = re.sub(r"[\s]+", "-", anchor)
        return anchor

    def _extract_toc_entries(
        self, toc_lines: List[str]
    ) -> List[Tuple[int, str, str]]:
        """
        Extract TOC entries from TOC section.

        Args:
            toc_lines: Lines from TOC section

        Returns:
            List of (indent_level, text, link) tuples
        """
        entries = []
        toc_pattern = re.compile(
            r"^(\s*)-\s+\[(.+?)\]\((.+?)\)"
        )

        for line in toc_lines:
            match = toc_pattern.match(line)
            if match:
                indent = len(match.group(1))
                text = match.group(2).strip()
                link = match.group(3).strip()
                entries.append((indent, text, link))

        return entries

    def _check_completeness(
        self,
        md_file: Path,
        headers: List[Tuple[int, int, str, str]],
        toc_entries: List[Tuple[int, str, str]],
        toc_start: int,
    ) -> List[ValidationIssue]:
        """
        Check if TOC includes all headers.

        Args:
            md_file: Path to markdown file
            headers: List of header tuples
            toc_entries: List of TOC entry tuples
            toc_start: Line number where TOC starts

        Returns:
            List of validation issues
        """
        issues = []

        # Get TOC anchors
        toc_anchors = {
            link.lstrip("#") for _, _, link in toc_entries
        }

        # Check each header (skip h1 and TOC itself)
        for line_num, level, text, anchor in headers:
            if level == 1:
                continue
            if line_num <= toc_start:
                continue

            if anchor not in toc_anchors:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="toc.incomplete",
                    file_path=self._relpath(md_file),
                    line_number=line_num,
                    message=(
                            f"Header not in TOC: {text} "
                            f"(expected anchor: #{anchor})"
                        ),
                    fixable=False,
                )
                )

        return issues

    def _check_toc_links(
        self,
        md_file: Path,
        toc_entries: List[Tuple[int, str, str]],
        headers: List[Tuple[int, int, str, str]],
        toc_start: int,
    ) -> List[ValidationIssue]:
        """
        Check if TOC links point to valid headers.

        Args:
            md_file: Path to markdown file
            toc_entries: List of TOC entry tuples
            headers: List of header tuples
            toc_start: Line number where TOC starts

        Returns:
            List of validation issues
        """
        issues = []

        # Build anchor map
        header_anchors: Set[str] = {
            anchor for _, _, _, anchor in headers
        }

        # Check each TOC entry
        for i, (_, text, link) in enumerate(toc_entries):
            # Skip external links
            if link.startswith("http"):
                continue

            # Extract anchor
            if "#" not in link:
                continue

            anchor = link.split("#")[-1]

            if anchor not in header_anchors:
                issues.append(
                    ValidationIssue(
                    severity="ERROR",
                    check_type="toc.broken_link",
                    file_path=str(md_file.relative_to(self.repo_path)),
                    line_number=toc_start + i + 1,
                    message=(
                            f"TOC link broken: [{text}](#{anchor}) "
                            f"points to non-existent header"
                        ),
                    fixable=False,
                )
                )

        return issues

    def is_enabled(self) -> bool:
        """Check if TOC validation is enabled."""
        return self.config.validation_rules.toc.enabled
