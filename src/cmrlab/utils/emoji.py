"""Utility functions for emoji handling in CLI output.

This module provides functions to work with emojis using shortcode format
(e.g., :check_mark:) instead of native emoji characters (e.g., ✓).
The CLI uses the `emoji` library to safely convert between formats.
"""

import emoji
from typing import Optional


def emoji_to_shortcode(emoji_char: str) -> Optional[str]:
    """Convert native emoji character to shortcode format.
    
    Args:
        emoji_char: Native emoji character (e.g., ✓, 📚, 🎉)
        
    Returns:
        Shortcode format (e.g., :check_mark:) or None if not found
        
    Example:
        >>> emoji_to_shortcode("✓")
        ':check_mark:'
        >>> emoji_to_shortcode("📚")
        ':books:'
    """
    try:
        data = emoji.emoji_list(emoji_char)
        if data:
            return data[0]['emoji_name']
        return None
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
    """Convert all native emojis in text to shortcode format.
    
    Scans text for native emoji characters and converts them to shortcode
    format. If conversion fails for any emoji, it's left unchanged.
    
    Args:
        text: Text containing native emojis
        
    Returns:
        Text with emojis converted to shortcodes
        
    Example:
        >>> normalize_text_to_shortcodes("✓ Success")
        ":check_mark: Success"
    """
    try:
        # Get list of all emojis in the text
        emoji_data = emoji.emoji_list(text)
        
        if not emoji_data:
            return text
        
        # Replace emojis from end to start to preserve indices
        result = text
        for item in reversed(emoji_data):
            native_emoji = item['emoji']
            shortcode = item['emoji_name']
            result = result.replace(native_emoji, shortcode, 1)
        
        return result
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
