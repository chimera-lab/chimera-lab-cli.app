"""Unit tests for GitHub backend implementations.

Tests both GitHubCLIBackend and GitHubAPIBackend to ensure:
- Proper initialization and authentication
- Issue operations (list, create, update)
- Label operations (list, create, update, delete)
- Milestone operations (list, create, update, delete)
- Error handling and fallback mechanisms
- Backend selection logic
"""

import subprocess
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import os

import pytest
import requests

from cmrlab.services.backends.github_cli_backend import (
    GitHubCLIBackend,
    GitHubCLIError,
    GitHubCLINotAuthenticatedError
)
from cmrlab.services.backends.github_api_backend import (
    GitHubAPIBackend,
    GitHubAPIError
)
from cmrlab.services.github_operations_service import get_github_backend


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_repo_path(tmp_path):
    """Create a temporary repository path."""
    repo = tmp_path / "test-repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    return repo


@pytest.fixture
def mock_gh_auth():
    """Mock successful gh auth status."""
    with patch('subprocess.run') as mock_run:
        # Simulate successful auth check
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="✓ Logged in to github.com",
            stderr=""
        )
        yield mock_run


@pytest.fixture
def mock_git_client():
    """Mock GitClient for API backend."""
    with patch('cmrlab.services.backends.github_api_backend.GitClient') as mock:
        client = Mock()
        client.get_remote_url.return_value = "git@github.com:test-owner/test-repo.git"
        client.get_repo_info.return_value = {"owner": "test-owner", "repo": "test-repo"}
        mock.return_value = client
        yield client


# ============================================================================
# GitHubCLIBackend Tests
# ============================================================================

class TestGitHubCLIBackend:
    """Tests for GitHub CLI backend."""
    
    def test_init_success(self, mock_repo_path, mock_gh_auth):
        """Test successful CLI backend initialization."""
        backend = GitHubCLIBackend(mock_repo_path)
        
        assert backend.repo_path == mock_repo_path
        # Verify auth check was called
        mock_gh_auth.assert_called_once()
        args = mock_gh_auth.call_args[0][0]
        assert args == ["gh", "auth", "status"]
    
    def test_init_not_authenticated(self, mock_repo_path):
        """Test initialization fails when not authenticated."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=1,
                stdout="",
                stderr="You are not logged in"
            )
            
            with pytest.raises(GitHubCLINotAuthenticatedError) as exc_info:
                GitHubCLIBackend(mock_repo_path)
            
            assert "gh auth login" in str(exc_info.value)
    
    def test_list_issues(self, mock_repo_path, mock_gh_auth):
        """Test listing issues via gh CLI."""
        with patch('subprocess.run') as mock_run:
            # First call: auth check (success)
            # Second call: list issues
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=0,
                    stdout=json.dumps([
                        {
                            "number": 1,
                            "title": "Test Issue",
                            "state": "open",
                            "labels": [{"name": "bug"}]
                        }
                    ]),
                    stderr=""
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            issues = backend.list_issues(state="open")
            
            assert len(issues) == 1
            assert issues[0]["number"] == 1
            assert issues[0]["title"] == "Test Issue"
            assert issues[0]["state"] == "open"
    
    def test_list_issues_with_labels(self, mock_repo_path, mock_gh_auth):
        """Test listing issues filtered by labels."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=0,
                    stdout=json.dumps([
                        {
                            "number": 2,
                            "title": "Bug Issue",
                            "state": "open",
                            "labels": [{"name": "bug"}, {"name": "urgent"}]
                        }
                    ]),
                    stderr=""
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            issues = backend.list_issues(state="open", labels=["bug", "urgent"])
            
            assert len(issues) == 1
            assert issues[0]["title"] == "Bug Issue"
    
    def test_create_issue(self, mock_repo_path, mock_gh_auth):
        """Test creating issue via gh CLI."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=0,
                    stdout=json.dumps({
                        "number": 42,
                        "title": "New Issue",
                        "state": "open"
                    }),
                    stderr=""
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            issue = backend.create_issue(
                title="New Issue",
                body="Issue description",
                labels=["bug", "help wanted"]
            )
            
            assert issue["number"] == 42
            assert issue["title"] == "New Issue"
            
            # Verify gh issue create was called with correct args
            create_call = mock_run.call_args_list[1]
            args = create_call[0][0]
            assert args[0] == "gh"
            assert "issue" in args
            assert "create" in args
    
    def test_list_labels(self, mock_repo_path, mock_gh_auth):
        """Test listing labels via gh CLI."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=0,
                    stdout=json.dumps([
                        {"name": "bug", "color": "d73a4a", "description": "Bug label"},
                        {"name": "feature", "color": "a2eeef", "description": "Feature request"}
                    ]),
                    stderr=""
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            labels = backend.list_labels()
            
            assert len(labels) == 2
            assert labels[0]["name"] == "bug"
            assert labels[1]["name"] == "feature"
    
    def test_cli_error_handling(self, mock_repo_path, mock_gh_auth):
        """Test error handling when gh command fails."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=1,
                    stdout="",
                    stderr="HTTP 404: Not Found"
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            
            with pytest.raises(GitHubCLIError) as exc_info:
                backend.list_issues()
            
            assert "HTTP 404" in str(exc_info.value)


# ============================================================================
# GitHubAPIBackend Tests
# ============================================================================

class TestGitHubAPIBackend:
    """Tests for GitHub API backend."""
    
    def test_init_success(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test successful API backend initialization."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        backend = GitHubAPIBackend(mock_repo_path)
        
        assert backend.repo_path == mock_repo_path
        assert backend.token == "ghp_test_token"
        assert "Authorization" in backend.headers
        assert backend.owner == "test-owner"
        assert backend.repo == "test-repo"
    
    def test_init_missing_token(self, mock_repo_path):
        """Test initialization fails without token."""
        with pytest.raises(ValueError) as exc_info:
            GitHubAPIBackend(mock_repo_path)
        
        assert "CHIMERA_LAB_CLI_GITHUB_API" in str(exc_info.value)
    
    def test_list_issues(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test listing issues via REST API."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            # Setup responses
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {
                    "number": 1,
                    "title": "Test Issue",
                    "state": "open",
                    "labels": [{"name": "bug"}]
                }
            ]
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            issues = backend.list_issues(state="open")
            
            assert len(issues) == 1
            assert issues[0]["number"] == 1
            assert issues[0]["title"] == "Test Issue"
            
            # Verify API call was made correctly
            mock_request.assert_called()
            call_kwargs = mock_request.call_args[1]
            assert "Authorization" in call_kwargs["headers"]
            assert call_kwargs["params"]["state"] == "open"
    
    def test_create_issue(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test creating issue via REST API."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "number": 42,
                "title": "New Issue",
                "state": "open"
            }
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            issue = backend.create_issue(
                title="New Issue",
                body="Description",
                labels=["bug"]
            )
            
            assert issue["number"] == 42
            assert issue["title"] == "New Issue"
            
            # Verify POST request was made
            mock_request.assert_called()
            call_args = mock_request.call_args
            assert call_args[1]["method"] == "POST"
            assert "title" in call_args[1]["json"]
    
    def test_list_labels(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test listing labels via REST API."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {"name": "bug", "color": "d73a4a", "description": "Bug label"},
                {"name": "feature", "color": "a2eeef", "description": "Feature"}
            ]
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            labels = backend.list_labels()
            
            assert len(labels) == 2
            assert labels[0]["name"] == "bug"
    
    def test_delete_label(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test deleting label via REST API."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 204  # No Content
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            result = backend.delete_label("old-label")
            
            # 204 responses should return None or empty dict
            assert result is None or result == {}
            
            # Verify DELETE request
            call_args = mock_request.call_args
            assert call_args[1]["method"] == "DELETE"
    
    def test_rate_limit_handling(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test handling of API rate limit errors."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 429
            mock_response.raise_for_status.side_effect = requests.HTTPError()
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            
            with pytest.raises(GitHubAPIError):
                backend.list_issues()
    
    def test_not_found_error(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test handling of 404 errors."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 404
            mock_response.raise_for_status.side_effect = requests.HTTPError()
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            
            with pytest.raises(GitHubAPIError):
                backend.list_issues()


# ============================================================================
# Backend Selection Tests
# ============================================================================

class TestBackendSelection:
    """Tests for get_github_backend() factory function."""
    
    def test_prefer_cli_backend(self, mock_repo_path):
        """Test that CLI backend is preferred when available."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="✓ Logged in",
                stderr=""
            )
            
            backend = get_github_backend(mock_repo_path)
            
            assert isinstance(backend, GitHubCLIBackend)
    
    def test_fallback_to_api_backend(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test fallback to API backend when CLI not available."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('subprocess.run') as mock_run:
            # Simulate gh not authenticated
            mock_run.return_value = MagicMock(
                returncode=1,
                stdout="",
                stderr="Not logged in"
            )
            
            backend = get_github_backend(mock_repo_path)
            
            assert isinstance(backend, GitHubAPIBackend)
    
    def test_force_cli_backend_via_env(self, mock_repo_path, monkeypatch):
        """Test forcing CLI backend via environment variable."""
        monkeypatch.setenv("CHIMERA_LAB_GITHUB_BACKEND", "cli")
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="",
                stderr=""
            )
            
            backend = get_github_backend(mock_repo_path)
            
            assert isinstance(backend, GitHubCLIBackend)
    
    def test_force_api_backend_via_env(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test forcing API backend via environment variable."""
        monkeypatch.setenv("CHIMERA_LAB_GITHUB_BACKEND", "api")
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        backend = get_github_backend(mock_repo_path)
        
        assert isinstance(backend, GitHubAPIBackend)
    
    def test_error_when_no_backend_available(self, mock_repo_path):
        """Test error when neither backend is available."""
        with patch('subprocess.run') as mock_run:
            # gh not authenticated
            mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="")
            
            # No API token set
            with pytest.raises(RuntimeError) as exc_info:
                get_github_backend(mock_repo_path)
            
            assert "No GitHub backend available" in str(exc_info.value)


# ============================================================================
# Integration Tests (Milestone Operations)
# ============================================================================

class TestMilestoneOperations:
    """Test milestone operations across both backends."""
    
    def test_list_milestones_cli(self, mock_repo_path, mock_gh_auth):
        """Test listing milestones via CLI."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                MagicMock(returncode=0, stdout="", stderr=""),  # auth
                MagicMock(
                    returncode=0,
                    stdout=json.dumps([
                        {
                            "number": 1,
                            "title": "v1.0",
                            "state": "open",
                            "open_issues": 5,
                            "closed_issues": 10
                        }
                    ]),
                    stderr=""
                )
            ]
            
            backend = GitHubCLIBackend(mock_repo_path)
            milestones = backend.list_milestones(state="open")
            
            assert len(milestones) == 1
            assert milestones[0]["title"] == "v1.0"
    
    def test_create_milestone_api(self, mock_repo_path, mock_git_client, monkeypatch):
        """Test creating milestone via API."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", "ghp_test_token")
        
        with patch('requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "number": 1,
                "title": "v2.0",
                "state": "open"
            }
            mock_request.return_value = mock_response
            
            backend = GitHubAPIBackend(mock_repo_path)
            milestone = backend.create_milestone(
                title="v2.0",
                description="Version 2.0 release"
            )
            
            assert milestone["number"] == 1
            assert milestone["title"] == "v2.0"
