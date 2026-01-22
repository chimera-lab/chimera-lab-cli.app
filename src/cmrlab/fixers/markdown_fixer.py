"""Markdown fixer using AST-based manipulation.

This module provides MarkdownFixer class that automatically corrects common
markdown issues detected by validators. Uses AST parsing for reliable
document manipulation.

Features:
- Add missing language specifiers to code blocks
- Fix header hierarchy (skip levels, incorrect nesting)
- Regenerate Table of Contents from headers
- Preserve YAML frontmatter and formatting

Author: chimera-lab
Created: 2026-01-13
"""

from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import re

from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.types.markdown import Header, CodeBlock


@dataclass
class FixResult:
    """Result of a fix operation."""
    success: bool
    message: str
    changes_made: int
    file_path: Optional[Path] = None


class MarkdownFixer:
    """Automatically fix common markdown issues using AST manipulation.
    
    This class provides methods to fix issues detected by validators:
    - Missing language specifiers in code blocks
    - Invalid header hierarchy
    - Outdated or missing Table of Contents
    
    All operations preserve document structure and YAML frontmatter.
    """
    
    def __init__(self):
        """Initialize fixer with AST parser."""
        self._parser = MarkdownASTParser()
    
    def fix_missing_language(
        self,
        file_path: Path,
        default_language: str = "text",
        dry_run: bool = False
    ) -> FixResult:
        """Add language specifiers to code blocks missing them.
        
        Args:
            file_path: Path to markdown file
            default_language: Default language to use (default: "text")
            dry_run: If True, don't write changes (default: False)
            
        Returns:
            FixResult with success status and changes count
        """
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._parser.parse(content)
            code_blocks = self._parser.extract_code_blocks(tokens)
            
            # Find code blocks without language
            blocks_to_fix = [cb for cb in code_blocks if not cb.language]
            
            if not blocks_to_fix:
                return FixResult(
                    success=True,
                    message="No code blocks missing language specifiers",
                    changes_made=0,
                    file_path=file_path
                )
            
            # Apply fixes by replacing lines
            lines = content.splitlines(keepends=True)
            changes_made = 0
            
            for block in blocks_to_fix:
                line_idx = block.start_line - 1  # Convert to 0-based
                if line_idx < len(lines):
                    # Replace ``` with ```language
                    old_line = lines[line_idx]
                    if old_line.strip() == "```":
                        lines[line_idx] = old_line.replace("```", f"```{default_language}")
                        changes_made += 1
            
            if not dry_run and changes_made > 0:
                file_path.write_text(''.join(lines), encoding='utf-8')
            
            return FixResult(
                success=True,
                message=f"Fixed {changes_made} code block(s)",
                changes_made=changes_made,
                file_path=file_path
            )
            
        except Exception as e:
            return FixResult(
                success=False,
                message=f"Failed to fix code blocks: {e}",
                changes_made=0,
                file_path=file_path
            )
    
    def fix_header_hierarchy(
        self,
        file_path: Path,
        dry_run: bool = False
    ) -> FixResult:
        """Fix header hierarchy by correcting skip levels.
        
        Ensures headers don't skip levels (e.g., H1 → H3 becomes H1 → H2).
        Preserves H1 and adjusts subsequent headers accordingly.
        
        Args:
            file_path: Path to markdown file
            dry_run: If True, don't write changes (default: False)
            
        Returns:
            FixResult with success status and changes count
        """
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._parser.parse(content)
            headers = self._parser.extract_headers(tokens)
            
            if not headers:
                return FixResult(
                    success=True,
                    message="No headers found",
                    changes_made=0,
                    file_path=file_path
                )
            
            # Calculate correct hierarchy
            corrections = self._calculate_hierarchy_corrections(headers)
            
            if not corrections:
                return FixResult(
                    success=True,
                    message="Header hierarchy is correct",
                    changes_made=0,
                    file_path=file_path
                )
            
            # Apply corrections
            lines = content.splitlines(keepends=True)
            changes_made = 0
            
            for line_num, new_level in corrections:
                line_idx = line_num - 1
                if line_idx < len(lines):
                    old_line = lines[line_idx]
                    # Replace header markers
                    if old_line.lstrip().startswith('#'):
                        # Find where header markers end
                        stripped = old_line.lstrip()
                        old_markers = stripped.split()[0]  # Get ### part
                        new_markers = '#' * new_level
                        lines[line_idx] = old_line.replace(old_markers, new_markers, 1)
                        changes_made += 1
            
            if not dry_run and changes_made > 0:
                file_path.write_text(''.join(lines), encoding='utf-8')
            
            return FixResult(
                success=True,
                message=f"Fixed {changes_made} header(s)",
                changes_made=changes_made,
                file_path=file_path
            )
            
        except Exception as e:
            return FixResult(
                success=False,
                message=f"Failed to fix header hierarchy: {e}",
                changes_made=0,
                file_path=file_path
            )
    
    def regenerate_toc(
        self,
        file_path: Path,
        toc_title: str = "Table of Contents",
        max_level: int = 6,
        dry_run: bool = False
    ) -> FixResult:
        """Regenerate Table of Contents from document headers.
        
        Finds existing TOC section or creates new one after H1, generating
        links from all headers in document.
        
        Args:
            file_path: Path to markdown file
            toc_title: Title for TOC section (default: "Table of Contents")
            max_level: Maximum header level to include (default: 6 for all levels)
            dry_run: If True, don't write changes (default: False)
            
        Returns:
            FixResult with success status and changes count
        """
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._parser.parse(content)
            headers = self._parser.extract_headers(tokens)
            
            if not headers:
                return FixResult(
                    success=False,
                    message="No headers found to generate TOC",
                    changes_made=0,
                    file_path=file_path
                )
            
            # Generate TOC content
            toc_lines = self._generate_toc_content(headers, max_level)
            
            if not toc_lines:
                return FixResult(
                    success=False,
                    message=f"No headers <= H{max_level} to include in TOC",
                    changes_made=0,
                    file_path=file_path
                )
            
            # Find or create TOC section
            lines = content.splitlines(keepends=True)
            toc_start, toc_end = self._find_toc_section(headers, toc_title)
            
            if toc_start > 0:
                # Replace existing TOC
                before = lines[:toc_start]
                after = lines[toc_end-1:] if toc_end <= len(lines) else []
                new_content = before + toc_lines + ['\n'] + after
                action = "Updated"
            else:
                # Insert new TOC after H1
                h1_line = headers[0].line if headers[0].level == 1 else 0
                if h1_line > 0:
                    before = lines[:h1_line]
                    after = lines[h1_line:]
                    toc_header = [f"\n## :book: {toc_title}\n\n"]
                    new_content = before + toc_header + toc_lines + ['\n'] + after
                    action = "Created"
                else:
                    # No H1, insert at top
                    toc_header = [f"## :book: {toc_title}\n\n"]
                    new_content = toc_header + toc_lines + ['\n'] + lines
                    action = "Created"
            
            if not dry_run:
                file_path.write_text(''.join(new_content), encoding='utf-8')
            
            return FixResult(
                success=True,
                message=f"{action} TOC with {len(toc_lines)} entries",
                changes_made=len(toc_lines),
                file_path=file_path
            )
            
        except Exception as e:
            return FixResult(
                success=False,
                message=f"Failed to regenerate TOC: {e}",
                changes_made=0,
                file_path=file_path
            )
    
    def _calculate_hierarchy_corrections(
        self,
        headers: List[Header]
    ) -> List[Tuple[int, int]]:
        """Calculate header level corrections to fix hierarchy.
        
        Args:
            headers: List of headers from document
            
        Returns:
            List of (line_number, new_level) tuples for corrections
        """
        corrections = []
        last_level = 0
        
        for header in headers:
            current_level = header.level
            
            # First header or H1 - always correct
            if last_level == 0 or current_level == 1:
                last_level = current_level
                continue
            
            # Check for skip levels
            if current_level > last_level + 1:
                # Skipped a level, correct to last_level + 1
                new_level = last_level + 1
                corrections.append((header.line, new_level))
                last_level = new_level
            else:
                last_level = current_level
        
        return corrections
    
    def _generate_toc_content(
        self,
        headers: List[Header],
        max_level: int
    ) -> List[str]:
        """Generate TOC content from headers.
        
        Args:
            headers: List of headers from document
            max_level: Maximum header level to include
            
        Returns:
            List of formatted TOC lines (with blank line at start for formatting)
        """
        toc_lines = ["\n"]  # Start with blank line after TOC header
        
        for header in headers:
            # Skip headers beyond max_level (default 6 includes all)
            if header.level > max_level:
                continue
            
            # Create indented list item with link
            # H1 = no indent, H2 = 2 spaces, H3 = 4 spaces, etc.
            indent = "  " * (header.level - 1)
            
            # Format link text with escaped underscore in emoji
            # e.g., ":file_folder:" -> ":file\_folder:"
            link_text = header.text.replace("_", r"\_")
            
            # Build anchor with emoji prefix and ./ for MarkdownLint
            # e.g., ":book: Table of Contents" -> "./#book-table-of-contents"
            if header.emoji:
                emoji_slug = header.emoji.strip(':').replace('_', '_')  # Keep underscores
                anchor = f"./#{emoji_slug}-{header.slug}"
            else:
                anchor = f"./#{header.slug}"
            
            toc_lines.append(f"{indent}- [{link_text}]({anchor})\n")
        
        return toc_lines
    
    def _find_toc_section(
        self,
        headers: List[Header],
        toc_title: str
    ) -> Tuple[int, int]:
        """Find existing TOC section in document.
        
        Args:
            headers: List of headers from document
            toc_title: Expected TOC title
            
        Returns:
            Tuple of (start_line, end_line), (0, 0) if not found
        """
        for i, header in enumerate(headers):
            if header.level == 2 and toc_title.lower() in header.text.lower():
                start_line = header.line
                
                # Find end of section (next H2 or higher)
                for next_header in headers[i+1:]:
                    if next_header.level <= 2:
                        return start_line, next_header.line
                
                # TOC extends to end of document
                return start_line, 999999
        
        return 0, 0
    
    def fix_all(
        self,
        file_path: Path,
        default_language: str = "text",
        dry_run: bool = False
    ) -> List[FixResult]:
        """Apply all available fixes to a file.
        
        Args:
            file_path: Path to markdown file
            default_language: Default language for code blocks
            dry_run: If True, don't write changes
            
        Returns:
            List of FixResult for each fix applied
        """
        results = []
        
        # Fix code blocks
        results.append(self.fix_missing_language(file_path, default_language, dry_run))
        
        # Fix header hierarchy
        results.append(self.fix_header_hierarchy(file_path, dry_run))
        
        # Regenerate TOC
        results.append(self.regenerate_toc(file_path, dry_run=dry_run))
        
        return results
