"""Centralized markdown AST parsing using markdown-it-py.

This module provides a unified interface for parsing markdown documents into
Abstract Syntax Trees (AST) and extracting structured elements. It eliminates
code duplication across validators and ensures consistent parsing behavior.

Key features:
- Automatic YAML frontmatter removal
- Header extraction with emoji detection and slug generation
- Code block extraction with language info
- Link extraction with external/internal classification
- Line number mapping for validation messages
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from markdown_it import MarkdownIt
from markdown_it.token import Token

from cmrlab.types.markdown import Header, CodeBlock, Link, ListItem


class MarkdownASTParser:
    """Centralized parser for markdown documents using markdown-it-py.
    
    This class provides methods to parse markdown into tokens and extract
    structured elements (headers, links, code blocks, etc.) with full metadata.
    
    Example:
        parser = MarkdownASTParser()
        content = Path("README.md").read_text()
        tokens = parser.parse(content)
        headers = parser.extract_headers(tokens)
        
        for header in headers:
            print(f"H{header.level}: {header.text} (line {header.line})")
    """
    
    def __init__(self):
        """Initialize parser with markdown-it instance."""
        self._md = MarkdownIt()
        self._emoji_pattern = re.compile(r'^(:[a-z0-9_+-]+:)\s*(.*)$')
        self._slug_counter: Dict[str, int] = {}
    
    def parse(self, content: str) -> List[Token]:
        """Parse markdown content into token list.
        
        Automatically removes YAML frontmatter before parsing to prevent
        it from being interpreted as markdown content.
        
        Args:
            content: Raw markdown content as string
            
        Returns:
            List of markdown-it tokens representing document structure
        """
        # Remove YAML frontmatter (--- ... ---)
        if content.startswith("---"):
            end_idx = content.find("\n---\n", 4)
            if end_idx != -1:
                content = content[end_idx + 5:]  # Skip past closing ---\n
        
        return self._md.parse(content)
    
    def extract_headers(self, tokens: List[Token]) -> List[Header]:
        """Extract all headers from token list with full metadata.
        
        Headers in code blocks are automatically excluded. Each header gets:
        - Line number for validation messages
        - Unique slug for anchor generation (handles duplicates)
        - Emoji detection and extraction
        - Raw text without emoji prefix
        
        Args:
            tokens: Token list from parse()
            
        Returns:
            List of Header objects with complete metadata
        """
        headers: List[Header] = []
        self._slug_counter.clear()  # Reset for each document
        
        for idx, token in enumerate(tokens):
            if token.type == "heading_open" and token.tag.startswith("h"):
                level = int(token.tag[1])
                
                # Extract header content from next inline token
                text = ""
                if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
                    text = tokens[idx + 1].content
                
                # Get line number (1-indexed)
                line = token.map[0] + 1 if token.map else 0
                
                # Extract emoji and raw text
                emoji, raw_text = self._extract_emoji(text)
                
                # Generate unique slug
                slug = self._generate_slug(raw_text or text)
                
                headers.append(Header(
                    text=text,
                    level=level,
                    line=line,
                    slug=slug,
                    emoji=emoji,
                    raw_text=raw_text
                ))
        
        return headers
    
    def extract_code_blocks(self, tokens: List[Token]) -> List[CodeBlock]:
        """Extract all fenced code blocks with language and location info.
        
        Args:
            tokens: Token list from parse()
            
        Returns:
            List of CodeBlock objects with language, content, and line ranges
        """
        code_blocks: List[CodeBlock] = []
        
        for token in tokens:
            if token.type == "fence":
                # Extract language from info string
                language = None
                info = token.info.strip() if token.info else None
                if info:
                    # Language is first word of info string
                    language = info.split()[0] if info else None
                
                # Get line range
                start_line = token.map[0] + 1 if token.map else 0
                end_line = token.map[1] if token.map else 0
                
                code_blocks.append(CodeBlock(
                    language=language,
                    content=token.content,
                    start_line=start_line,
                    end_line=end_line,
                    info=info
                ))
        
        return code_blocks
    
    def extract_links(self, tokens: List[Token]) -> List[Link]:
        """Extract all links from token list with classification.
        
        Args:
            tokens: Token list from parse()
            
        Returns:
            List of Link objects with href, text, and external/internal flag
        """
        links: List[Link] = []
        
        for token in tokens:
            if token.type == "inline" and hasattr(token, "children") and token.children:
                for idx, child_token in enumerate(token.children):
                    if child_token.type == "link_open":
                        href = child_token.attrGet("href") or ""
                        title = child_token.attrGet("title")
                        
                        # Extract link text from following tokens
                        text = self._extract_link_text(token.children, idx)
                        
                        # Get line number
                        line = token.map[0] + 1 if token.map else 0
                        
                        # Classify as external or internal
                        is_external = href.startswith("http://") or href.startswith("https://")
                        
                        links.append(Link(
                            href=href,
                            text=text,
                            line=line,
                            is_external=is_external,
                            title=title
                        ))
        
        return links
    
    def extract_list_items(self, tokens: List[Token]) -> List[ListItem]:
        """Extract list items with nesting level information.
        
        Args:
            tokens: Token list from parse()
            
        Returns:
            List of ListItem objects with content, level, and type
        """
        items: List[ListItem] = []
        list_stack: List[Tuple[str, int]] = []  # (type, level)
        current_level = 0
        
        for idx, token in enumerate(tokens):
            if token.type == "bullet_list_open":
                list_stack.append(("bullet", current_level))
                current_level += 1
            elif token.type == "ordered_list_open":
                list_stack.append(("ordered", current_level))
                current_level += 1
            elif token.type in ("bullet_list_close", "ordered_list_close"):
                if list_stack:
                    list_stack.pop()
                    current_level -= 1
            elif token.type == "list_item_open":
                # Get content from next inline token
                content = ""
                if idx + 2 < len(tokens) and tokens[idx + 2].type == "inline":
                    content = tokens[idx + 2].content
                
                line = token.map[0] + 1 if token.map else 0
                
                # Determine list type and marker
                ordered = list_stack[-1][0] == "ordered" if list_stack else False
                level = list_stack[-1][1] if list_stack else 0
                marker = "1." if ordered else "-"
                
                items.append(ListItem(
                    content=content,
                    line=line,
                    level=level,
                    ordered=ordered,
                    marker=marker
                ))
        
        return items
    
    def get_line_mapping(self, tokens: List[Token]) -> Dict[int, Token]:
        """Create mapping from line numbers to tokens.
        
        Useful for finding which token is at a specific line for validation.
        
        Args:
            tokens: Token list from parse()
            
        Returns:
            Dict mapping line number (1-indexed) to token
        """
        line_map: Dict[int, Token] = {}
        
        for token in tokens:
            if token.map:
                for line_num in range(token.map[0] + 1, token.map[1] + 1):
                    if line_num not in line_map:
                        line_map[line_num] = token
        
        return line_map
    
    def _extract_emoji(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract emoji shortcode from beginning of text.
        
        Args:
            text: Header or text content
            
        Returns:
            Tuple of (emoji_shortcode, text_without_emoji) or (None, None)
        """
        match = self._emoji_pattern.match(text.strip())
        if match:
            return match.group(1), match.group(2).strip()
        return None, None
    
    def _generate_slug(self, text: str) -> str:
        """Generate URL-safe slug from header text.
        
        Handles duplicate headers by appending -1, -2, etc. to match
        GitHub/markdown processor behavior.
        
        Args:
            text: Header text (without emoji)
            
        Returns:
            Unique URL-safe slug
        """
        # Remove emoji shortcodes
        slug = re.sub(r':([a-z0-9_+-]+):', r'\1', text)
        
        # Convert to lowercase, remove special chars, replace spaces with hyphens
        slug = re.sub(r'[^a-zA-Z0-9_\s-]', '', slug).strip().lower()
        slug = re.sub(r'[\s]+', '-', slug)
        
        # Handle duplicates
        if slug in self._slug_counter:
            self._slug_counter[slug] += 1
            return f"{slug}-{self._slug_counter[slug]}"
        else:
            self._slug_counter[slug] = 0
            return slug
    
    @staticmethod
    def _extract_link_text(tokens: List[Token], link_open_index: int) -> str:
        """Extract text content from link tokens.
        
        Args:
            tokens: List of inline tokens
            link_open_index: Index of link_open token
            
        Returns:
            Concatenated link text
        """
        text_parts: List[str] = []
        
        for token in tokens[link_open_index + 1:]:
            if token.type == "link_close":
                break
            if token.content:
                text_parts.append(token.content)
        
        return "".join(text_parts).strip()
