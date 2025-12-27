"""Unit tests for GitClient service.

Demonstrates testability with mock subprocess calls.
"""

from pathlib import Path
from unittest.mock import Mock, patch
import pytest

from cmrlab.services.git_client import GitClient
from cmrlab.types.service_models import GitCommandResult


def test_git_client_run_git_command_success():
    """Test successful git command execution."""
    client = GitClient()
    
    # Mock subprocess.run
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=0,
            stdout="output",
            stderr=""
        )
        
        result = client.run_git_command(["status"], cwd=Path("/tmp"))
        
        assert result.success
        assert result.returncode == 0
        assert result.stdout == "output"
        assert not result.timeout


def test_git_client_run_git_command_failure():
    """Test failed git command execution."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="error message"
        )
        
        result = client.run_git_command(["status"], cwd=Path("/tmp"))
        
        assert not result.success
        assert result.returncode == 1
        assert result.stderr == "error message"


def test_git_client_is_git_repository_true():
    """Test detecting git repository."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=0,
            stdout=".git\n",
            stderr=""
        )
        
        is_repo = client.is_git_repository(Path("/tmp/repo"))
        
        assert is_repo is True


def test_git_client_is_git_repository_false():
    """Test detecting non-git directory."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=128,
            stdout="",
            stderr="fatal: not a git repository"
        )
        
        is_repo = client.is_git_repository(Path("/tmp/notrepo"))
        
        assert is_repo is False


def test_git_client_get_config():
    """Test getting git config value."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=0,
            stdout="template.topic\n",
            stderr=""
        )
        
        value = client.get_config("template.name", Path("/tmp/repo"))
        
        assert value == "template.topic"


def test_git_client_get_config_not_found():
    """Test getting non-existent git config value."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=1,
            stdout="",
            stderr=""
        )
        
        value = client.get_config("nonexistent.key", Path("/tmp/repo"))
        
        assert value is None
