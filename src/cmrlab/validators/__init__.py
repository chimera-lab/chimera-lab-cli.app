"""Validation utilities for documentation and metadata.

This package contains validators for checking documentation quality,
template compliance, metadata correctness, and markdown formatting.

Architecture (v0.4.0+):
- MarkdownLintValidator: Base markdown linting using pymarkdownlnt (47 rules)
- LinkValidator: Chimera-lab specific link validation (file paths, external, emoji types)
- HeaderValidator: Chimera-lab specific header validation (hierarchy, structure)
- TOCValidator: Chimera-lab specific TOC validation (completeness, links)
- EmojiPrefixValidator: Consolidated emoji validation
- TemplateFileValidator: Template file compliance
- SubmodulesValidator: Submodule conventions
"""

from cmrlab.validators.base import BaseValidator
from cmrlab.validators.markdown_lint import MarkdownLintValidator
from cmrlab.validators.links import LinkValidator
from cmrlab.validators.headers import HeaderValidator
from cmrlab.validators.toc import TOCValidator
from cmrlab.validators.emoji_prefix import EmojiPrefixValidator
from cmrlab.validators.template_files import TemplateFileValidator
from cmrlab.validators.submodules import SubmodulesValidator

try:
    from cmrlab.validators.metadata import MetadataValidator
except ImportError:
    MetadataValidator = None

__all__ = [
    "BaseValidator",
    "MarkdownLintValidator",
    "LinkValidator",
    "HeaderValidator",
    "TOCValidator",
    "MarkdownValidator",
    "EmojiPrefixValidator",
    "TemplateFileValidator",
    "MetadataValidator",
    "SubmodulesValidator",
]
