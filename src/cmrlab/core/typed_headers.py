"""Typed headers registry for chimera-lab documentation system.

This module defines the canonical registry of typed headers that can be used
in markdown documents. Each header has a name, emoji, content type, and description.

Usage:
    from cmrlab.core.typed_headers import TYPED_HEADERS, get_typed_header, is_typed_header
    
    # Check if header is typed
    if is_typed_header("Overview"):
        header = get_typed_header("Overview")
        print(f"{header.emoji} {header.name}")
    
    # Get all headers
    for name, header in TYPED_HEADERS.items():
        print(f"{header.name}: {header.description}")
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Dict, Optional

import emoji
from pydantic import BaseModel, Field


class ContentType(str, Enum):
    """Content type for typed headers."""
    
    FIXED = "Fixed"
    VARIABLE = "Variable"


class TypedHeader(BaseModel):
    """Model for a typed header in the chimera-lab system.
    
    Attributes:
        name: Header name (e.g., "Overview", "Step")
        emoji: Native emoji character (shortcode auto-derived using emoji.demojize())
        content_type: "Fixed" for exact match, "Variable" for pattern match
        description: Human-readable description of header purpose
        shortcode_override: Optional explicit shortcode override (e.g., "dart" instead of "bullseye")
    """
    
    name: str = Field(..., description="Header name")
    emoji: str = Field(..., description="Native emoji character")
    content_type: ContentType = Field(..., description="Content matching type")
    description: str = Field(..., description="Header purpose description")
    shortcode_override: Optional[str] = Field(None, description="Explicit shortcode override")
    
    @property
    def shortcode(self) -> str:
        """Get GitHub emoji shortcode for this header.
        
        Returns:
            Shortcode like ':book:', ':telescope:', ':dart:'
        """
        # Use explicit shortcode if provided, otherwise auto-derive
        if self.shortcode_override:
            return self.shortcode_override
        return emoji.demojize(self.emoji)


# Typed Headers Registry - Generated from cmr docs headers
TYPED_HEADERS: Dict[str, TypedHeader] = {
    "Appendix": TypedHeader(
        name="Appendix",
        emoji="📎",        content_type=ContentType.FIXED,
        description="Supplementary material"
    ),
    "Chapter": TypedHeader(
        name="Chapter",
        emoji="📖",        content_type=ContentType.VARIABLE,
        description="Major document section (e.g., 'Chapter: Introduction')"
    ),
    "Common Problems": TypedHeader(
        name="Common Problems",
        emoji="🛠️",        content_type=ContentType.FIXED,
        description="Known issues and solutions"
    ),
    "Components": TypedHeader(
        name="Components",
        emoji="🧩",        content_type=ContentType.FIXED,
        description="System components description"
    ),
    "Configuration": TypedHeader(
        name="Configuration",
        emoji="🔧",        content_type=ContentType.FIXED,
        description="Configuration options and settings"
    ),
    "Contributing": TypedHeader(
        name="Contributing",
        emoji="👥",        content_type=ContentType.FIXED,
        description="Contribution guidelines"
    ),
    "Credits": TypedHeader(
        name="Credits",
        emoji="🏅",        content_type=ContentType.FIXED,
        description="Contributors and acknowledgments"
    ),
    "Customization": TypedHeader(
        name="Customization",
        emoji="🎛️",        content_type=ContentType.FIXED,
        description="Customization options"
    ),
    "Files": TypedHeader(
        name="Files",
        emoji="📄",        content_type=ContentType.FIXED,
        description="File listings and descriptions"
    ),
    "Guides": TypedHeader(
        name="Guides",
        emoji="🗺️",        content_type=ContentType.FIXED,
        description="Step-by-step guides and tutorials"
    ),
    "Installation": TypedHeader(
        name="Installation",
        emoji="📥",        content_type=ContentType.FIXED,
        description="Installation instructions"
    ),
    "Introduction": TypedHeader(
        name="Introduction",
        emoji="📢",        content_type=ContentType.FIXED,
        description="Introductory content"
    ),
    "License": TypedHeader(
        name="License",
        emoji="📜",        content_type=ContentType.FIXED,
        description="License information"
    ),
    "Material": TypedHeader(
        name="Material",
        emoji="📦",        content_type=ContentType.FIXED,
        description="Materials and resources"
    ),
    "Notes": TypedHeader(
        name="Notes",
        emoji="📓",        content_type=ContentType.FIXED,
        description="Additional notes and remarks"
    ),
    "Overview": TypedHeader(
        name="Overview",
        emoji="🔭",        content_type=ContentType.FIXED,
        description="High-level overview"
    ),
    "References": TypedHeader(
        name="References",
        emoji="📚",        content_type=ContentType.FIXED,
        description="External references and links"
    ),
    "Requirements": TypedHeader(
        name="Requirements",
        emoji="📋",        content_type=ContentType.FIXED,
        description="Prerequisites and requirements"
    ),
    "See Also": TypedHeader(
        name="See Also",
        emoji="🔗",        content_type=ContentType.FIXED,
        description="Related topics and cross-references"
    ),
    "Skills": TypedHeader(
        name="Skills",
        emoji="🎯",
        content_type=ContentType.FIXED,
        description="Agent skills and capabilities",
        shortcode_override=":dart:"
    ),
    "Software": TypedHeader(
        name="Software",
        emoji="⚙️",        content_type=ContentType.FIXED,
        description="Software dependencies"
    ),
    "Sources": TypedHeader(
        name="Sources",
        emoji="📰",        content_type=ContentType.FIXED,
        description="Source materials and citations"
    ),
    "Step": TypedHeader(
        name="Step",
        emoji="🧭",        content_type=ContentType.VARIABLE,
        description="Individual step in guide/chapter"
    ),
    "Structure": TypedHeader(
        name="Structure",
        emoji="🏗️",        content_type=ContentType.FIXED,
        description="Structural information"
    ),
    "Submodule": TypedHeader(
        name="Submodule",
        emoji="🗃️",        content_type=ContentType.FIXED,
        description="Git submodule information"
    ),
    "Table Of Contents": TypedHeader(
        name="Table Of Contents",
        emoji="📖",
        content_type=ContentType.FIXED,
        description="Document navigation section",
        shortcode_override=":book:"
    ),
    "Technologies": TypedHeader(
        name="Technologies",
        emoji="📐",        content_type=ContentType.FIXED,
        description="Technologies used"
    ),
    "Terminology": TypedHeader(
        name="Terminology",
        emoji="🔍",        content_type=ContentType.FIXED,
        description="Terms and definitions"
    ),
    "To-Do List": TypedHeader(
        name="To-Do List",
        emoji="📝",        content_type=ContentType.FIXED,
        description="Planned tasks and future work"
    ),
    "Tools": TypedHeader(
        name="Tools",
        emoji="🧰",        content_type=ContentType.FIXED,
        description="Tools and utilities"
    ),
    "Usage": TypedHeader(
        name="Usage",
        emoji="⌨️",        content_type=ContentType.FIXED,
        description="Usage instructions and examples"
    ),
    "Warnings": TypedHeader(
        name="Warnings",
        emoji="⚠️",        content_type=ContentType.FIXED,
        description="Important warnings and cautions"
    ),
}


# Emoji to shortcode mapping for chimera-lab headers

# Shortcode to emoji mapping (reverse)

# Emoji pattern for stripping emojis from headers
# Includes variation selectors (U+FE00-U+FE0F) to handle emoji presentation
# Includes Miscellaneous Technical (U+2300-U+23FF) for keyboard emoji ⌨
EMOJI_PATTERN = re.compile(r'[\U0001F300-\U0001F9FF\u2300-\u23FF\u2600-\u26FF\u2700-\u27BF\uFE00-\uFE0F]+')

# Shortcode pattern for recognizing GitHub emoji shortcodes
SHORTCODE_PATTERN = re.compile(r':[a-z_]+:')


def strip_emoji(text: str) -> str:
    """Remove emoji characters and shortcodes from text using emoji library.
    
    Args:
        text: Text potentially containing emojis or shortcodes
        
    Returns:
        Text with emojis and shortcodes removed and whitespace stripped
        
    Example:
        >>> strip_emoji("🔭 Overview")
        'Overview'
        >>> strip_emoji(":telescope: Overview")
        'Overview'
        >>> strip_emoji("Overview")
        'Overview'
    """
    # First, remove shortcodes
    text = SHORTCODE_PATTERN.sub('', text)
    # Then, remove any remaining native emojis using emoji library
    text = emoji.replace_emoji(text, replace='')
    return text.strip()


def get_typed_header(name: str) -> Optional[TypedHeader]:
    """Get typed header by name (case-insensitive).
    
    Args:
        name: Header name to lookup (with or without emoji)
        
    Returns:
        TypedHeader if found, None otherwise
        
    Example:
        >>> header = get_typed_header("Overview")
        >>> header.emoji
        '🔭'
        >>> header = get_typed_header("🔭 Overview")
        >>> header.name
        'Overview'
    """
    clean_name = strip_emoji(name).strip()
    
    # Direct lookup
    if clean_name in TYPED_HEADERS:
        return TYPED_HEADERS[clean_name]
    
    # Case-insensitive lookup
    for key, header in TYPED_HEADERS.items():
        if key.lower() == clean_name.lower():
            return header
    
    return None


def is_typed_header(text: str) -> bool:
    """Check if text matches a typed header name.
    
    Args:
        text: Header text to check (with or without emoji)
        
    Returns:
        True if text matches a typed header name
        
    Example:
        >>> is_typed_header("Overview")
        True
        >>> is_typed_header("🔭 Overview")
        True
        >>> is_typed_header("Random Header")
        False
    """
    return get_typed_header(text) is not None


def match_variable_header(text: str) -> Optional[TypedHeader]:
    """Match variable-content header (e.g., "Step: Configure", "Guide: Setup").
    
    Args:
        text: Header text to match
        
    Returns:
        TypedHeader if matches variable pattern, None otherwise
        
    Example:
        >>> header = match_variable_header("Step: Configure Database")
        >>> header.name
        'Step'
        >>> match_variable_header("Step")
        None
    """
    clean_text = strip_emoji(text).strip()
    
    # Check for variable headers (contain colon separator)
    if ':' not in clean_text:
        return None
    
    # Extract prefix before colon
    prefix = clean_text.split(':', 1)[0].strip()
    
    # Check if prefix matches a variable-type header
    for key, header in TYPED_HEADERS.items():
        if header.content_type == ContentType.VARIABLE:
            if key.lower() == prefix.lower():
                return header
    
    return None


def get_all_headers() -> Dict[str, TypedHeader]:
    """Get all typed headers in the registry.
    
    Returns:
        Dictionary of header name to TypedHeader
    """
    return TYPED_HEADERS.copy()


def get_headers_by_type(content_type: ContentType) -> Dict[str, TypedHeader]:
    """Get headers filtered by content type.
    
    Args:
        content_type: ContentType.FIXED or ContentType.VARIABLE
        
    Returns:
        Dictionary of matching headers
        
    Example:
        >>> variable_headers = get_headers_by_type(ContentType.VARIABLE)
        >>> list(variable_headers.keys())
        ['Chapter', 'Guide', 'Step']
    """
    return {
        name: header
        for name, header in TYPED_HEADERS.items()
        if header.content_type == content_type
    }
