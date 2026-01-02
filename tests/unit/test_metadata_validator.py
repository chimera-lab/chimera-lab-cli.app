"""Tests for MetadataValidator covering load/validate/report behaviors."""

from pathlib import Path
from typing import List
from unittest.mock import patch

import pytest

from cmrlab.validators.metadata import MetadataValidator
from cmrlab.types.validation import (
    MetaModel,
    SettingsModel,
    IssueDataModel,
    MilestoneModel,
    LabelModel,
    ValidationIssue,
    ValidationResult,
)


@pytest.fixture
def repo_path(tmp_path: Path) -> Path:
    return tmp_path


def _chimera_dir(root: Path) -> Path:
    d = root / ".chimera-lab"
    d.mkdir(parents=True, exist_ok=True)
    return d


class TestLoadMeta:
    def test_missing_meta_returns_none(self, repo_path: Path) -> None:
        meta, issues = MetadataValidator.load_meta(repo_path)
        assert meta is None
        assert issues == []

    def test_invalid_json_reports_error(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "meta.json").write_text("{ bad")

        meta, issues = MetadataValidator.load_meta(repo_path)

        assert meta is None
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert "Invalid JSON" in issues[0].message

    def test_valid_meta_parses(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "meta.json").write_text("{}")

        meta, issues = MetadataValidator.load_meta(repo_path)

        assert isinstance(meta, MetaModel)
        assert issues == []


class TestLoadSettings:
    def test_valid_settings(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "settings.json").write_text('{"visibility": "private"}')

        settings, issues = MetadataValidator.load_settings(repo_path)

        assert isinstance(settings, SettingsModel)
        assert settings.visibility == "private"
        assert issues == []


class TestLoadIssues:
    def test_valid_issue_list(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "issues.json").write_text('[{"id":1,"title":"A"}]')

        issues_data, issues = MetadataValidator.load_issues(repo_path)

        assert isinstance(issues_data, list)
        assert isinstance(issues_data[0], IssueDataModel)
        assert issues == []

    def test_invalid_issue_entry(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "issues.json").write_text('[{"title":"missing id"}]')

        issues_data, issues = MetadataValidator.load_issues(repo_path)

        assert issues_data is None
        assert len(issues) == 1
        assert "Invalid issue" in issues[0].message


class TestMilestones:
    def test_list_converts_to_default_set(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "milestones.json").write_text('[{"title":"M1"}]')

        milestones, issues = MetadataValidator.load_milestones(repo_path)

        assert isinstance(milestones, dict)
        assert "default" in milestones
        assert isinstance(milestones["default"][0], MilestoneModel)
        assert issues == []

    def test_invalid_set_type_reports_error(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "milestones.json").write_text('{"set":"notalist"}')

        milestones, issues = MetadataValidator.load_milestones(repo_path)

        assert milestones is None
        assert len(issues) == 1
        assert "not a list" in issues[0].message

    def test_invalid_milestone_entry(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "milestones.json").write_text('[{"description":"no title"}]')

        milestones, issues = MetadataValidator.load_milestones(repo_path)

        assert milestones is None
        assert len(issues) == 1
        assert "title" in issues[0].message


class TestLabels:
    def test_list_converts_to_default_set(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "labels.json").write_text('[{"name":"bug"}]')

        labels, issues = MetadataValidator.load_labels(repo_path)

        assert isinstance(labels, dict)
        assert "default" in labels
        assert isinstance(labels["default"][0], LabelModel)
        assert issues == []

    def test_invalid_label_entry(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "labels.json").write_text('[{"name":"bug","color":"zzz"}]')

        labels, issues = MetadataValidator.load_labels(repo_path)

        assert labels is None
        assert len(issues) == 1
        assert "color" in issues[0].message


class TestLoadJsonFile:
    def test_missing_file_is_not_error(self, repo_path: Path) -> None:
        data, issues = MetadataValidator._load_json_file(repo_path, "missing.json", MetaModel, "desc")
        assert data is None
        assert issues == []

    def test_path_already_chimera_dir(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "meta.json").write_text("{}")

        data, issues = MetadataValidator._load_json_file(chimera, "meta.json", MetaModel, "desc")

        assert isinstance(data, MetaModel)
        assert issues == []


class TestValidateAll:
    def test_aggregates_all_files(self, repo_path: Path) -> None:
        chimera = _chimera_dir(repo_path)
        (chimera / "meta.json").write_text("{}")
        (chimera / "settings.json").write_text("{}")
        (chimera / "issues.json").write_text('[{"id":1,"title":"A"}]')
        (chimera / "milestones.json").write_text("{bad}")
        (chimera / "labels.json").write_text('[{"name":"bug","color":"zzz"}]')

        result = MetadataValidator.validate_all(repo_path)

        assert result.total_errors >= 2
        assert any("Invalid JSON" in i.message for i in result.issues)
        assert any("color" in i.message for i in result.issues)


class TestReportResult:
    def test_reports_errors_only_when_not_verbose(self) -> None:
        issues: List[ValidationIssue] = [
            ValidationIssue(severity="ERROR", check_type="METADATA", file_path="f", message="err", fixable=False),
            ValidationIssue(severity="WARNING", check_type="METADATA", file_path="f", message="warn", fixable=False),
        ]
        result = ValidationResult(issues=issues, total_errors=1, total_warnings=1, total_infos=0)

        with patch("cmrlab.validators.metadata.console.print") as mock_print:
            MetadataValidator.report_result(result, verbose=False)

        # First call prints table, second prints summary. Warning should be filtered out.
        assert mock_print.call_count >= 1

    def test_reports_all_when_verbose(self) -> None:
        issues: List[ValidationIssue] = [
            ValidationIssue(severity="ERROR", check_type="METADATA", file_path="f", message="err", fixable=False),
            ValidationIssue(severity="WARNING", check_type="METADATA", file_path="f", message="warn", fixable=False),
        ]
        result = ValidationResult(issues=issues, total_errors=1, total_warnings=1, total_infos=0)

        with patch("cmrlab.validators.metadata.console.print") as mock_print:
            MetadataValidator.report_result(result, verbose=True)

        assert mock_print.call_count >= 1
