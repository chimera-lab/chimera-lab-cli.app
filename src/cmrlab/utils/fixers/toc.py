"""Table of Contents auto-generator and fixer.

Automatically generates or updates Table of Contents sections in markdown
files based on headers found in the document.
"""

import re
from typing import Tuple, List
from pathlib import Path

from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.types.markdown import Header


class TOCFixer(BaseFixer):
    """Generates or updates Table of Contents in markdown files.
    
    Generates a TOC from all headers found in the document,
    respecting template-specific rules for position and format.
    Uses AST parser to correctly identify headers and exclude code blocks.
    """
    
    def __init__(self, *args, **kwargs):
        """Initialize fixer with AST parser."""
        super().__init__(*args, **kwargs)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Generate or update Table of Contents using AST parser.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, 1 if TOC was generated/updated else 0)
        """
        if not self.is_enabled():
            return content, 0
        
        # Use AST parser to extract headers (automatically excludes code blocks)
        file_path = Path(self.file_path) if hasattr(self, 'file_path') else Path('temp.md')
        tokens = self._cache.get_or_parse(file_path, content, self._parser)
        headers = self._parser.extract_headers(tokens)
        
        if not headers:
            return content, 0
        
        # Generate TOC from AST headers
        toc_lines = self._generate_toc_from_ast(headers)
        
        # Find and replace or insert TOC
        lines = content.split("\n")
        lines, was_changed = self._update_toc(lines, toc_lines)
        
        fixed_content = "\n".join(lines)
        
        return fixed_content, (1 if was_changed else 0)
    
    def _find_yaml_frontmatter_ranges(self, lines: List[str]) -> List[Tuple[int, int]]:
        """Find YAML frontmatter blocks (between --- delimiters).
        
        Args:
            lines: Markdown file lines
            
        Returns:
            List of (start_index, end_index) tuples for YAML blocks
        """
        yaml_ranges = []
        in_yaml = False
        yaml_start = -1
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped == "---":
                if not in_yaml:
                    # Start of YAML block
                    in_yaml = True
                    yaml_start = i
                else:
                    # End of YAML block
                    yaml_ranges.append((yaml_start, i + 1))
                    in_yaml = False
                    yaml_start = -1
        
        return yaml_ranges
    
    def _is_in_yaml_range(self, index: int, yaml_ranges: List[Tuple[int, int]]) -> bool:
        """Check if line index is within any YAML frontmatter range.
        
        Args:
            index: Line index to check
            yaml_ranges: List of (start, end) tuples for YAML blocks
            
        Returns:
            True if index is within a YAML block
        """
        for start, end in yaml_ranges:
            if start <= index < end:
                return True
        return False
    
    def _find_code_block_ranges(self, lines: List[str]) -> List[Tuple[int, int]]:
        """Find code block ranges (between ``` or ~~~ delimiters).
        
        Args:
            lines: Markdown file lines
            
        Returns:
            List of (start_index, end_index) tuples for code blocks (0-indexed)
        """
        code_ranges = []
        in_code = False
        code_start = -1
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Check for code block delimiter (``` or ~~~)
            if stripped.startswith("```") or stripped.startswith("~~~"):
                if not in_code:
                    # Start of code block
                    in_code = True
                    code_start = i
                else:
                    # End of code block
                    code_ranges.append((code_start, i + 1))
                    in_code = False
                    code_start = -1
        
        return code_ranges
    
    def _is_in_code_block(self, index: int, code_ranges: List[Tuple[int, int]]) -> bool:
        """Check if line index is within any code block range.
        
        Args:
            index: Line index to check (0-indexed)
            code_ranges: List of (start, end) tuples for code blocks
            
        Returns:
            True if index is within a code block
        """
        for start, end in code_ranges:
            if start < index < end:  # Exclude delimiter lines
                return True
        return False

    def _extract_headers(self, lines: List[str]) -> List[Tuple[int, str, str, str]]:
        """Extract headers from markdown, excluding those in YAML frontmatter and code blocks.
        
        Args:
            lines: Markdown file lines
            
        Returns:
            List of (level, text, emoji, anchor) tuples where emoji is the emoji shortcode or empty string
        """
        headers = []
        header_pattern = re.compile(r"^#{1,6}\s+(.+)$")
        emoji_pattern = re.compile(r"^:([a-z0-9_+-]+):\s+(.+)$")
        yaml_ranges = self._find_yaml_frontmatter_ranges(lines)
        code_ranges = self._find_code_block_ranges(lines)
        
        for i, line in enumerate(lines):
            # Skip headers inside YAML frontmatter
            if self._is_in_yaml_range(i, yaml_ranges):
                continue
            
            # Skip headers inside code blocks
            if self._is_in_code_block(i, code_ranges):
                continue
                
            match = header_pattern.match(line.strip())
            if match:
                # Count # symbols for level
                level = len(line.strip()) - len(line.strip().lstrip("#"))
                text = match.group(1).strip()
                
                # Extract emoji if present
                emoji = ""
                raw_text = text
                emoji_match = emoji_pattern.match(text)
                if emoji_match:
                    emoji = emoji_match.group(1)  # e.g., "book"
                    raw_text = emoji_match.group(2)  # Text without emoji
                
                anchor = self._generate_anchor(raw_text)
                headers.append((level, text, emoji, anchor))
        
        return headers
    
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
        toc_rules = self.config.validation_rules.toc
        header_format = getattr(toc_rules, 'header_format', "## :book: Table of Contents")
        
        toc_lines = [
            header_format,
            "",
        ]
        
        # Include ALL header levels (no filtering)
        for header in headers:
            # Escape underscores in display text
            display_text = header.text.replace("_", r"\_")
            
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
    
    def _generate_anchor(self, text: str) -> str:
        """Generate GitHub-style anchor from header text (without emoji).
        
        Args:
            text: Header text without emoji prefix
            
        Returns:
            Anchor string (lowercase, hyphenated)
        """
        # Remove special chars but keep underscores and hyphens
        anchor = re.sub(r"[^\w\s-]", "", text)
        anchor = anchor.lower().strip()
        anchor = re.sub(r"[\s]+", "-", anchor)
        # Remove template variables {{...}} but keep content
        anchor = re.sub(r"\{\{([^}]+)\}\}", r"\1", anchor)
        # Remove remaining special characters
        anchor = re.sub(r"[^a-z0-9-]", "", anchor)
        return anchor
    
    def _generate_toc(self, headers: List[Tuple[int, str, str, str]]) -> List[str]:
        """Generate TOC lines from headers with emoji in anchors and ./ prefix.
        
        Uses configured header format from template rules.
        Format: - [text](./#emoji-anchor) for headers with emoji
                - [text](./#anchor) for headers without emoji
        
        Only includes headers up to level 3 (H1, H2, H3).
        
        Args:
            headers: List of (level, text, emoji, anchor) tuples
            
        Returns:
            List of TOC lines
        """
        if not headers:
            return []
        
        # Get header format from config (default to standard format)
        toc_rules = self.config.validation_rules.toc
        header_format = getattr(toc_rules, 'header_format', "## :book: Table of Contents")
        
        toc_lines = [
            header_format,
            "",
        ]
        
        for level, text, emoji, anchor in headers:
            # Skip headers beyond level 3 (only include H1, H2, H3)
            if level > 3:
                continue
            
            # Escape underscores in display text
            display_text = text.replace("_", r"\_")
            
            # Calculate indent (2 spaces per level, relative to first header)
            indent = "  " * (level - headers[0][0])
            
            # Build anchor with emoji prefix and ./ for MarkdownLint
            if emoji:
                full_anchor = f"./#{emoji}-{anchor}"
            else:
                full_anchor = f"./#{anchor}"
            
            toc_lines.append(f"{indent}- [{display_text}]({full_anchor})")
        
        toc_lines.append("")
        return toc_lines
    
    def _update_toc(
        self, lines: List[str], toc_lines: List[str]
    ) -> Tuple[List[str], bool]:
        """Replace existing TOC or insert new one, preserving YAML frontmatter.
        
        Args:
            lines: Original markdown lines
            toc_lines: Generated TOC lines
            
        Returns:
            Tuple of (updated_lines, was_changed)
        """
        # Find existing TOC
        toc_start = -1
        toc_end = -1
        toc_pattern = re.compile(
            r"^##\s+:(?:book|bookmark_tabs):\s+Table\s+of\s+Contents?",
            re.IGNORECASE
        )
        
        for i, line in enumerate(lines):
            if toc_pattern.match(line.strip()):
                toc_start = i
                # Find end of TOC (next header, but stop before YAML frontmatter)
                for j in range(i + 1, len(lines)):
                    # Check if we hit YAML frontmatter (---)
                    if lines[j].strip() == "---":
                        toc_end = j
                        break
                    # Check if we hit next header (## level)
                    if lines[j].strip().startswith("##"):
                        toc_end = j
                        break
                break
        
        if toc_start >= 0:
            # Replace existing TOC
            if toc_end < 0:
                toc_end = len(lines)
            
            # Check if content changed
            old_toc = lines[toc_start:toc_end]
            was_changed = old_toc != toc_lines
            
            if was_changed:
                lines = (
                    lines[:toc_start]
                    + toc_lines
                    + lines[toc_end:]
                )
            
            return lines, was_changed
        
        else:
            # Insert new TOC after H1
            h1_index = -1
            for i, line in enumerate(lines):
                if re.match(r"^#\s+", line.strip()):
                    h1_index = i
                    break
            
            if h1_index >= 0:
                # Insert after H1 + blank line
                insert_index = h1_index + 1
                if (
                    insert_index < len(lines)
                    and lines[insert_index].strip() == ""
                ):
                    insert_index += 1
                
                lines = (
                    lines[:insert_index]
                    + toc_lines
                    + lines[insert_index:]
                )
            else:
                # Insert at beginning
                lines = toc_lines + lines
            
            return lines, True
    
    def is_enabled(self) -> bool:
        """Check if TOC generation is enabled."""
        return (
            self.config.validation_rules.toc.enabled
            and self.config.validation_rules.toc.auto_generate
        )
