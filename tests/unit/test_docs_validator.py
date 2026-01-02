"""Tests for DocsValidator orchestration."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.types.validation import ValidationIssue


@pytest.fixture
def repo_path(tmp_path: Path) -> Path:
    # create empty repo dir
    return tmp_path


def _issue(severity: str = "ERROR", check: str = "x", file_path: str = "f") -> ValidationIssue:
    return ValidationIssue(
        severity=severity,
        check_type=check,
        file_path=file_path,
        line_number=None,
        message="msg",
        fixable=False,
    )


class TestInit:
    def test_missing_repo_raises(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError):
            DocsValidator(tmp_path / "absent")


class TestValidateAll:
    def test_runs_enabled_validators_and_caches(self, repo_path: Path) -> None:
        validator_a = MagicMock()
        validator_a.is_enabled.return_value = True
        validator_a.validate.return_value = [_issue("ERROR", "a", "file1")]
        validator_b = MagicMock()
        validator_b.is_enabled.return_value = False
        validator_b.validate.return_value = [_issue("WARNING", "b", "file2")]

        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[validator_a, validator_b]):
                dv = DocsValidator(repo_path)
                issues1 = dv.validate_all()
                issues2 = dv.validate_all()  # should use cache

        assert issues1 == issues2
        validator_a.validate.assert_called_once()
        validator_b.validate.assert_not_called()
        # timings should have total and validator class name keys
        assert "MagicMock" in dv.timings
        assert "total" in dv.timings

    def test_validator_exception_reports_issue(self, repo_path: Path) -> None:
        bad = MagicMock()
        bad.is_enabled.return_value = True
        bad.validate.side_effect = RuntimeError("boom")

        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[bad]):
                dv = DocsValidator(repo_path)
                issues = dv.validate_all()

        assert len(issues) == 1
        assert issues[0].check_type == "validator.execution_error"
        assert issues[0].severity == "ERROR"


class TestGrouping:
    def test_validate_by_type_groups(self, repo_path: Path) -> None:
        v1 = MagicMock()
        v1.is_enabled.return_value = True
        v1.validate.return_value = [_issue("ERROR", "type1", "f1"), _issue("WARNING", "type1", "f2")]
        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[v1]):
                dv = DocsValidator(repo_path)
                grouped = dv.validate_by_type()
        assert set(grouped.keys()) == {"type1"}
        assert len(grouped["type1"]) == 2

    def test_validate_by_file_groups(self, repo_path: Path) -> None:
        v1 = MagicMock()
        v1.is_enabled.return_value = True
        v1.validate.return_value = [_issue("ERROR", "t", "f1"), _issue("WARNING", "t", "f2"), _issue("INFO", "t", "f1")]
        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[v1]):
                dv = DocsValidator(repo_path)
                grouped = dv.validate_by_file()
        assert set(grouped.keys()) == {"f1", "f2"}
        assert len(grouped["f1"]) == 2

    def test_validate_by_severity_groups(self, repo_path: Path) -> None:
        v1 = MagicMock()
        v1.is_enabled.return_value = True
        v1.validate.return_value = [_issue("ERROR", "t", "f"), _issue("WARNING", "t", "f"), _issue("INFO", "t", "f")]
        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[v1]):
                dv = DocsValidator(repo_path)
                grouped = dv.validate_by_severity()
        assert set(grouped.keys()) == {"ERROR", "WARNING", "INFO"}


class TestSummaryAndFlags:
    def test_get_summary_counts(self, repo_path: Path) -> None:
        v1 = MagicMock()
        v1.is_enabled.return_value = True
        v1.validate.return_value = [
            _issue("ERROR", "t1", "f1"),
            _issue("WARNING", "t2", "f2"),
            _issue("INFO", "t3", "f1"),
        ]
        cfg = MagicMock()
        cfg.template_name = "tpl-name"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[v1]):
                dv = DocsValidator(repo_path)
                summary = dv.get_summary()
        assert summary["total"] == 3
        assert summary["errors"] == 1
        assert summary["warnings"] == 1
        assert summary["infos"] == 1
        assert summary["files_with_issues"] == 2
        assert summary["check_types"] == 3
        assert summary["template"] == "tpl-name"

    def test_has_error_warning_flags(self, repo_path: Path) -> None:
        v1 = MagicMock()
        v1.is_enabled.return_value = True
        v1.validate.return_value = [_issue("ERROR", "t", "f"), _issue("WARNING", "t", "f")]
        cfg = MagicMock()
        cfg.template_name = "tpl"
        with patch("cmrlab.validators.docs_validator.TemplateConfig", return_value=cfg):
            with patch.object(DocsValidator, "_initialize_validators", return_value=[v1]):
                dv = DocsValidator(repo_path)
                assert dv.has_errors() is True
                assert dv.has_warnings() is True
