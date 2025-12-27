"""Integration tests for the variable substitution engine."""

from __future__ import annotations

from pathlib import Path

from cmrlab.types.config import OrgConfig, RepoConfig
from cmrlab.types.variables import VariableContext
from cmrlab.utils.substitution import (
    preview_substitution,
    substitute_text,
    validate_text,
)


def build_org_config() -> OrgConfig:
    """Create a minimal organization config for substitution tests."""

    return OrgConfig(
        org_name="chimera-lab",
        github_org="chimera-lab",
        slogan="Automate everything",
        contact_email="hello@chimera-lab.org",
    )


def build_repo_config() -> RepoConfig:
    """Create a repository config with a few values to override org data."""

    return RepoConfig(
        repo_name="cli.app",
        description="CLI toolkit",
        template="app.template",
    )


def test_substitute_text_resolves_scopes_formats_and_defaults() -> None:
    """substitute_text should replace variables across scopes and formats."""

    context = VariableContext.from_configs(
        build_org_config(),
        build_repo_config(),
        env_data={"CI": "true"},
    )

    text = (
        "Welcome to {org.org_name}! "
        "Repo: {repo.description}. "
        "Slogan upper: {org.slogan:upper}. "
        "Env fallback: {env.CI:upper}. "
        "Missing default: {org.missing_field|fallback}."
    )

    result = substitute_text(text, context)

    assert result.success is True
    assert result.variables_found == 5
    assert result.variables_resolved == 5
    assert "chimera-lab" in result.substituted_text
    assert "CLI toolkit" in result.substituted_text
    assert "AUTOMATE EVERYTHING" in result.substituted_text
    assert "TRUE" in result.substituted_text
    assert "fallback" in result.substituted_text


def test_validate_text_reports_invalid_syntax_and_unresolved_variables() -> None:
    """validate_text should flag both syntax errors and unresolved paths."""

    context = VariableContext.from_configs(build_org_config())
    text = "Broken {bad} and missing {org.unknown}"  # one syntax error, one unresolved

    validation = validate_text(text, context, file_path=Path("README.md"))

    assert validation.valid is False
    assert len(validation.invalid_syntax) == 1
    assert len(validation.undefined_variables) == 1
    assert any("org.unknown" in undefined.raw for undefined in validation.undefined_variables)
    assert any("Invalid variable syntax" in msg for msg in validation.invalid_syntax)


def test_preview_substitution_honors_custom_delimiters_and_counts_changes(tmp_path: Path) -> None:
    """preview_substitution should respect updated delimiters and capture unresolved variables."""

    context = VariableContext.from_configs(build_org_config(), build_repo_config())
    context.variable_prefix = "[["
    context.variable_suffix = "]]"

    file_path = tmp_path / "DOC.md"
    content = "[[org.org_name]] vs [[repo.description]] vs [[repo.unknown]]"

    preview = preview_substitution(file_path, content, context)

    assert preview.file_path == file_path
    assert preview.total_changes == 2  # repo.unknown remains unresolved
    assert preview.would_modify() is True
    assert preview.has_unresolved() is True
    unresolved_paths = {f"{var.scope.value}.{var.path}" for var in preview.unresolved_variables}
    assert "repo.unknown" in unresolved_paths
