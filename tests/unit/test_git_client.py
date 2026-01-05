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


def test_git_client_get_remote_url_success():
    """Test getting remote URL successfully."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=0,
            stdout="https://github.com/chimera-lab/cli.app.git\n",
            stderr=""
        )
        
        url = client.get_remote_url(Path("/tmp/repo"))
        
        assert url == "https://github.com/chimera-lab/cli.app.git"


def test_git_client_get_remote_url_not_found():
    """Test getting remote URL when no remote exists."""
    client = GitClient()
    
    with patch('subprocess.run') as mock_run:
        mock_run.return_value = Mock(
            returncode=128,
            stdout="",
            stderr="fatal: No such remote 'origin'"
        )
        
        url = client.get_remote_url(Path("/tmp/repo"))
        
        assert url is None


def test_git_client_extract_owner_repo_https():
    """Test extracting owner/repo from HTTPS URL."""
    client = GitClient()
    
    url = "https://github.com/chimera-lab/cli.app.git"
    result = client.extract_owner_repo(url)
    
    assert result == ("chimera-lab", "cli")


def test_git_client_extract_owner_repo_ssh():
    """Test extracting owner/repo from SSH URL."""
    client = GitClient()
    
    url = "git@github.com:chimera-lab/cli.app.git"
    result = client.extract_owner_repo(url)
    
    assert result == ("chimera-lab", "cli")


def test_git_client_extract_owner_repo_no_git_suffix():
    """Test extracting owner/repo from URL without .git suffix."""
    client = GitClient()
    
    url = "https://github.com/chimera-lab/cli.app"
    result = client.extract_owner_repo(url)
    
    assert result == ("chimera-lab", "cli")


def test_git_client_extract_owner_repo_invalid_url():
    """Test extracting owner/repo from invalid URL."""
    client = GitClient()
    
    url = "not-a-valid-url"
    result = client.extract_owner_repo(url)
    
    assert result is None


def test_git_client_extract_owner_repo_empty():
    """Test extracting owner/repo from empty string."""
    client = GitClient()
    
    result = client.extract_owner_repo("")
    
    assert result is None


def test_git_client_extract_owner_repo_none():
    """Test extracting owner/repo from None."""
    client = GitClient()
    
    result = client.extract_owner_repo(None)
    
    assert result is None


def test_git_client_get_repo_info_success():
    """Test getting comprehensive repo info."""
    client = GitClient()
    repo_path = Path("/tmp/repo")
    
    # Mock is_git_repository, get_remote_url
    with patch.object(client, 'is_git_repository', return_value=True):
        with patch.object(client, 'get_remote_url', return_value="https://github.com/chimera-lab/cli.app.git"):
            info = client.get_repo_info(repo_path)
    
    assert info is not None
    assert info["owner"] == "chimera-lab"
    assert info["repo"] == "cli"
    assert info["remote_url"] == "https://github.com/chimera-lab/cli.app.git"


def test_git_client_get_repo_info_not_git_repo():
    """Test get_repo_info on non-git directory."""
    client = GitClient()
    
    with patch.object(client, 'is_git_repository', return_value=False):
        info = client.get_repo_info(Path("/tmp/notrepo"))
    
    assert info is None


def test_git_client_get_repo_info_no_remote():
    """Test get_repo_info when no remote URL exists."""
    client = GitClient()
    
    with patch.object(client, 'is_git_repository', return_value=True):
        with patch.object(client, 'get_remote_url', return_value=None):
            info = client.get_repo_info(Path("/tmp/repo"))
    
    assert info is None


def test_git_client_get_repo_info_invalid_url():
    """Test get_repo_info with unparseable remote URL."""
    client = GitClient()
    
    with patch.object(client, 'is_git_repository', return_value=True):
        with patch.object(client, 'get_remote_url', return_value="invalid-url"):
            info = client.get_repo_info(Path("/tmp/repo"))
    
    assert info is None
