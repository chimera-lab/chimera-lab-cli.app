"""Documentation fixers for auto-correction of markdown issues.

Architecture (v0.4.0+):
- MarkdownLintFixer: BASE formatting fixes (pymarkdownlnt - 17 auto-fixable rules)
- HeaderFixer: Adds emoji prefixes to headers (chimera-lab convention)
- LinkFixer: Link correction (chimera-lab convention)
- MarkdownFixer: Legacy markdown formatting (mdformat)
- TOCFixer: Auto-generates Table of Contents
- SubmodulesFixer: Manages submodule sections (chimera-lab convention)

pymarkdownlnt provides foundation, chimera-lab fixers add specifics.
"""

from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.utils.fixers.emoji_format import EmojiFormatFixer
from cmrlab.utils.fixers.header_emoji_rules import HeaderEmojiRulesFixer
from cmrlab.utils.fixers.headers import HeaderFixer
from cmrlab.utils.fixers.links import LinkFixer
from cmrlab.utils.fixers.markdown import MarkdownFixer
from cmrlab.utils.fixers.markdown_lint import MarkdownLintFixer
from cmrlab.utils.fixers.submodules import SubmodulesFixer
from cmrlab.utils.fixers.toc import TOCFixer
from cmrlab.utils.fixers.orchestrator import (
    DocsFixerOrchestrator,
    FixerResult,
    FixerSummary,
)

__all__ = [
    "BaseFixer",
    "EmojiFormatFixer",
    "HeaderEmojiRulesFixer",
    "HeaderFixer",
    "LinkFixer",
    "MarkdownFixer",
    "MarkdownLintFixer",
    "SubmodulesFixer",
    "TOCFixer",
    "DocsFixerOrchestrator",
    "FixerResult",
    "FixerSummary",
]
