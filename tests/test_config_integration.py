"""Integration tests for OrgConfig/RepoConfig cascade behavior."""

from __future__ import annotations

import pytest

from cmrlab.types.config import (
    DocsDefaults,
    EffectiveConfig,
    IssuesDefaults,
    OrgConfig,
    OrgDefaults,
    RepoConfig,
    RepoOverrides,
)


def build_org_config() -> OrgConfig:
    """Construct a representative organization config for tests."""

    return OrgConfig(
        org_name="chimera-lab",
        github_org="chimera-lab",
        defaults=OrgDefaults(
            issues=IssuesDefaults(
                auto_sync=False,
                default_labels=["core", "infra"],
                require_milestone=False,
            ),
            docs=DocsDefaults(
                include_github=True,
                auto_format=True,
                variable_prefix="{{",
                variable_suffix="}}",
            ),
        ),
    )


def build_repo_config() -> RepoConfig:
    """Construct a repository config with partial overrides."""

    overrides = RepoOverrides.model_validate(
        {
            "issues": {
                "auto_sync": True,
                "require_milestone": True,
            },
            "docs": {
                "variable_prefix": "[[",
                "variable_suffix": "]]",
            },
        }
    )

    return RepoConfig(
        repo_name="cli.app",
        description="CLI application",
        template="app.template",
        overrides=overrides,
    )


def test_effective_config_uses_org_defaults_without_repo() -> None:
    """Org defaults should flow directly into EffectiveConfig when repo is absent."""

    org_config = build_org_config()

    effective = EffectiveConfig.from_configs(org_config)

    assert effective.repo is None
    assert effective.issues.auto_sync is False
    assert effective.issues.default_labels == ["core", "infra"]
    assert effective.docs.include_github is True
    assert effective.docs.variable_prefix == "{{"
    assert effective.prompts.variable_syntax == OrgDefaults().prompts.variable_syntax


def test_effective_config_merges_partial_repo_overrides() -> None:
    """Repo overrides should only replace the fields that are explicitly set."""

    org_config = build_org_config()
    repo_config = build_repo_config()

    effective = EffectiveConfig.from_configs(org_config, repo_config)

    # Repo overrides applied
    assert effective.issues.auto_sync is True
    assert effective.issues.require_milestone is True
    assert effective.docs.variable_prefix == "[["
    assert effective.docs.variable_suffix == "]]"

    # Unspecified fields continue to inherit from org defaults
    assert effective.issues.default_labels == ["core", "infra"]
    assert effective.docs.include_github is True
    assert effective.prompts.variable_syntax == OrgDefaults().prompts.variable_syntax


def test_get_nested_accesses_org_repo_and_component_values() -> None:
    """get_nested should support org/repo/component traversal and raise on bad paths."""

    org_config = build_org_config()
    repo_config = build_repo_config()
    effective = EffectiveConfig.from_configs(org_config, repo_config)

    assert effective.get_nested("org.org_name") == "chimera-lab"
    assert effective.get_nested("issues.auto_sync") is True
    assert effective.get_nested("repo.description") == "CLI application"

    with pytest.raises(ValueError):
        effective.get_nested("issues.does_not_exist")
