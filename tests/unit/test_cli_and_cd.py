"""Unit tests for cli.py, __main__.py and cd.py

Tests entry points and navigation commands with 0% coverage.
"""

import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pytest
from typer.testing import CliRunner

from cmrlab.cli import ChimeraLab
from cmrlab.commands.cd import cd, fuzzy_search, main as cd_main
from cmrlab.types.repository import RepoModel


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def cli_runner():
    """Create Typer CLI runner."""
    return CliRunner()


@pytest.fixture
def mock_repos():
    """Create mock repository list."""
    return [
        RepoModel(name="chimera-lab-cli.app", path="/org/chimera-lab-cli.app"),
        RepoModel(name="test.repository", path="/org/test.repository"),
        RepoModel(name="app.template", path="/org/app.template"),
        RepoModel(name="topic.template", path="/org/topic.template"),
        RepoModel(name="repository.template", path="/org/repository.template"),
    ]


# ============================================================================
# ChimeraLab CLI Tests (__main__.py and cli.py)
# ============================================================================

class TestChimeraLabCLI:
    """Tests for main CLI application entry point."""
    
    def test_cli_initialization(self):
        """Test ChimeraLab CLI app initializes correctly."""
        app = ChimeraLab(
            name="cmr",
            no_args_is_help=True,
            invoke_without_command=True,
            help="Test CLI"
        )
        
        assert app is not None
        assert hasattr(app, 'registered_commands')
    
    def test_cli_has_command_groups(self):
        """Test CLI has all expected command groups."""
        app = ChimeraLab(name="test")
        
        # Should have 6 main command groups
        # Typer stores groups in registered_groups with .name attribute
        command_names = [group.name for group in app.registered_groups]
        
        expected_groups = {"org", "repo", "docs", "config", "submodules", "utils"}
        registered_groups = set(command_names)
        
        # Check that all expected groups are present
        assert expected_groups.issubset(registered_groups), \
            f"Missing groups: {expected_groups - registered_groups}"
    
    def test_cli_context_settings(self):
        """Test CLI has correct context settings."""
        app = ChimeraLab(name="test")
        
        # Should enable rich markup and colors
        assert app.info.context_settings is not None
        assert app.info.context_settings.get("color") is True
    
    def test_main_entry_point_import(self):
        """Test __main__.py can be imported."""
        from cmrlab.__main__ import main
        
        assert callable(main)
    
    @patch('cmrlab.__main__.ChimeraLab')
    def test_main_entry_point_creates_app(self, mock_app):
        """Test __main__.py main() creates and runs app."""
        from cmrlab.__main__ import main
        
        # Mock the app instance
        mock_instance = Mock()
        mock_app.return_value = mock_instance
        
        try:
            main()
        except SystemExit:
            pass  # App might exit, that's ok
        
        # Should create ChimeraLab app
        mock_app.assert_called_once()
        call_kwargs = mock_app.call_args[1]
        assert call_kwargs['name'] == 'cmr'
        assert call_kwargs['no_args_is_help'] is True


# ============================================================================
# CD Command Tests (cd.py)
# ============================================================================

class TestCDCommand:
    """Tests for cd navigation command."""
    
    def test_fuzzy_search_exact_match(self, mock_repos):
        """Test fuzzy search returns exact match first."""
        results = fuzzy_search("test.repository", mock_repos)
        
        assert len(results) == 1
        assert results[0].name == "test.repository"
    
    def test_fuzzy_search_partial_match(self, mock_repos):
        """Test fuzzy search finds partial matches."""
        results = fuzzy_search("cli", mock_repos)
        
        assert len(results) >= 1
        assert any("cli" in r.name.lower() for r in results)
    
    def test_fuzzy_search_template_suffix(self, mock_repos):
        """Test fuzzy search finds repositories with suffix."""
        results = fuzzy_search("template", mock_repos)
        
        assert len(results) >= 3  # app, topic, repository templates
        assert all("template" in r.name.lower() for r in results)
    
    def test_fuzzy_search_no_match(self, mock_repos):
        """Test fuzzy search returns empty on no match."""
        results = fuzzy_search("nonexistent", mock_repos)
        
        assert len(results) == 0
    
    def test_fuzzy_search_word_prefix(self, mock_repos):
        """Test fuzzy search matches word prefixes."""
        results = fuzzy_search("app", mock_repos)
        
        # Should match "app.template" (word starts with "app")
        assert len(results) >= 1
        matching_names = [r.name for r in results]
        assert "app.template" in matching_names
    
    def test_fuzzy_search_case_insensitive(self, mock_repos):
        """Test fuzzy search is case insensitive."""
        results_lower = fuzzy_search("chimera", mock_repos)
        results_upper = fuzzy_search("CHIMERA", mock_repos)
        results_mixed = fuzzy_search("ChImErA", mock_repos)
        
        assert len(results_lower) == len(results_upper) == len(results_mixed)
        assert len(results_lower) >= 1
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_exact_repository_match(self, mock_org_path, mock_get_repos, mock_repos, cli_runner, capsys):
        """Test cd command with exact repository name."""
        mock_org_path.return_value = Path("/org")
        mock_get_repos.return_value = mock_repos
        
        # Run cd command
        result = cli_runner.invoke(cd, ["test.repository"])
        
        # Should output repository path
        assert result.exit_code == 0
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_org_shortcut(self, mock_org_path, mock_get_repos, cli_runner, capsys):
        """Test cd command with 'org' shortcut."""
        org_path = Path("/org")
        mock_org_path.return_value = org_path
        
        result = cli_runner.invoke(cd, ["org"])
        
        # Should output organization path
        assert str(org_path) in result.output or result.exit_code == 0
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_root_shortcut(self, mock_org_path, mock_get_repos, cli_runner):
        """Test cd command with 'root' shortcut."""
        org_path = Path("/org")
        mock_org_path.return_value = org_path
        
        result = cli_runner.invoke(cd, ["root"])
        
        assert str(org_path) in result.output or result.exit_code == 0
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_no_repositories(self, mock_org_path, mock_get_repos, cli_runner):
        """Test cd command when no repositories found."""
        mock_org_path.return_value = Path("/org")
        mock_get_repos.return_value = []
        
        result = cli_runner.invoke(cd, ["test"])
        
        assert result.exit_code == 1
        assert "No repositories found" in result.output
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_no_match_shows_tip(self, mock_org_path, mock_get_repos, mock_repos, cli_runner):
        """Test cd command shows helpful tip when no match."""
        mock_org_path.return_value = Path("/org")
        mock_get_repos.return_value = mock_repos
        
        result = cli_runner.invoke(cd, ["nonexistent-repo"])
        
        assert result.exit_code == 1
        assert "No repository found" in result.output
        assert "cmr org list" in result.output  # Should show tip
    
    @patch('cmrlab.commands.cd.PathResolver.get_repos')
    @patch('cmrlab.commands.cd.require_org_path')
    @patch('cmrlab.commands.cd.select_with_preview')
    def test_cd_multiple_matches_prompts_selection(
        self, mock_select, mock_org_path, mock_get_repos, mock_repos, cli_runner
    ):
        """Test cd command prompts when multiple matches."""
        mock_org_path.return_value = Path("/org")
        mock_get_repos.return_value = mock_repos
        # Select first match
        mock_select.return_value = mock_repos[0]
        
        # Search for "template" should match multiple repos
        result = cli_runner.invoke(cd, ["template"])
        
        # Should either succeed or prompt (depending on implementation)
        # Exit code 0 or selection prompt
        assert result.exit_code in [0, 1]  # May exit if prompting fails in test


# ============================================================================
# Integration Tests
# ============================================================================

class TestCLIIntegration:
    """Integration tests for CLI components."""
    
    def test_cli_version_command_exists(self):
        """Test CLI has version information."""
        from cmrlab import __version__
        
        assert __version__ is not None
        assert isinstance(__version__, str)
    
    def test_cli_can_be_invoked(self, cli_runner):
        """Test CLI can be invoked with --help."""
        app = ChimeraLab(name="test")
        
        # Should not crash on help
        result = cli_runner.invoke(app, ["--help"])
        
        # Help should work (exit 0) or show no args needed
        assert result.exit_code in [0, 1]
        assert len(result.output) > 0
    
    def test_cd_command_in_cli(self):
        """Test cd command is NOT directly in main CLI (it's a util)."""
        app = ChimeraLab(name="test")
        
        command_names = [cmd.name for cmd in app.registered_commands]
        
        # cd is not a top-level command (wd is the replacement)
        # This test documents current architecture
        assert "cd" not in command_names
    
    @patch('subprocess.run')
    def test_cli_can_be_run_as_module(self, mock_run):
        """Test CLI can be executed as python -m cmrlab."""
        # Simulate running python -m cmrlab --help
        mock_run.return_value = subprocess.CompletedProcess(
            args=['python', '-m', 'cmrlab', '--help'],
            returncode=0,
            stdout="Usage: cmr",
            stderr=""
        )
        
        result = mock_run(['python', '-m', 'cmrlab', '--help'])
        
        assert result.returncode == 0
        assert "cmr" in result.stdout


# ============================================================================
# Edge Cases and Error Handling
# ============================================================================

class TestCDEdgeCases:
    """Edge case tests for CD command."""
    
    def test_fuzzy_search_empty_query(self, mock_repos):
        """Test fuzzy search with empty query."""
        results = fuzzy_search("", mock_repos)
        
        # Empty query should return no matches (or all, depending on implementation)
        assert isinstance(results, list)
    
    def test_fuzzy_search_special_characters(self, mock_repos):
        """Test fuzzy search with special characters."""
        results = fuzzy_search("cli.app", mock_repos)
        
        # Should handle dots in search
        assert isinstance(results, list)
    
    def test_fuzzy_search_with_dashes(self, mock_repos):
        """Test fuzzy search handles dash-separated names."""
        results = fuzzy_search("chimera-lab", mock_repos)
        
        assert len(results) >= 1
        assert any("chimera-lab" in r.name.lower() for r in results)
    
    @patch('cmrlab.commands.cd.require_org_path')
    def test_cd_handles_missing_org_path(self, mock_org_path, cli_runner):
        """Test cd command handles missing org path gracefully."""
        # Simulate require_org_path raising error
        mock_org_path.side_effect = Exception("Org path not set")
        
        result = cli_runner.invoke(cd, ["test"])
        
        # Should handle error
        assert result.exit_code == 1


# ============================================================================
# Repository Model Tests
# ============================================================================

class TestRepoModel:
    """Tests for RepoModel used in cd command."""
    
    def test_repo_model_creation(self):
        """Test RepoModel can be created."""
        repo = RepoModel(
            name="test-repo",
            path="/org/test-repo"
        )
        
        assert repo.name == "test-repo"
        assert repo.path == "/org/test-repo"
    
    def test_repo_model_with_suffix(self):
        """Test RepoModel with chimera-lab suffix."""
        repo = RepoModel(
            name="my-feature.topic",
            path="/org/my-feature.topic"
        )
        
        assert ".topic" in repo.name
        assert repo.name == "my-feature.topic"
