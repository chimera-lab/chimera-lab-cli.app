"""Table of Contents validation for markdown documentation.

Validates TOC structure, completeness, and link accuracy.
"""

import re
from pathlib import Path
from typing import List, Set, Tuple

from cmrlab.validators.base import BaseValidator, ValidationIssue
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.types.markdown import Header


class TOCValidator(BaseValidator):
    """Validates Table of Contents in markdown files."""
    
    def __init__(self, *args, **kwargs):
        """Initialize validator with AST parser and cache."""
        super().__init__(*args, **kwargs)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()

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

        # Extract headers using AST parser with caching
        tokens = self._cache.get_or_parse(md_file, content, self._parser)
        headers = self._parser.extract_headers(tokens)

        # Check if TOC is synchronized with actual headers
        # This is the primary check - TOC must match generated version exactly
        if self.config.validation_rules.toc.check_sync:
            sync_issue = self._check_toc_sync(
                md_file, lines, toc_start, toc_end, headers
            )
            if sync_issue:
                # TOC is out of sync - this is the main issue to report
                issues.append(sync_issue)
                return issues  # No need for other checks if TOC needs regeneration

        # Validate TOC format (only if sync check passed or is disabled)
        if self.config.validation_rules.toc.check_format:
            issues.extend(
                self._validate_toc_format(
                    md_file, lines, toc_start, toc_end
                )
            )

        # Extract TOC entries (only if sync check passed or is disabled)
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

    def _check_toc_sync(
        self,
        md_file: Path,
        lines: List[str],
        toc_start: int,
        toc_end: int,
        headers: List[Header]
    ) -> ValidationIssue:
        """Check if current TOC matches what would be generated.
        
        The TOC is auto-generated and should not be manually modified.
        If there's any difference between current and expected TOC,
        report that it needs regeneration.
        
        Args:
            md_file: Path to markdown file
            lines: All file lines
            toc_start: TOC start line
            toc_end: TOC end line
            headers: Extracted Header objects from AST
            
        Returns:
            ValidationIssue if TOC is out of sync, None otherwise
        """
        # Extract current TOC
        current_toc = lines[toc_start:toc_end]
        
        # Generate expected TOC
        expected_toc = self._generate_expected_toc(headers)
        
        # Compare
        if current_toc != expected_toc:
            # Use ERROR severity in strict mode, WARNING otherwise
            severity = "ERROR" if self.config.validation_rules.toc.strict_mode else "WARNING"
            return ValidationIssue(
                severity=severity,
                check_type="toc.out_of_sync",
                file_path=self._relpath(md_file),
                line_number=toc_start + 1,
                message=(
                    "Table of Contents is out of sync with document headers. "
                    "TOC must be auto-generated - run 'cmr docs fix' to regenerate."
                ),
                fixable=True,
            )
        
        return None
    
    def _validate_toc_format(
        self,
        md_file: Path,
        lines: List[str],
        toc_start: int,
        toc_end: int
    ) -> List[ValidationIssue]:
        """Validate TOC follows strict format rules.
        
        Checks:
        - Section header matches configured format
        - Blank line after header (if required)
        - Markdown list format with proper indentation
        - Link format: `- [Header Text](#anchor)`
        - No trailing whitespace
        
        Args:
            md_file: Path to markdown file
            lines: All file lines
            toc_start: TOC start line
            toc_end: TOC end line
            
        Returns:
            List of format validation issues
        """
        issues = []
        
        # Check header format
        header_line = lines[toc_start].strip()
        expected_header = self.config.validation_rules.toc.header_format
        
        if header_line != expected_header:
            severity = "ERROR" if self.config.validation_rules.toc.strict_mode else "WARNING"
            issues.append(ValidationIssue(
                severity=severity,
                check_type="toc.invalid_header",
                file_path=self._relpath(md_file),
                line_number=toc_start + 1,
                message=f"TOC header must be '{expected_header}', found '{header_line}'",
                fixable=True,
            ))
        
        # Check blank line after header (if required)
        if self.config.validation_rules.toc.require_blank_line_after_header:
            if toc_start + 1 < len(lines) and lines[toc_start + 1].strip() != "":
                severity = "ERROR" if self.config.validation_rules.toc.strict_mode else "WARNING"
                issues.append(ValidationIssue(
                    severity=severity,
                    check_type="toc.missing_blank_line",
                    file_path=self._relpath(md_file),
                    line_number=toc_start + 2,
                    message="TOC header must be followed by blank line",
                    fixable=True,
                ))
        
        # Validate link format in TOC entries
        for i in range(toc_start + 2, toc_end):
            line = lines[i]
            if not line.strip():
                continue
            
            # Check list marker and link format
            # Pattern: optional spaces + "- " + "[text](./#anchor)" or "[text](#anchor)"
            if not re.match(r'^(\s*)- \[.+\]\((\./)?#.+\)$', line):
                severity = "ERROR" if self.config.validation_rules.toc.strict_mode else "WARNING"
                issues.append(ValidationIssue(
                    severity=severity,
                    check_type="toc.invalid_link_format",
                    file_path=self._relpath(md_file),
                    line_number=i + 1,
                    message=f"Invalid TOC link format: {line.strip()}",
                    fixable=True,
                ))
        
        return issues
    
    def _generate_expected_toc(
        self, headers: List[Header]
    ) -> List[str]:
        """Generate expected TOC lines from headers.
        
        Uses same logic as MarkdownFixer to ensure consistency.
        
        Args:
            headers: List of Header objects from AST
            
        Returns:
            List of expected TOC lines
        """
        if not headers:
            return []
        
        # Start with TOC header section
        toc_lines = [
            "## :book: Table of Contents",
            "",
        ]
        
        # Generate TOC entries - include ALL header levels (H1-H6)
        for header in headers:
            # Create indented list item with link
            # H1 = no indent, H2 = 2 spaces, H3 = 4 spaces, etc.
            indent = "  " * (header.level - 1)
            
            # Format link text with escaped underscores (e.g., ":file_folder:" -> ":file\_folder:")
            link_text = header.text.replace("_", r"\_")
            
            # Build anchor with emoji prefix and ./ for MarkdownLint
            # e.g., ":book: Table of Contents" -> "./#book-table-of-contents"
            if header.emoji:
                emoji_slug = header.emoji.strip(':').replace('_', '_')  # Keep underscores
                anchor = f"./#{emoji_slug}-{header.slug}"
            else:
                anchor = f"./#{header.slug}"
            
            toc_lines.append(f"{indent}- [{link_text}]({anchor})")
        
        toc_lines.append("")
        return toc_lines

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
        headers: List[Header],
        toc_entries: List[Tuple[int, str, str]],
        toc_start: int,
    ) -> List[ValidationIssue]:
        """
        Check if TOC includes all headers.

        Args:
            md_file: Path to markdown file
            headers: List of Header objects from AST
            toc_entries: List of TOC entry tuples
            toc_start: Line number where TOC starts

        Returns:
            List of validation issues
        """
        issues = []

        # Get TOC anchors (strip ./ prefix and # from links)
        toc_anchors = set()
        for _, _, link in toc_entries:
            anchor = link.lstrip("./").lstrip("#")
            toc_anchors.add(anchor)

        # Check each header (skip h1 and TOC itself)
        for header in headers:
            if header.level == 1:
                continue
            if header.line <= toc_start:
                continue

            # Build expected anchor with emoji prefix (matching TOC format)
            if header.emoji:
                emoji_slug = header.emoji.strip(':').replace('_', '_')
                expected_anchor = f"{emoji_slug}-{header.slug}"
            else:
                expected_anchor = header.slug

            if expected_anchor not in toc_anchors:
                issues.append(
                    ValidationIssue(
                    severity="WARNING",
                    check_type="toc.incomplete",
                    file_path=self._relpath(md_file),
                    line_number=header.line,
                    message=(
                            f"Header not in TOC: {header.text} "
                            f"(expected anchor: #{expected_anchor})"
                        ),
                    fixable=False,
                )
                )

        return issues

    def _check_toc_links(
        self,
        md_file: Path,
        toc_entries: List[Tuple[int, str, str]],
        headers: List[Header],
        toc_start: int,
    ) -> List[ValidationIssue]:
        """
        Check if TOC links point to valid headers.

        Args:
            md_file: Path to markdown file
            toc_entries: List of TOC entry tuples
            headers: List of Header objects from AST
            toc_start: Line number where TOC starts

        Returns:
            List of validation issues
        """
        issues = []

        # Build anchor map from headers with emoji prefix
        header_anchors: Set[str] = set()
        for header in headers:
            if header.emoji:
                emoji_slug = header.emoji.strip(':').replace('_', '_')
                header_anchors.add(f"{emoji_slug}-{header.slug}")
            else:
                header_anchors.add(header.slug)

        # Check each TOC entry
        for i, (_, text, link) in enumerate(toc_entries):
            # Skip external links
            if link.startswith("http"):
                continue

            # Extract anchor (strip ./ prefix and #)
            if "#" not in link:
                continue

            anchor = link.lstrip("./").lstrip("#").split("#")[-1]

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
