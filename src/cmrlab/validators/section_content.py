"""Base class for validators that check specific section content.

This module provides SectionContentValidator, an abstract base for validators
that need to find and validate content within specific markdown sections.

Uses AST parsing for reliable section detection.

Example validators that could extend this:
- InstallationValidator: Checks Installation section has code blocks
- UsageValidator: Checks Usage section has examples
- ContributingValidator: Checks Contributing has required subsections
"""

import re
from pathlib import Path
from typing import List, Optional, Tuple

from cmrlab.validators.base import BaseValidator, ValidationIssue
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.types.markdown import Header, CodeBlock


class SectionContentValidator(BaseValidator):
    """Abstract base for validators that check specific section content.
    
    Provides utilities for finding sections by header and extracting content
    between sections using AST parsing for reliability.
    
    Subclasses should override:
    - validate(): Main validation logic
    - is_enabled(): Check if validator should run
    
    Utilities provided:
    - _find_section_by_header_ast(): Find section by header text using AST
    - _extract_section_content(): Get content between section boundaries
    - _find_code_blocks_ast(): Find code blocks using AST extraction
    - _find_lists(): Find list items in content
    """
    
    def __init__(self, repo_root: Path, *args, **kwargs):
        """Initialize validator with AST parser.
        
        Args:
            repo_root: Repository root path
            *args, **kwargs: Additional arguments for parent class
        """
        super().__init__(repo_root, *args, **kwargs)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    def _find_section_by_header_ast(
        self,
        file_path: Path,
        header_text: str,
        header_level: int = 2,
        case_sensitive: bool = False
    ) -> Tuple[int, int]:
        """Find section by header text using AST parsing.
        
        Searches for a header matching the specified text and returns the
        line range of that section (from header to next same/higher level header).
        
        Args:
            file_path: Path to markdown file
            header_text: Expected header text (without # markers and emoji)
            header_level: Expected header level (1-6)
            case_sensitive: Whether header text match should be case sensitive
            
        Returns:
            Tuple of (start_line, end_line) where:
            - start_line: 1-based line number of header (0 if not found)
            - end_line: 1-based line number where section ends (exclusive)
        """
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._cache.get_or_parse(file_path, content, self._parser)
            headers = self._parser.extract_headers(tokens)
            
            if not case_sensitive:
                header_text = header_text.lower()
            
            # Find target header
            for i, header in enumerate(headers):
                text = header.text if case_sensitive else header.text.lower()
                
                if text == header_text and header.level == header_level:
                    start_line = header.line
                    
                    # Find end of section (next header at same or higher level)
                    for next_header in headers[i+1:]:
                        if next_header.level <= header_level:
                            return start_line, next_header.line
                    
                    # Section extends to end of file
                    lines = content.count('\n') + 1
                    return start_line, lines + 1
            
            # Section not found
            return 0, 0
        except Exception:
            return 0, 0
    
    def _extract_section_content(
        self,
        lines: List[str],
        start_line: int,
        end_line: int,
        skip_header: bool = True
    ) -> str:
        """Extract content between section boundaries.
        
        Args:
            lines: List of markdown lines
            start_line: 1-based line number where section starts
            end_line: 1-based line number where section ends (exclusive)
            skip_header: If True, skip the header line itself
            
        Returns:
            Section content as string
        """
        if start_line <= 0 or end_line <= start_line:
            return ""
        
        # Adjust for 0-based indexing
        start_idx = start_line - 1
        end_idx = end_line - 1
        
        # Skip header line if requested
        if skip_header:
            start_idx += 1
        
        # Extract and join
        section_lines = lines[start_idx:end_idx]
        return '\n'.join(section_lines)
    
    def _find_code_blocks_ast(self, file_path: Path) -> List[CodeBlock]:
        """Find code blocks using AST extraction.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            List of CodeBlock objects with language, content, and line info
        """
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._cache.get_or_parse(file_path, content, self._parser)
            return self._parser.extract_code_blocks(tokens)
        except Exception:
            return []
    
    def _find_lists(self, content: str) -> List[List[str]]:
        """Find list items in content.
        
        Args:
            content: Markdown content to search
            
        Returns:
            List of lists, where each inner list contains list items
        """
        lists = []
        lines = content.split('\n')
        current_list = []
        in_list = False
        
        list_pattern = re.compile(r'^\s*[-*+]\s+(.+)$')
        
        for line in lines:
            match = list_pattern.match(line)
            if match:
                if not in_list:
                    in_list = True
                    current_list = []
                current_list.append(match.group(1).strip())
            elif in_list and line.strip() == '':
                # Empty line might continue list
                continue
            elif in_list:
                # Non-list line, end current list
                if current_list:
                    lists.append(current_list)
                current_list = []
                in_list = False
        
        # Don't forget last list
        if current_list:
            lists.append(current_list)
        
        return lists
    
    def _count_paragraphs(self, content: str) -> int:
        """Count paragraphs in content.
        
        A paragraph is a block of non-empty lines separated by blank lines.
        
        Args:
            content: Markdown content
            
        Returns:
            Number of paragraphs
        """
        lines = content.split('\n')
        paragraph_count = 0
        in_paragraph = False
        
        for line in lines:
            if line.strip():
                if not in_paragraph:
                    paragraph_count += 1
                    in_paragraph = True
            else:
                in_paragraph = False
        
        return paragraph_count
