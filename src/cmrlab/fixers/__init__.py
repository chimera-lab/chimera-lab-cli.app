"""Markdown fixers for automated corrections.

This module provides fixers that automatically correct common markdown issues
detected by validators, using AST-based manipulation for reliability.
"""

from cmrlab.fixers.markdown_fixer import MarkdownFixer

__all__ = ["MarkdownFixer"]
