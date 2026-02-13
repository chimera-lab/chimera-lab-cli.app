"""Table of Contents generation rule.

Uses document-level dispatch for TOC generation and validation.
"""

import re
from pathlib import Path
from typing import List, Tuple

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import Header, ParsedDocument


class TOCRule(DocumentRule):
    """Generates or updates Table of Contents in markdown files.
    
    Document-level rule (needs all headers):
    - Detects missing or outdated Table of Contents
    - Generates TOC from document headers
    """
    
    def __init__(self, config):
        """Initialize with TOC header pattern.
        
        Args:
            config: Template configuration object
        """
        super().__init__(config)
        self._toc_pattern = re.compile(
            r"^##\s+:(?:book|bookmark_tabs):\s+Table\s+of\s+Contents?",
            re.IGNORECASE
        )
    
    @property
    def rule_id(self) -> str:
        return "toc-generation"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.WARNING
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Check if TOC is present and up-to-date.
        
        Args:
            doc: Pre-parsed document with headers
            ctx: Document context
        
        Returns:
            List of issues found (empty if TOC is valid)
        """
        if not self.is_enabled():
            return []
        
        if not doc.headers:
            return []
        
        lines = doc.content.split("\n")
        
        # Generate expected TOC
        expected_toc_lines = self._generate_toc_from_ast(doc.headers)
        
        # Find existing TOC
        toc_start, toc_end = self._find_toc_range(lines)
        
        if toc_start < 0:
            # TOC is missing
            return [
                Issue(
                    rule_id=self.rule_id,
                    severity=self.severity,
                    line=1,
                    column=1,
                    message="Table of Contents is missing",
                    fix_available=True,
                    context={'expected_toc': expected_toc_lines},
                )
            ]
        
        # Compare existing TOC with expected
        existing_toc = lines[toc_start:toc_end]
        if existing_toc != expected_toc_lines:
            return [
                Issue(
                    rule_id=self.rule_id,
                    severity=self.severity,
                    line=toc_start + 1,  # Convert to 1-indexed
                    column=1,
                    message="Table of Contents is outdated",
                    fix_available=True,
                    context={'expected_toc': expected_toc_lines},
                )
            ]
        
        return []
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Generate or update Table of Contents.
        
        Args:
            content: Original content
            issue: The issue to fix
            ctx: Document context with headers
        
        Returns:
            Content with generated/updated TOC
        """
        if not ctx.document or not ctx.document.headers:
            return content
        
        # Generate TOC lines from pre-parsed headers
        toc_lines = self._generate_toc_from_ast(ctx.document.headers)
        
        # Update or insert TOC
        lines = content.split("\n")
        updated_lines = self._update_toc(lines, toc_lines)
        
        return "\n".join(updated_lines)
    
    def _generate_toc_from_ast(self, headers: List[Header]) -> List[str]:
        """Generate TOC lines from AST-parsed headers.
        
        Includes ALL header levels (H1-H6).
        Uses configured header format from template rules.
        Format: - [text](./#emoji-anchor) for headers with emoji
                - [text](./#anchor) for headers without emoji
        
        Args:
            headers: List of Header objects from AST parser
            
        Returns:
            List of TOC lines
        """
        if not headers:
            return []
        
        # Get header format from config
        try:
            header_format = self.config.validation_rules.toc.header_format
        except AttributeError:
            header_format = "## :book: Table of Contents"
        
        toc_lines = [
            header_format,
            "",
        ]
        
        # Include ALL header levels (no filtering)
        for header in headers:
            # Use header text as-is (no escaping needed in link text)
            # mdformat normalizes escapes, so we match that behavior
            display_text = header.text
            
            # Calculate indent (2 spaces per level, relative to first header)
            indent = "  " * (header.level - headers[0].level)
            
            # Build anchor with emoji prefix and ./ for MarkdownLint
            if header.emoji:
                emoji_slug = header.emoji.strip(':').replace('_', '_')
                full_anchor = f"./#{emoji_slug}-{header.slug}"
            else:
                full_anchor = f"./#{header.slug}"
            
            toc_lines.append(f"{indent}- [{display_text}]({full_anchor})")
        
        toc_lines.append("")
        return toc_lines
    
    def _find_toc_range(self, lines: List[str]) -> Tuple[int, int]:
        """Find the range of lines containing the TOC.
        
        Args:
            lines: Markdown file lines
        
        Returns:
            Tuple of (start_index, end_index), or (-1, -1) if not found
        """
        toc_start = -1
        toc_end = -1
        
        for i, line in enumerate(lines):
            if self._toc_pattern.match(line.strip()):
                toc_start = i
                # Find end of TOC (next header or YAML frontmatter)
                for j in range(i + 1, len(lines)):
                    # Check if we hit YAML frontmatter (---)
                    if lines[j].strip() == "---":
                        toc_end = j
                        break
                    # Check if we hit next header (## level)
                    if lines[j].strip().startswith("##"):
                        toc_end = j
                        break
                
                # If no end found, go to end of file
                if toc_end < 0:
                    toc_end = len(lines)
                
                break
        
        return toc_start, toc_end
    
    def _update_toc(self, lines: List[str], toc_lines: List[str]) -> List[str]:
        """Replace existing TOC or insert new one.
        
        Args:
            lines: Original markdown lines
            toc_lines: Generated TOC lines
            
        Returns:
            Updated lines with TOC
        """
        toc_start, toc_end = self._find_toc_range(lines)
        
        if toc_start >= 0:
            # Replace existing TOC
            return (
                lines[:toc_start]
                + toc_lines
                + lines[toc_end:]
            )
        else:
            # Insert new TOC after H1
            h1_index = self._find_h1_index(lines)
            
            if h1_index >= 0:
                # Insert after H1 + blank line
                insert_index = h1_index + 1
                if (
                    insert_index < len(lines)
                    and lines[insert_index].strip() == ""
                ):
                    insert_index += 1
                
                return (
                    lines[:insert_index]
                    + toc_lines
                    + lines[insert_index:]
                )
            else:
                # Insert at beginning
                return toc_lines + lines
    
    def _find_h1_index(self, lines: List[str]) -> int:
        """Find the index of the first H1 header.
        
        Args:
            lines: Markdown file lines
        
        Returns:
            Line index of H1, or -1 if not found
        """
        for i, line in enumerate(lines):
            if re.match(r"^#\s+", line.strip()):
                return i
        return -1
    
    def is_enabled(self) -> bool:
        """Check if TOC generation is enabled.
        
        Returns:
            True if toc.enabled and toc.auto_generate in config
        """
        try:
            return (
                self.config.validation_rules.toc.enabled
                and self.config.validation_rules.toc.auto_generate
            )
        except AttributeError:
            return False
