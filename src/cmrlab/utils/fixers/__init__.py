"""Documentation fixers for auto-correction of markdown issues."""

from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.utils.fixers.headers import HeaderFixer
from cmrlab.utils.fixers.links import LinkFixer
from cmrlab.utils.fixers.markdown import MarkdownFixer
from cmrlab.utils.fixers.submodules import SubmodulesFixer
from cmrlab.utils.fixers.toc import TOCFixer
from cmrlab.utils.fixers.orchestrator import (
    DocsFixerOrchestrator,
    FixerResult,
    FixerSummary,
)

__all__ = [
    "BaseFixer",
    "HeaderFixer",
    "LinkFixer",
    "MarkdownFixer",
    "SubmodulesFixer",
    "TOCFixer",
    "DocsFixerOrchestrator",
    "FixerResult",
    "FixerSummary",
]
