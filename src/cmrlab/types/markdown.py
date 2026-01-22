"""Markdown structure models.

Provides typed representations of markdown elements extracted from AST parsing.
These models replace tuples and dicts for better type safety and clarity.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Header:
    """Represents a markdown header with metadata.
    
    Attributes:
        text: Full header text including emoji if present
        level: Header level (1-6 for h1-h6)
        line: Line number in source file (1-indexed)
        slug: URL-safe anchor slug for linking
        emoji: Emoji shortcode if present (e.g., ":book:")
        raw_text: Header text without emoji prefix
    """
    text: str
    level: int
    line: int
    slug: str
    emoji: Optional[str] = None
    raw_text: Optional[str] = None


@dataclass
class CodeBlock:
    """Represents a fenced code block.
    
    Attributes:
        language: Language specifier (e.g., "python", "bash") or None if missing
        content: Code block content (without fence delimiters)
        start_line: Line number where block starts (1-indexed)
        end_line: Line number where block ends (1-indexed)
        info: Full info string after opening fence
    """
    language: Optional[str]
    content: str
    start_line: int
    end_line: int
    info: Optional[str] = None


@dataclass
class Link:
    """Represents a markdown link.
    
    Attributes:
        href: Link destination URL or path
        text: Link label/text displayed to user
        line: Line number where link appears (1-indexed)
        is_external: True if link is http(s), False for internal/relative
        title: Link title attribute if present
        anchor: Anchor fragment without # (e.g., "section-name")
    """
    href: str
    text: str
    line: int
    is_external: bool
    title: Optional[str] = None
    anchor: Optional[str] = None
    
    def __post_init__(self):
        """Extract anchor from href if present."""
        if not self.anchor and "#" in self.href:
            self.anchor = self.href.split("#", 1)[1]


@dataclass
class ListItem:
    """Represents a list item (ordered or unordered).
    
    Attributes:
        content: Item text content
        line: Line number (1-indexed)
        level: Nesting level (0 for top-level)
        ordered: True for numbered lists, False for bullet lists
        marker: Original marker character (e.g., "-", "*", "1.")
    """
    content: str
    line: int
    level: int
    ordered: bool
    marker: str
