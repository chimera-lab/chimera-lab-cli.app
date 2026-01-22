"""Tests for config commands (cmr config org/repo/github).

Tests cover:
- org init: Create organization configuration
- org show: Display organization configuration
- org edit: Edit organization configuration
- org validate: Validate organization configuration
- repo init: Create repository configuration
- repo show: Display repository configuration
- repo edit: Edit repository configuration
- repo validate: Validate repository configuration
- github status: Show GitHub CLI/API backend status

Target: config.py 10%→75% coverage (409 statements, ~40-50 tests)
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Dict
from unittest.mock import Mock, patch, call

import pytest
from typer.testing import CliRunner

from cmrlab.commands.config import (
    app,
    find_org_root,
    load_org_config,
    save_org_config,
    load_repo_config,
    save_repo_config,
)
from cmrlab.types.config import OrgConfig, OrgDefaults, RepoConfig, EffectiveConfig


@pytest.fixture
def runner():
    """CLI test runner."""
    return CliRunner()


@pytest.fixture
def mock_org(tmp_path: Path) -> Path:
    """Create mock organization with .chimera-lab structure."""
    org_root = tmp_path / "chimera-lab.org"
    org_root.mkdir()
    
    chimera_dir = org_root / ".chimera-lab"
    chimera_dir.mkdir()
    
    # Create config directory (for find_org_root to identify as org)
    config_dir = chimera_dir / "config"
    config_dir.mkdir()
    
    # Create settings.json directly in .chimera-lab/ (for get_org_config_path)
    settings = {
        "org_name": "Test Organization",
        "github_org": "test-org",
        "slogan": "Testing the future",
        "defaults": {
            "issues": {"file": "meta.json", "auto_sync": False, "default_labels": []},
            "milestones": {"file": "meta.json", "auto_close": False},
            "labels": {"colors": ["blue", "green", "red"]},
            "docs": {"overwrite": False, "include_github": True},
            "agents": {"dir": ".github/agents"},
            "prompts": {"dir": ".github/prompts"},
            "knowledge": {"dir": ".github/knowledge"},
            "repo_init": {"template": "app.template"}
        }
    }
    (chimera_dir / "settings.json").write_text(json.dumps(settings, indent=2))
    
    return org_root


@pytest.fixture
def mock_repo(tmp_path: Path) -> Path:
    """Create mock repository with .chimera-lab structure."""
    repo_path = tmp_path / "test.repository"
    repo_path.mkdir()
    
    # Initialize git repository
    subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
    
    chimera_dir = repo_path / ".chimera-lab"
    chimera_dir.mkdir()
    
    # Create settings.json with RepoConfig structure
    settings = {
        "repo_name": "test.repository",
        "description": "Test repository",
        "template": "app.template",
        "github_repo": "test-org/test-repository",
        "overrides": {
            "issues": {"auto_sync": True, "default_labels": ["test"]},
            "labels": {"colors": ["blue", "green"]}
        }
    }
    (chimera_dir / "settings.json").write_text(json.dumps(settings, indent=2))
    
    return repo_path


# =============================================================================
# Helper Functions Tests
# =============================================================================

class TestFindOrgRoot:
    """Test find_org_root() helper function."""
    
    def test_finds_org_root_in_current_directory(self, mock_org, monkeypatch):
        """Test finds org root when cwd is org root."""
        monkeypatch.chdir(mock_org)
        
        result = find_org_root()
        assert result == mock_org
    
    def test_finds_org_root_in_parent_directory(self, mock_org, monkeypatch):
        """Test finds org root by traversing upward."""
        nested_dir = mock_org / "original.topic" / "deep" / "nested"
        nested_dir.mkdir(parents=True)
        monkeypatch.chdir(nested_dir)
        
        result = find_org_root()
        assert result == mock_org
    
    def test_returns_none_when_not_in_org(self, tmp_path, monkeypatch):
        """Test returns None when not in organization."""
        monkeypatch.chdir(tmp_path)
        
        result = find_org_root()
        assert result is None
    
    def test_distinguishes_org_from_repo(self, tmp_path, monkeypatch):
        """Test distinguishes org .chimera-lab (with config/) from repo."""
        # Create repo-style .chimera-lab (no config/)
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        chimera_lab = repo_dir / ".chimera-lab"
        chimera_lab.mkdir()
        
        monkeypatch.chdir(repo_dir)
        
        result = find_org_root()
        assert result is None  # No config/ directory


class TestLoadOrgConfig:
    """Test load_org_config() helper function."""
    
    def test_loads_valid_org_config(self, mock_org):
        """Test loads organization configuration successfully."""
        config = load_org_config(mock_org)
        
        assert config is not None
        assert config.org_name == "Test Organization"
        assert config.github_org == "test-org"
        assert config.slogan == "Testing the future"
    
    def test_returns_none_for_missing_config(self, tmp_path):
        """Test returns None when settings.json doesn't exist."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config = load_org_config(org_root)
        assert config is None
    
    def test_returns_none_for_invalid_json(self, tmp_path):
        """Test returns None for malformed JSON."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        # Write invalid JSON
        (config_dir / "settings.json").write_text("{invalid json")
        
        config = load_org_config(org_root)
        assert config is None


class TestSaveOrgConfig:
    """Test save_org_config() helper function."""
    
    def test_saves_org_config_successfully(self, tmp_path):
        """Test saves organization configuration."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config = OrgConfig(
            org_name="New Org",
            github_org="new-org",
            slogan=None,
            defaults=OrgDefaults()
        )
        
        result = save_org_config(org_root, config)
        
        assert result is True
        
        config_path = org_root / ".chimera-lab" / "settings.json"
        assert config_path.exists()
        
        data = json.loads(config_path.read_text())
        assert data["org_name"] == "New Org"
    
    def test_creates_directories_if_missing(self, tmp_path):
        """Test creates .chimera-lab/config directories."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config = OrgConfig(
            org_name="Test",
            github_org="test",
            defaults=OrgDefaults()
        )
        
        save_org_config(org_root, config)
        
        assert (org_root / ".chimera-lab").exists()


class TestLoadRepoConfig:
    """Test load_repo_config() helper function."""
    
    def test_loads_valid_repo_config(self, mock_repo):
        """Test loads repository configuration successfully."""
        config = load_repo_config(mock_repo)
        
        assert config is not None
        assert config.repo_name == "test.repository"
        assert config.template == "app.template"
        assert config.overrides.issues is not None
        assert config.overrides.issues.auto_sync is True
        assert config.overrides.issues.default_labels == ["test"]
    
    def test_returns_none_for_missing_config(self, tmp_path):
        """Test returns None when settings.json doesn't exist."""
        config = load_repo_config(tmp_path)
        assert config is None
    
    def test_handles_missing_config_section(self, tmp_path):
        """Test handles settings.json without config section."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        # No config section
        settings = {"name": "test"}
        (chimera_dir / "settings.json").write_text(json.dumps(settings))
        
        config = load_repo_config(repo_path)
        # Should return empty RepoConfig or None
        assert config is None or (config.issues is None and config.labels is None)


class TestEffectiveConfig:
    """Test EffectiveConfig.from_configs() method."""
    
    def test_merges_org_and_repo_configs(self, mock_org, mock_repo):
        """Test merges organization and repository configurations."""
        org_config = load_org_config(mock_org)
        repo_config = load_repo_config(mock_repo)
        
        effective = EffectiveConfig.from_configs(org_config, repo_config)
        
        assert effective is not None
        assert effective.issues is not None
        # Repo config should override org defaults
        assert effective.issues.auto_sync is True  # From repo override
    
    def test_uses_org_defaults_when_no_repo_override(self, mock_org):
        """Test uses org defaults when repo config is None."""
        org_config = load_org_config(mock_org)
        
        effective = EffectiveConfig.from_configs(org_config, None)
        
        assert effective is not None
        assert effective.issues is not None
        assert effective.issues.auto_sync is False  # From org defaults
    
    def test_handles_missing_org_config(self, mock_repo):
        """Test handles missing organization config."""
        repo_config = load_repo_config(mock_repo)
        
        # Without org config, from_configs should fail
        with pytest.raises((TypeError, AttributeError)):
            EffectiveConfig.from_configs(None, repo_config)


# =============================================================================
# Organization Commands Tests
# =============================================================================

class TestOrgInit:
    """Test 'cmr config org init' command."""
    
    def test_org_init_creates_config(self, runner, tmp_path, monkeypatch):
        """Test org init creates configuration file."""
        org_root = tmp_path / "new-org"
        org_root.mkdir()
        monkeypatch.chdir(org_root)
        
        result = runner.invoke(
            app,
            ["org", "init", "--name", "Test Org", "--github", "test-org"],
            catch_exceptions=False
        )
        
        assert result.exit_code == 0
        assert "Success" in result.stdout
        
        config_path = org_root / ".chimera-lab" / "settings.json"
        assert config_path.exists()
        
        data = json.loads(config_path.read_text())
        assert data["org_name"] == "Test Org"
        assert data["github_org"] == "test-org"
    
    def test_org_init_with_slogan(self, runner, tmp_path, monkeypatch):
        """Test org init with optional slogan."""
        monkeypatch.chdir(tmp_path)
        
        result = runner.invoke(
            app,
            ["org", "init", "--name", "Org", "--github", "org", "--slogan", "Building the future"],
            catch_exceptions=False
        )
        
        assert result.exit_code == 0
        
        config_path = tmp_path / ".chimera-lab" / "settings.json"
        data = json.loads(config_path.read_text())
        assert data["slogan"] == "Building the future"
    
    def test_org_init_fails_when_config_exists(self, runner, mock_org, monkeypatch):
        """Test org init fails when config already exists."""
        monkeypatch.chdir(mock_org)
        
        result = runner.invoke(
            app,
            ["org", "init", "--name", "New", "--github", "new"],
            catch_exceptions=False
        )
        
        assert result.exit_code == 1
        assert "already exists" in result.stdout
    
    def test_org_init_overwrites_with_force(self, runner, mock_org, monkeypatch):
        """Test org init overwrites existing config with --force."""
        monkeypatch.chdir(mock_org)
        
        result = runner.invoke(
            app,
            ["org", "init", "--name", "Forced", "--github", "forced", "--force"],
            catch_exceptions=False
        )
        
        assert result.exit_code == 0
        
        config_path = mock_org / ".chimera-lab" / "settings.json"
        data = json.loads(config_path.read_text())
        assert data["org_name"] == "Forced"


class TestOrgShow:
    """Test 'cmr config org show' command."""
    
    def test_org_show_displays_config(self, runner, mock_org, monkeypatch):
        """Test org show displays configuration."""
        monkeypatch.chdir(mock_org)
        
        result = runner.invoke(app, ["org", "show"], catch_exceptions=False)
        
        assert result.exit_code == 0
        assert "Test Organization" in result.stdout
        assert "test-org" in result.stdout
    
    def test_org_show_json_output(self, runner, mock_org, monkeypatch):
        """Test org show with --json flag."""
        monkeypatch.chdir(mock_org)
        
        result = runner.invoke(app, ["org", "show", "--json"], catch_exceptions=False)
        
        assert result.exit_code == 0
        
        # Verify JSON is valid
        data = json.loads(result.stdout)
        assert data["org_name"] == "Test Organization"
    
    def test_org_show_fails_when_not_in_org(self, runner, tmp_path, monkeypatch):
        """Test org show fails when not in organization."""
        monkeypatch.chdir(tmp_path)
        
        result = runner.invoke(app, ["org", "show"], catch_exceptions=False)
        
        assert result.exit_code == 1
        assert ("Not in organization" in result.stdout or 
                "not found" in result.stdout.lower() or
                "organization directory" in result.stdout)


class TestOrgEdit:
    """Test 'cmr config org edit' command."""
    
    def test_org_edit_opens_editor(self, runner, mock_org, monkeypatch):
        """Test org edit opens external editor."""
        monkeypatch.chdir(mock_org)
        
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(app, ["org", "edit"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert mock_run.call_count == 2  # which + editor command
            
            # Verify editor command was called
            calls = mock_run.call_args_list
            assert len(calls) >= 1
            # Last call should be the editor with settings.json
            last_call_args = calls[-1][0][0]
            assert any("settings.json" in str(arg) for arg in last_call_args)
    
    def test_org_edit_respects_editor_env(self, runner, mock_org, monkeypatch):
        """Test org edit uses $EDITOR environment variable."""
        monkeypatch.chdir(mock_org)
        monkeypatch.setenv("EDITOR", "vim")
        
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            runner.invoke(app, ["org", "edit"], catch_exceptions=False)
            
            call_args = mock_run.call_args[0][0]
            assert "vim" in call_args


class TestOrgValidate:
    """Test 'cmr config org validate' command."""
    
    def test_org_validate_passes_for_valid_config(self, runner, mock_org, monkeypatch):
        """Test org validate passes for valid configuration."""
        monkeypatch.chdir(mock_org)
        
        result = runner.invoke(app, ["org", "validate"], catch_exceptions=False)
        
        assert result.exit_code == 0
        assert "valid" in result.stdout.lower() or "success" in result.stdout.lower()
    
    def test_org_validate_fails_for_invalid_config(self, runner, tmp_path, monkeypatch):
        """Test org validate fails for invalid configuration."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        # Create invalid config (missing required fields)
        (config_dir / "settings.json").write_text("{}")
        
        monkeypatch.chdir(org_root)
        
        result = runner.invoke(app, ["org", "validate"], catch_exceptions=False)
        
        assert result.exit_code == 1
        assert "error" in result.stdout.lower() or "invalid" in result.stdout.lower()


# =============================================================================
# Repository Commands Tests
# =============================================================================

class TestRepoInit:
    """Test 'cmr config repo init' command."""
    
    def test_repo_init_creates_config(self, runner, tmp_path, monkeypatch):
        """Test repo init creates repository configuration."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        # Initialize git repository
        subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
        
        # Don't create settings.json before - let repo init create it
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        monkeypatch.chdir(repo_path)
        
        result = runner.invoke(
            app,
            ["repo", "init"],
            catch_exceptions=False
        )
        
        assert result.exit_code == 0
        assert "Success" in result.stdout or "created" in result.stdout.lower()
        
        # Verify config file was created
        config_path = repo_path / ".chimera-lab" / "settings.json"
        assert config_path.exists()
        
        config_data = json.loads(config_path.read_text())
        assert config_data["repo_name"] == "repo"
    
    def test_repo_init_fails_outside_repo(self, runner, tmp_path, monkeypatch):
        """Test repo init fails when not in repository."""
        monkeypatch.chdir(tmp_path)
        
        result = runner.invoke(app, ["repo", "init"], catch_exceptions=False)
        
        assert result.exit_code == 1
        assert ("not in repository" in result.stdout.lower() or 
                "not found" in result.stdout.lower() or
                "git repository" in result.stdout.lower())


class TestRepoShow:
    """Test 'cmr config repo show' command."""
    
    def test_repo_show_displays_config(self, runner, mock_repo, monkeypatch):
        """Test repo show displays repository configuration."""
        monkeypatch.chdir(mock_repo)
        
        result = runner.invoke(app, ["repo", "show"], catch_exceptions=False)
        
        assert result.exit_code == 0
        # Should show config section
        assert "issues" in result.stdout.lower() or "config" in result.stdout.lower()
    
    def test_repo_show_json_output(self, runner, mock_repo, monkeypatch):
        """Test repo show with --json flag."""
        monkeypatch.chdir(mock_repo)
        
        result = runner.invoke(app, ["repo", "show", "--json"], catch_exceptions=False)
        
        assert result.exit_code == 0
        
        # Verify JSON is valid
        data = json.loads(result.stdout)
        assert "repo_name" in data  # Basic config structure check
        assert "overrides" in data or "config" in str(data).lower()
    
    def test_repo_show_with_effective_flag(self, runner, mock_repo, mock_org, monkeypatch):
        """Test repo show --effective merges org and repo configs."""
        # Create org structure parent to repo
        org_repo_path = mock_org / "test.repository"
        org_repo_path.mkdir()
        
        # Initialize git repository
        subprocess.run(["git", "init"], cwd=org_repo_path, check=True, capture_output=True)
        
        chimera_dir = org_repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        settings = {
            "repo_name": "test.repository", 
            "description": "Test repository",
            "template": "app.template",
            "github_repo": "test-org/test.repository",
            "overrides": {"issues": {"state": "closed"}}
        }
        (chimera_dir / "settings.json").write_text(json.dumps(settings))
        
        monkeypatch.chdir(org_repo_path)
        
        result = runner.invoke(app, ["repo", "show", "--effective"], catch_exceptions=False)
        
        assert result.exit_code == 0
        # Should show merged config


class TestRepoEdit:
    """Test 'cmr config repo edit' command."""
    
    def test_repo_edit_opens_editor(self, runner, mock_repo, monkeypatch):
        """Test repo edit opens external editor."""
        monkeypatch.chdir(mock_repo)
        
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(app, ["repo", "edit"], catch_exceptions=False)
            
            assert result.exit_code == 0
            # Should have called subprocess at least once (for editor)
            assert mock_run.call_count >= 1


class TestRepoValidate:
    """Test 'cmr config repo validate' command."""
    
    def test_repo_validate_passes_for_valid_config(self, runner, mock_repo, monkeypatch):
        """Test repo validate passes for valid configuration."""
        monkeypatch.chdir(mock_repo)
        
        result = runner.invoke(app, ["repo", "validate"], catch_exceptions=False)
        
        assert result.exit_code == 0
        assert "valid" in result.stdout.lower() or "success" in result.stdout.lower()


# =============================================================================
# GitHub Status Command Tests
# =============================================================================

class TestGitHubStatus:
    """Test 'cmr config github status' command."""
    
    def test_github_status_shows_gh_cli_found(self, runner):
        """Test github status detects gh CLI."""
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "gh CLI found" in result.stdout
    
    def test_github_status_shows_gh_not_found(self, runner):
        """Test github status when gh CLI not installed."""
        with patch("shutil.which", return_value=None):
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "not found" in result.stdout
            assert "cli.github.com" in result.stdout
    
    def test_github_status_shows_authenticated(self, runner):
        """Test github status shows authentication status."""
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            
            mock_run.return_value = Mock(returncode=0, stdout="Logged in", stderr="")
            
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "authenticated" in result.stdout
    
    def test_github_status_shows_not_authenticated(self, runner):
        """Test github status when not authenticated."""
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            
            mock_run.return_value = Mock(returncode=1, stdout="", stderr="not logged in")
            
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "not authenticated" in result.stdout
            assert "gh auth login" in result.stdout
    
    def test_github_status_shows_api_token(self, runner, monkeypatch):
        """Test github status detects API token."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_1234567890abcdef")
        
        with patch("shutil.which", return_value=None):
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "API token found" in result.stdout
    
    def test_github_status_verbose_shows_details(self, runner):
        """Test github status --verbose shows additional details."""
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            
            # Mock auth status
            mock_run.return_value = Mock(
                returncode=0,
                stdout="Logged in to github.com as user",
                stderr=""
            )
            
            result = runner.invoke(app, ["github", "status", "--verbose"], catch_exceptions=False)
            
            assert result.exit_code == 0
            # Should show more details
            assert "Rate Limit" in result.stdout or "Authentication details" in result.stdout
    
    def test_github_status_shows_backend_selection(self, runner):
        """Test github status shows which backend will be used."""
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
            
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "Backend Selection" in result.stdout
            assert "CLI" in result.stdout or "API" in result.stdout
    
    def test_github_status_respects_backend_override(self, runner, monkeypatch):
        """Test github status shows backend override."""
        monkeypatch.setenv("CHIMERA_LAB_GITHUB_BACKEND", "api")
        
        with patch("shutil.which", return_value="/usr/bin/gh"):
            result = runner.invoke(app, ["github", "status"], catch_exceptions=False)
            
            assert result.exit_code == 0
            assert "Backend Override" in result.stdout
            assert "api" in result.stdout


# =============================================================================
# Edge Cases and Integration Tests
# =============================================================================

class TestConfigEdgeCases:
    """Test edge cases and error handling."""
    
    def test_handles_permission_errors(self, runner, tmp_path, monkeypatch):
        """Test handles permission errors gracefully."""
        org_root = tmp_path / "readonly-org"
        org_root.mkdir()
        
        chimera_dir = org_root / ".chimera-lab"
        chimera_dir.mkdir()
        
        # Make directory read-only 
        chimera_dir.chmod(0o444)
        
        monkeypatch.chdir(org_root)
        
        try:
            result = runner.invoke(
                app,
                ["org", "init", "--name", "Test", "--github", "test", "--force"],
                catch_exceptions=False
            )
            
            # Should fail gracefully
            assert result.exit_code == 1
        finally:
            # Restore permissions for cleanup
            chimera_dir.chmod(0o755)
    
    def test_handles_corrupted_json(self, runner, tmp_path, monkeypatch):
        """Test handles corrupted JSON files."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        # Write corrupted JSON
        (config_dir / "settings.json").write_text("{'invalid': json}")
        
        monkeypatch.chdir(org_root)
        
        result = runner.invoke(app, ["org", "show"], catch_exceptions=False)
        
        assert result.exit_code == 1
    
    def test_config_commands_work_in_nested_directories(self, runner, mock_org, monkeypatch):
        """Test config commands work from nested directories."""
        nested = mock_org / "deep" / "nested" / "path"
        nested.mkdir(parents=True)
        
        monkeypatch.chdir(nested)
        
        result = runner.invoke(app, ["org", "show"], catch_exceptions=False)
        
        assert result.exit_code == 0
        assert "Test Organization" in result.stdout
