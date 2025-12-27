"""Validation of generated submodules section for topic templates."""

from __future__ import annotations

from pathlib import Path
from typing import List

from cmrlab.validators.base import BaseValidator, ValidationIssue
from cmrlab.utils.submodules import SubmodulesSectionBuilder


class SubmodulesValidator(BaseValidator):
    """Validates that README has the expected submodules section."""

    def validate(self) -> List[ValidationIssue]:
        if not self.is_enabled():
            return []

        builder = SubmodulesSectionBuilder(
            self.repo_path,
            heading_level=self.config.validation_rules.submodules.heading_level,
            skip_template_submodules=self.config.validation_rules.submodules.skip_template_submodules,
        )

        expected_section = builder.build_section()
        # If there are no submodules, nothing to validate
        if expected_section is None:
            return []

        readme = self.repo_path / "README.md"
        if not readme.exists():
            return [
                ValidationIssue(
                    severity="ERROR",
                    check_type="submodules.missing_readme",
                    file_path="README.md",
                    line_number=None,
                    message="README.md not found while validating submodules section",
                    fixable=False,
                )
            ]

        try:
            content = readme.read_text(encoding="utf-8")
        except Exception as exc:
            return [
                ValidationIssue(
                    severity="ERROR",
                    check_type="submodules.read_error",
                    file_path="README.md",
                    line_number=None,
                    message=f"Failed to read README.md: {exc}",
                    fixable=False,
                )
            ]

        existing_section = builder.extract_existing_section(content)

        if existing_section is None:
            return [
                ValidationIssue(
                    severity="ERROR",
                    check_type="submodules.missing_section",
                    file_path="README.md",
                    line_number=None,
                    message="Submodules section is missing (required for topic templates)",
                    fixable=True,
                )
            ]

        if existing_section.strip() != expected_section.strip():
            return [
                ValidationIssue(
                    severity="WARNING",
                    check_type="submodules.outdated",
                    file_path="README.md",
                    line_number=None,
                    message="Submodules section is out of date with .gitmodules",
                    fixable=True,
                )
            ]

        return []

    def is_enabled(self) -> bool:
        rules = self.config.validation_rules.submodules
        return rules.enabled and rules.auto_generate_section
