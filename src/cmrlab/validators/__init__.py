"""Validation utilities for documentation and metadata.

This package contains validators for checking documentation quality,
template compliance, metadata correctness, and link integrity.
"""

from cmrlab.validators.base import BaseValidator
from cmrlab.validators.links import LinkValidator
from cmrlab.validators.headers import HeaderValidator
from cmrlab.validators.toc import TOCValidator
from cmrlab.validators.markdown import MarkdownValidator
from cmrlab.validators.template_files import TemplateFileValidator
from cmrlab.validators.submodules import SubmodulesValidator

try:
    from cmrlab.validators.metadata import MetadataValidator
except ImportError:
    MetadataValidator = None

__all__ = [
    "BaseValidator",
    "LinkValidator",
    "HeaderValidator",
    "TOCValidator",
    "MarkdownValidator",
    "TemplateFileValidator",
    "MetadataValidator",
    "SubmodulesValidator",
]
