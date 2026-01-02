"""Tests for TemplateFileValidator."""

from pathlib import Path
from unittest.mock import MagicMock, patch
import json

import pytest

from cmrlab.validators.template_files import TemplateFileValidator


@pytest.fixture
def config():
    cfg = MagicMock()
    cfg.validation_rules = MagicMock()
    # template_files rules
    tf = MagicMock()
    tf.enabled = True
    tf.check_required_files = True
    tf.required_files = []
    tf.require_settings = False
    cfg.validation_rules.template_files = tf
    # submodules rules
    sm = MagicMock()
    sm.enabled = False
    sm.require_submodules_section = False
    sm.auto_generate_section = True
    cfg.validation_rules.submodules = sm
    return cfg


@pytest.fixture
def repo_path(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    return TemplateFileValidator(repo_path=repo_path, config=config)


class TestIsEnabled:
    def test_enabled_when_template_enabled(self, validator):
        assert validator.is_enabled() is True

    def test_enabled_when_submodules_enabled(self, config, repo_path):
        config.validation_rules.template_files.enabled = False
        config.validation_rules.submodules.enabled = True
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        assert v.is_enabled() is True

    def test_disabled_both_off(self, config, repo_path):
        config.validation_rules.template_files.enabled = False
        config.validation_rules.submodules.enabled = False
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        assert v.is_enabled() is False


class TestChimeraLabStructure:
    def test_missing_chimera_dir_warns(self, validator):
        issues = validator.validate()
        assert any(i.check_type == "template.missing_chimera_lab" for i in issues)

    def test_missing_meta_warns(self, validator, repo_path):
        chimera = repo_path / ".chimera-lab"
        chimera.mkdir()
        issues = validator.validate()
        assert any(i.check_type == "template.missing_meta" for i in issues)

    def test_settings_required_warns_when_missing(self, config, repo_path):
        config.validation_rules.template_files.require_settings = True
        chimera = repo_path / ".chimera-lab"
        chimera.mkdir()
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        assert any(i.check_type == "template.missing_settings" for i in issues)

    def test_meta_json_decode_error(self, validator, repo_path):
        chimera = repo_path / ".chimera-lab"
        chimera.mkdir()
        meta = chimera / "meta.json"
        meta.write_text("{}")
        with patch.object(Path, "read_text", side_effect=json.JSONDecodeError("bad", "x", 1)):
            issues = validator.validate()
        assert any(i.check_type == "template.invalid_meta_json" for i in issues)


class TestRequiredFiles:
    def test_missing_required_file_warns(self, config, repo_path):
        config.validation_rules.template_files.required_files = ["docs/README.md", "setup.cfg"]
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        missing = [i for i in issues if i.check_type == "template.missing_file"]
        assert len(missing) == 2

    def test_required_file_present_no_issue(self, config, repo_path):
        config.validation_rules.template_files.required_files = ["present.txt"]
        (repo_path / "present.txt").write_text("ok")
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        assert not any(i.check_type == "template.missing_file" for i in issues)


class TestSubmodulesSection:
    def test_gitmodules_absent_skips(self, config, repo_path):
        config.validation_rules.submodules.require_submodules_section = True
        config.validation_rules.submodules.auto_generate_section = False
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        # .gitmodules missing -> no submodule issues
        assert not any(i.check_type == "template.missing_submodules_section" for i in issues)

    def test_missing_submodules_section_warns(self, config, repo_path):
        config.validation_rules.submodules.require_submodules_section = True
        config.validation_rules.submodules.auto_generate_section = False
        (repo_path / ".gitmodules").write_text("[submodule \"x\"]\npath = x")
        (repo_path / "README.md").write_text("No submodules heading here")
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        assert any(i.check_type == "template.missing_submodules_section" for i in issues)

    def test_readme_read_error_reports(self, config, repo_path):
        config.validation_rules.submodules.require_submodules_section = True
        config.validation_rules.submodules.auto_generate_section = False
        (repo_path / ".gitmodules").write_text("[submodule \"x\"]\npath = x")
        readme = repo_path / "README.md"
        readme.write_text("content")
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        with patch.object(Path, "read_text", side_effect=OSError("boom")):
            issues = v.validate()
        assert any(i.check_type == "template.readme_read_error" for i in issues)

    def test_has_submodules_heading_no_issue(self, config, repo_path):
        config.validation_rules.submodules.require_submodules_section = True
        config.validation_rules.submodules.auto_generate_section = False
        (repo_path / ".gitmodules").write_text("[submodule \"x\"]\npath = x")
        (repo_path / "README.md").write_text("## Submodules\n")
        v = TemplateFileValidator(repo_path=repo_path, config=config)
        issues = v.validate()
        assert not any(i.check_type == "template.missing_submodules_section" for i in issues)
