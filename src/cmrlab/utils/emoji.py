"""Utility functions for emoji handling in CLI output.

This module provides functions to work with emojis using shortcode format
(e.g., :check_mark:) instead of native emoji characters (e.g., ✓).
The CLI uses the `emoji` library to safely convert between formats.

Centralized emoji mappings for the entire codebase. All validators, fixers,
and commands should import from here instead of maintaining separate dictionaries.
"""

import emoji
from typing import Dict, Optional


# GitHub-compatible emoji overrides (when library shortcode differs)
# Only include emojis where GitHub naming differs from Unicode CLDR names
GITHUB_EMOJI_OVERRIDES: Dict[str, str] = {
    "🎯": ":dart:",  # Library returns :bullseye:, GitHub uses :dart:
    # Add more overrides here only when needed
}


def emoji_to_shortcode(emoji_char: str) -> Optional[str]:
    """Convert native emoji character to GitHub-compatible shortcode format.
    
    Uses emoji library for conversion with GitHub-specific overrides.
    This is the centralized function used by all validators and fixers.
    
    Args:
        emoji_char: Native emoji character (e.g., ✓, 📚, 🎉, 🎯)
        
    Returns:
        GitHub-compatible shortcode format (e.g., :check_mark:, :dart:) or None
        
    Example:
        >>> emoji_to_shortcode("📚")
        ':books:'
        >>> emoji_to_shortcode("🎯")  # Returns :dart: not :bullseye:
        ':dart:'
    """
    # Check for GitHub override first
    if emoji_char in GITHUB_EMOJI_OVERRIDES:
        return GITHUB_EMOJI_OVERRIDES[emoji_char]
    
    # Use library for all other emojis
    try:
        return emoji.demojize(emoji_char)
    except Exception:
        return None


def shortcode_to_emoji(shortcode: str) -> Optional[str]:
    """Convert shortcode to native emoji character.
    
    Args:
        shortcode: Emoji shortcode (e.g., :check_mark:, :books:)
        
    Returns:
        Native emoji character or None if not found
        
    Example:
        >>> shortcode_to_emoji(":check_mark:")
        "✓"
        >>> shortcode_to_emoji(":books:")
        "📚"
    """
    try:
        result = emoji.emojize(shortcode)
        # Check if it actually converted (emojize returns the original string if not found)
        if result != shortcode:
            return result
        return None
    except Exception:
        return None


def normalize_text_to_shortcodes(text: str) -> str:
    """Convert all native emojis in text to GitHub-compatible shortcode format.
    
    Applies GitHub overrides to specific emojis, then uses emoji.demojize()
    for standard conversion.
    
    Args:
        text: Text containing native emojis
        
    Returns:
        Text with emojis converted to GitHub-compatible shortcodes
        
    Example:
        >>> normalize_text_to_shortcodes("📖 Book")
        ":open_book: Book"
        >>> normalize_text_to_shortcodes("🎯 Skills")
        ":dart: Skills"
    """
    try:
        # Apply GitHub overrides first
        result = text
        for emoji_char, shortcode in GITHUB_EMOJI_OVERRIDES.items():
            if emoji_char in result:
                result = result.replace(emoji_char, shortcode)
        
        # Use library for remaining emojis
        return emoji.demojize(result)
    except Exception:
        # If conversion fails, return original text
        return text


def normalize_shortcodes_to_emoji(text: str) -> str:
    """Convert emoji shortcodes in text to native emoji characters.
    
    Args:
        text: Text containing emoji shortcodes (e.g., :check_mark:)
        
    Returns:
        Text with shortcodes converted to native emojis
        
    Example:
        >>> normalize_shortcodes_to_emoji(":check_mark: Success")
        "✓ Success"
    """
    try:
        # emojize converts shortcodes to emojis
        return emoji.emojize(text)
    except Exception:
        return text
