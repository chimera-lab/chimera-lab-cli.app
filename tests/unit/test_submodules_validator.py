"""Tests for SubmodulesValidator."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cmrlab.validators.submodules import SubmodulesValidator
from cmrlab.utils.submodules import SubmodulesSectionBuilder


@pytest.fixture
def config():
    cfg = MagicMock()
    cfg.validation_rules = MagicMock()
    cfg.validation_rules.submodules = MagicMock()
    cfg.validation_rules.submodules.enabled = True
    cfg.validation_rules.submodules.auto_generate_section = True
    cfg.validation_rules.submodules.heading_level = 2
    cfg.validation_rules.submodules.skip_template_submodules = True
    return cfg


@pytest.fixture
def repo_path(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    return SubmodulesValidator(config=config, repo_path=repo_path)


class TestIsEnabled:
    def test_disabled_returns_false(self, config, repo_path):
        config.validation_rules.submodules.enabled = False
        v = SubmodulesValidator(config=config, repo_path=repo_path)
        assert v.is_enabled() is False

    def test_auto_generate_required(self, config, repo_path):
        config.validation_rules.submodules.auto_generate_section = False
        v = SubmodulesValidator(config=config, repo_path=repo_path)
        assert v.is_enabled() is False


class TestValidate:
    def test_disabled_validator_returns_empty(self, config, repo_path):
        config.validation_rules.submodules.enabled = False
        v = SubmodulesValidator(config=config, repo_path=repo_path)
        assert v.validate() == []

    def test_no_submodules_returns_empty(self, validator):
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value=None):
            issues = validator.validate()
        assert issues == []

    def test_missing_readme_reports_error(self, validator, repo_path):
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value="expected"):
            issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].check_type == "submodules.missing_readme"
        assert issues[0].severity == "ERROR"

    def test_read_error_reports_error(self, validator, repo_path):
        readme = repo_path / "README.md"
        readme.touch()
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value="expected"):
            with patch.object(Path, "read_text", side_effect=OSError("boom")):
                issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].check_type == "submodules.read_error"

    def test_missing_section_reports_fixable_error(self, validator, repo_path):
        readme = repo_path / "README.md"
        readme.write_text("no submodules yet")
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value="expected"):
            with patch.object(SubmodulesSectionBuilder, "extract_existing_section", return_value=None):
                issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].check_type == "submodules.missing_section"
        assert issues[0].fixable is True

    def test_outdated_section_warns(self, validator, repo_path):
        readme = repo_path / "README.md"
        readme.write_text("existing section")
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value="expected"):
            with patch.object(SubmodulesSectionBuilder, "extract_existing_section", return_value="old"):
                issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].check_type == "submodules.outdated"
        assert issues[0].severity == "WARNING"

    def test_matching_section_is_clean(self, validator, repo_path):
        readme = repo_path / "README.md"
        readme.write_text("existing section")
        with patch.object(SubmodulesSectionBuilder, "build_section", return_value="expected"):
            with patch.object(SubmodulesSectionBuilder, "extract_existing_section", return_value="expected"):
                issues = validator.validate()
        assert issues == []
