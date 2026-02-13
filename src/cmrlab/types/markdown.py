"""Markdown structure models.

Provides typed representations of markdown elements extracted from AST parsing.
These models replace tuples and dicts for better type safety and clarity.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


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


@dataclass
class TableRow:
    """Represents a single row in a table.
    
    Attributes:
        cells: List of cell contents
        line: Line number (1-indexed)
        is_separator: True if this is the separator row (| --- | --- |)
    """
    cells: List[str]
    line: int
    is_separator: bool = False
    
    @property
    def column_count(self) -> int:
        """Number of columns in this row."""
        return len(self.cells)


@dataclass
class Table:
    """Represents a GFM table.
    
    Attributes:
        rows: All rows including header and separator
        start_line: Line number where table starts (1-indexed)
        end_line: Line number where table ends (1-indexed)
        column_count: Expected number of columns (from header row)
        alignments: Column alignments ('left', 'center', 'right', None)
    """
    rows: List[TableRow]
    start_line: int
    end_line: int
    column_count: int
    alignments: List[Optional[str]] = field(default_factory=list)
    
    @property
    def header_row(self) -> Optional[TableRow]:
        """Get header row (first row)."""
        return self.rows[0] if self.rows else None
    
    @property
    def separator_row(self) -> Optional[TableRow]:
        """Get separator row (second row)."""
        return self.rows[1] if len(self.rows) > 1 else None
    
    @property
    def data_rows(self) -> List[TableRow]:
        """Get data rows (after separator)."""
        return self.rows[2:] if len(self.rows) > 2 else []


@dataclass
class ParsedDocument:
    """Pre-parsed document with all AST elements.
    
    This is the primary interface for rules - parse once, access many times.
    
    Attributes:
        file_path: Path to the source file
        content: Raw file content (for fixes)
        headers: All headers in document order
        links: All links in document order
        code_blocks: All fenced code blocks
        list_items: All list items with nesting
        tables: All GFM tables
    """
    file_path: Path
    content: str
    headers: List['Header'] = field(default_factory=list)
    links: List['Link'] = field(default_factory=list)
    code_blocks: List['CodeBlock'] = field(default_factory=list)
    list_items: List['ListItem'] = field(default_factory=list)
    tables: List['Table'] = field(default_factory=list)
