"""Tests for LinkValidator in cmrlab.validators.links."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cmrlab.validators.links import LinkValidator


@pytest.fixture
def config():
    cfg = MagicMock()
    cfg.validation_rules = MagicMock()
    cfg.validation_rules.links = MagicMock()
    cfg.validation_rules.links.require_emoji_prefix = True
    cfg.validation_rules.links.emoji_prefixes = {
        "external": ":globe_with_meridians:",
        "org_repo": ":open_file_folder:",
        "other_repo": ":file_folder:",
        "term": ":mag:",
    }
    return cfg


@pytest.fixture
def repo_path(tmp_path):
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    return LinkValidator(repo_path=repo_path, config=config)


class TestInit:
    def test_is_enabled_always_true(self, validator):
        assert validator.is_enabled() is True


class TestExternalLinks:
    def test_external_unreachable_reports_warning(self, config, repo_path):
        config.validation_rules.links.require_emoji_prefix = False
        validator = LinkValidator(repo_path=repo_path, config=config, check_external=True)
        md_file = repo_path / "test.md"
        md_file.write_text("[Docs](https://example.com)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            with patch.object(validator, "_check_external_link", return_value=False):
                issues = validator.validate()

        assert len(issues) == 1
        assert "unreachable" in issues[0].message
        assert issues[0].severity == "WARNING"

    def test_external_missing_emoji_prefix(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Docs](https://example.com)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "missing" in issues[0].message
        assert ":globe_with_meridians:" in issues[0].message

    def test_external_with_correct_emoji_prefix(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[:globe_with_meridians: Docs](https://example.com)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []

    def test_github_org_link_requires_org_prefix(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Repo](https://github.com/chimera-lab/repo)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert ":open_file_folder:" in issues[0].message

    def test_template_variable_link_skipped(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Docs]({base.url}/docs)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []

    def test_url_encoded_template_variable_skipped(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Email](mailto:{{org.email}})")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []


class TestInternalAnchors:
    def test_broken_internal_anchor(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("# Title\n\nSee [ref](#missing)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "Broken anchor" in issues[0].message
        assert issues[0].severity == "ERROR"

    def test_anchor_missing_emoji_prefix(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("## :book: Section\n\nSee [Section](#book-section)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "should start with :book:" in issues[0].message

    def test_anchor_with_matching_emoji_prefix(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("## :book: Section\n\nSee [:book: Section](#book-section)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []

    def test_anchor_checks_skipped_when_emoji_not_required(self, config, repo_path):
        config.validation_rules.links.require_emoji_prefix = False
        validator = LinkValidator(repo_path=repo_path, config=config)

        md_file = repo_path / "test.md"
        md_file.write_text("## :book: Section\n\nSee [Section](#book-section)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []


class TestFileLinks:
    def test_missing_relative_file(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Missing](missing.md)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "Broken link" in issues[0].message

    def test_missing_absolute_file(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("[Missing](/absent.md)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "Broken link" in issues[0].message

    def test_existing_file_missing_anchor(self, validator, repo_path):
        target = repo_path / "target.md"
        target.write_text("## Section\n")
        md_file = repo_path / "test.md"
        md_file.write_text("[Go](target.md#missing)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "Broken anchor" in issues[0].message

    def test_existing_file_with_anchor(self, validator, repo_path):
        target = repo_path / "target.md"
        target.write_text("## Section\n")
        md_file = repo_path / "test.md"
        md_file.write_text("[Go](target.md#section)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []

    def test_existing_file_no_anchor(self, validator, repo_path):
        target = repo_path / "target.md"
        target.write_text("Content")
        md_file = repo_path / "test.md"
        md_file.write_text("[Go](target.md)")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []


class TestCodeReferences:
    def test_missing_inline_reference_reports_error(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("See `missing.knowledge.md`")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert len(issues) == 1
        assert "Referenced file not found" in issues[0].message
        assert issues[0].check_type == "LINK"

    def test_existing_inline_reference_passes(self, validator, repo_path):
        target = repo_path / ".github" / "knowledge" / "system.knowledge.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# doc")

        md_file = repo_path / "test.md"
        md_file.write_text("See `system.knowledge.md`")

        with patch.object(validator, "get_markdown_files", return_value=[md_file, target]):
            issues = validator.validate()

        assert issues == []

    def test_template_variable_reference_skipped(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("See `{config.doc.path}.md`")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []


class TestHelpers:
    def test_leading_emoji(self):
        assert LinkValidator._leading_emoji(":book: Title") == ":book:"
        assert LinkValidator._leading_emoji("Title") == ""

    def test_slugify(self):
        assert LinkValidator._slugify(":book: Title") == "book-title"
        assert LinkValidator._slugify("Mixed CASE") == "mixed-case"

    def test_get_expected_emoji_variants(self, validator):
        rules = validator.rules
        assert validator._get_expected_emoji("https://example.com", "Docs") == rules.emoji_prefixes["external"]
        assert validator._get_expected_emoji("https://github.com/chimera-lab/repo", "Repo") == rules.emoji_prefixes["org_repo"]
        assert validator._get_expected_emoji("https://github.com/other/repo", "Repo") == rules.emoji_prefixes["other_repo"]
        assert validator._get_expected_emoji("https://template.topic#term", "Term") == rules.emoji_prefixes["term"]

    def test_empty_content_skips(self, validator, repo_path):
        md_file = repo_path / "test.md"
        md_file.write_text("")

        with patch.object(validator, "get_markdown_files", return_value=[md_file]):
            issues = validator.validate()

        assert issues == []
