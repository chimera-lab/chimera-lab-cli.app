"""Template file compliance validation.

Validates that repository structure complies with template requirements,
including required sections, submodules configuration, and file structure.
"""

from pathlib import Path
from typing import List, Dict, Optional
import json

from cmrlab.validators.base import BaseValidator, ValidationIssue


class TemplateFileValidator(BaseValidator):
    """Validates repository structure and template file compliance."""

    def validate(self) -> List[ValidationIssue]:
        """
        Validate template file compliance.

        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []

        issues = []

        # Check .chimera-lab directory structure
        issues.extend(self._check_chimera_lab_structure())

        # Check required files exist
        if self.config.validation_rules.template_files.check_required_files:
            issues.extend(self._check_required_files())

        # Check submodules section if template uses submodules
        if (
            self.config.validation_rules.submodules.require_submodules_section
            and not self.config.validation_rules.submodules.auto_generate_section
        ):
            issues.extend(self._check_submodules_section())

        return issues

    def _check_chimera_lab_structure(self) -> List[ValidationIssue]:
        """
        Check .chimera-lab directory exists and has required files.

        Returns:
            List of validation issues
        """
        issues = []
        chimera_lab = self.repo_path / ".chimera-lab"

        if not chimera_lab.exists():
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    check_type="template.missing_chimera_lab",
                    file_path=".chimera-lab",
                    line_number=None,
                    message=".chimera-lab directory not found",
                    fixable=False,
                )
            )
            return issues

        # Check meta.json
        meta_file = chimera_lab / "meta.json"
        if not meta_file.exists():
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    check_type="template.missing_meta",
                    file_path=".chimera-lab/meta.json",
                    line_number=None,
                    message=".chimera-lab/meta.json not found",
                    fixable=False,
                )
            )
        else:
            # Validate meta.json is valid JSON
            try:
                meta_file.read_text()
            except json.JSONDecodeError as e:
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="template.invalid_meta_json",
                        file_path=".chimera-lab/meta.json",
                        line_number=None,
                        message=f"Invalid JSON in meta.json: {e}",
                        fixable=False,
                    )
                )

        # Check settings.json if required
        if (
            self.config.validation_rules.template_files.require_settings
        ):
            settings_file = chimera_lab / "settings.json"
            if not settings_file.exists():
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="template.missing_settings",
                        file_path=".chimera-lab/settings.json",
                        line_number=None,
                        message=(
                            ".chimera-lab/settings.json not found "
                            "(required by template)"
                        ),
                        fixable=False,
                    )
                )

        return issues

    def _check_required_files(self) -> List[ValidationIssue]:
        """
        Check that all required files exist.

        Returns:
            List of validation issues
        """
        issues = []
        required = (
            self.config.validation_rules.template_files.required_files
        )

        for file_path in required:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="template.missing_file",
                        file_path=file_path,
                        line_number=None,
                        message=(
                            f"Required file not found: {file_path}"
                        ),
                        fixable=False,
                    )
                )

        return issues

    def _check_submodules_section(self) -> List[ValidationIssue]:
        """
        Check README has submodules section if using submodules.

        Returns:
            List of validation issues
        """
        issues = []

        # Check if .gitmodules exists (indicates submodules)
        gitmodules = self.repo_path / ".gitmodules"
        if not gitmodules.exists():
            return issues  # No submodules, nothing to check

        # Check README.md has submodules section
        readme = self.repo_path / "README.md"
        if not readme.exists():
            return issues

        try:
            content = readme.read_text(encoding="utf-8")
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="template.readme_read_error",
                    file_path="README.md",
                    line_number=None,
                    message=f"Failed to read README.md: {e}",
                    fixable=False,
                )
            )
            return issues

        # Check for submodules section
        submodules_pattern = r"(?i)##.*submodule"
        import re

        if not re.search(submodules_pattern, content):
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    check_type="template.missing_submodules_section",
                    file_path="README.md",
                    line_number=None,
                    message=(
                        "README.md missing submodules section "
                        "(.gitmodules detected)"
                    ),
                    fixable=False,
                )
            )

        return issues

    def is_enabled(self) -> bool:
        """Check if template file validation is enabled."""
        return (
            self.config.validation_rules.template_files.enabled
            or self.config.validation_rules.submodules.enabled
        )
