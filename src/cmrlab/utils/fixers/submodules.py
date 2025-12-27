"""Auto-generation of README submodules section for topic templates."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from cmrlab.utils.submodules import SubmodulesSectionBuilder
from cmrlab.utils.fixers.base import BaseFixer


class SubmodulesFixer(BaseFixer):
    """Ensures README has an up-to-date submodules section."""

    def fix(self, content: str) -> Tuple[str, int]:
        rules = self.config.validation_rules.submodules
        if not self.is_enabled():
            return content, 0

        builder = SubmodulesSectionBuilder(
            self.repo_path,
            heading_level=rules.heading_level,
            skip_template_submodules=rules.skip_template_submodules,
        )

        new_section = builder.build_section()
        if new_section is None:
            return content, 0

        updated = builder.replace_section(content, new_section)
        if updated != content:
            return updated, 1

        return content, 0

    def is_enabled(self) -> bool:
        rules = self.config.validation_rules.submodules
        return rules.enabled and rules.auto_generate_section
