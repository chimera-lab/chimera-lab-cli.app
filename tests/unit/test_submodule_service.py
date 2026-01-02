"""Tests for cmrlab/services/submodule_service.py.

Comprehensive tests for SubmoduleService covering:
- Submodule discovery and listing
- Update operations (fetch, checkout, pull)
- Commit operations with optional push
- Status information retrieval
- Sync operations (update + commit + push)
- Error handling for git operations
"""

from pathlib import Path
from unittest.mock import MagicMock
import pytest

from cmrlab.services.submodule_service import SubmoduleService
from cmrlab.services.git_client import GitClient
from cmrlab.types.service_models import (
    SubmoduleInfo,
    SubmoduleUpdateResult,
    SubmoduleCommitResult,
    SubmoduleSyncResult,
)


@pytest.fixture
def mock_git_client():
    """Create a mock GitClient."""
    return MagicMock(spec=GitClient)


@pytest.fixture
def service(mock_git_client):
    """Create SubmoduleService with mock GitClient."""
    return SubmoduleService(mock_git_client)


class TestSubmoduleServiceInit:
    """Tests for SubmoduleService initialization."""
    
    def test_init_with_git_client(self, mock_git_client):
        """Test initialization with GitClient."""
        service = SubmoduleService(mock_git_client)
        assert service.git_client == mock_git_client


# ============================================================================
# List Submodules Tests
# ============================================================================

class TestListSubmodules:
    """Tests for list_submodules method."""
    
    def test_list_submodules_success(self, service, mock_git_client, tmp_path):
        """Test successfully listing submodules."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        # Mock git command to return submodule paths
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "submodule.sub1.path sub1\nsubmodule.sub2.path sub2"
        mock_git_client.run_git_command.return_value = mock_result
        
        result = service.list_submodules(repo_path)
        
        assert len(result) == 2
        assert Path("sub1") in result
        assert Path("sub2") in result
    
    def test_list_submodules_empty(self, service, mock_git_client, tmp_path):
        """Test listing submodules when none exist."""
        repo_path = tmp_path / "repo"
        
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_git_client.run_git_command.return_value = mock_result
        
        result = service.list_submodules(repo_path)
        
        assert result == []
    
    def test_list_submodules_git_error(self, service, mock_git_client, tmp_path):
        """Test listing submodules when git command fails."""
        repo_path = tmp_path / "repo"
        
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_git_client.run_git_command.return_value = mock_result
        
        result = service.list_submodules(repo_path)
        
        assert result == []
    
    def test_list_submodules_nested_paths(self, service, mock_git_client, tmp_path):
        """Test listing submodules with nested paths."""
        repo_path = tmp_path / "repo"
        
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = (
            "submodule.sub1.path src/sub1\n"
            "submodule.sub2.path deps/vendor/sub2"
        )
        mock_git_client.run_git_command.return_value = mock_result
        
        result = service.list_submodules(repo_path)
        
        assert len(result) == 2
        assert Path("src/sub1") in result
        assert Path("deps/vendor/sub2") in result
    
    def test_list_submodules_calls_git_correctly(self, service, mock_git_client, tmp_path):
        """Test that list_submodules calls git with correct arguments."""
        repo_path = tmp_path / "repo"
        
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_git_client.run_git_command.return_value = mock_result
        
        service.list_submodules(repo_path)
        
        mock_git_client.run_git_command.assert_called_once()
        call_args = mock_git_client.run_git_command.call_args[0][0]
        assert "-C" in call_args
        assert "config" in call_args
        assert "--file" in call_args
        assert ".gitmodules" in call_args


# ============================================================================
# Update Submodule Tests
# ============================================================================

class TestUpdateSubmodule:
    """Tests for update_submodule method."""
    
    def test_update_submodule_success(self, service, mock_git_client, tmp_path):
        """Test successfully updating a submodule."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # Mock successful git operations
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        result = service.update_submodule(repo_path, submodule_path)
        
        assert result.path == submodule_path
        assert result.status == "Updated"
        assert result.success is True
        
        # Should call git three times (fetch, checkout, pull)
        assert mock_git_client.run_git_command.call_count == 3
    
    def test_update_submodule_fetch_fails(self, service, mock_git_client, tmp_path):
        """Test update when fetch fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Network error"
        mock_git_client.run_git_command.return_value = mock_fail
        
        result = service.update_submodule(repo_path, submodule_path)
        
        assert result.success is False
        assert "Network error" in result.status
        # Should stop after first failure
        assert mock_git_client.run_git_command.call_count == 1
    
    def test_update_submodule_fetch_fails_no_stderr(self, service, mock_git_client, tmp_path):
        """Test update when fetch fails without stderr message."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = ""
        mock_git_client.run_git_command.return_value = mock_fail
        
        result = service.update_submodule(repo_path, submodule_path)
        
        assert result.success is False
        assert "fetch failed" in result.status
    
    def test_update_submodule_checkout_fails(self, service, mock_git_client, tmp_path):
        """Test update when checkout fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # First call (fetch) succeeds
        mock_success = MagicMock()
        mock_success.returncode = 0
        
        # Second call (checkout) fails
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Branch not found"
        
        mock_git_client.run_git_command.side_effect = [mock_success, mock_fail]
        
        result = service.update_submodule(repo_path, submodule_path)
        
        assert result.success is False
        assert "Branch not found" in result.status
    
    def test_update_submodule_pull_fails(self, service, mock_git_client, tmp_path):
        """Test update when pull fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # First two calls succeed, third fails
        mock_success = MagicMock()
        mock_success.returncode = 0
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Merge conflict"
        
        mock_git_client.run_git_command.side_effect = [mock_success, mock_success, mock_fail]
        
        result = service.update_submodule(repo_path, submodule_path)
        
        assert result.success is False
        assert "Merge conflict" in result.status
    
    def test_update_submodule_uses_correct_cwd(self, service, mock_git_client, tmp_path):
        """Test that update uses correct working directory."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_git_client.run_git_command.return_value = mock_success
        
        service.update_submodule(repo_path, submodule_path)
        
        # Check that cwd parameter is passed correctly
        calls = mock_git_client.run_git_command.call_args_list
        for call in calls:
            assert call.kwargs.get("cwd") == repo_path / submodule_path


# ============================================================================
# Commit Submodule Tests
# ============================================================================

class TestCommitSubmodule:
    """Tests for commit_submodule method."""
    
    def test_commit_submodule_success(self, service, mock_git_client, tmp_path):
        """Test successfully committing a submodule."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        message = "Update submodule"
        
        # Mock all git operations to succeed
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        result = service.commit_submodule(repo_path, submodule_path, message)
        
        assert result.path == submodule_path
        assert result.status == "Committed"
        assert result.success is True
        assert result.pushed is False
    
    def test_commit_submodule_with_push(self, service, mock_git_client, tmp_path):
        """Test committing and pushing a submodule."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        message = "Update submodule"
        
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        result = service.commit_submodule(repo_path, submodule_path, message, push=True)
        
        assert result.path == submodule_path
        assert result.status == "Committed & pushed"
        assert result.success is True
        assert result.pushed is True
        
        # Should call git 6 times (status, checkout, add, commit, push)
        assert mock_git_client.run_git_command.call_count == 5
    
    def test_commit_submodule_status_check_fails(self, service, mock_git_client, tmp_path):
        """Test commit when status check fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Not a git repository"
        mock_git_client.run_git_command.return_value = mock_fail
        
        result = service.commit_submodule(repo_path, submodule_path, "msg")
        
        assert result.success is False
        assert "Not a git repository" in result.status
    
    def test_commit_submodule_clean_repository(self, service, mock_git_client, tmp_path):
        """Test commit when repository is clean."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # Status returns empty (no changes)
        mock_clean = MagicMock()
        mock_clean.returncode = 0
        mock_clean.stdout = ""
        mock_clean.stderr = ""
        
        mock_git_client.run_git_command.return_value = mock_clean
        
        result = service.commit_submodule(repo_path, submodule_path, "msg")
        
        assert result.status == "Clean"
        assert result.success is True
        # Should stop after status check
        assert mock_git_client.run_git_command.call_count == 1
    
    def test_commit_submodule_checkout_fails(self, service, mock_git_client, tmp_path):
        """Test commit when checkout fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # Status succeeds, checkout fails
        mock_status = MagicMock()
        mock_status.returncode = 0
        mock_status.stdout = "M file.txt"
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Branch not found"
        
        mock_git_client.run_git_command.side_effect = [mock_status, mock_fail]
        
        result = service.commit_submodule(repo_path, submodule_path, "msg")
        
        assert result.success is False
        assert "Branch not found" in result.status
    
    def test_commit_submodule_commit_fails_with_nothing_to_commit(self, service, mock_git_client, tmp_path):
        """Test commit when commit fails with 'nothing to commit' message."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_status = MagicMock()
        mock_status.returncode = 0
        mock_status.stdout = "M file.txt"
        
        mock_checkout = MagicMock()
        mock_checkout.returncode = 0
        
        mock_add = MagicMock()
        mock_add.returncode = 0
        
        mock_commit = MagicMock()
        mock_commit.returncode = 1
        mock_commit.stderr = "nothing to commit"
        
        mock_git_client.run_git_command.side_effect = [
            mock_status,
            mock_checkout,
            mock_add,
            mock_commit
        ]
        
        result = service.commit_submodule(repo_path, submodule_path, "msg")
        
        assert result.status == "Clean"
        assert result.success is True
    
    def test_commit_submodule_push_fails(self, service, mock_git_client, tmp_path):
        """Test commit with push when push fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # First 4 calls succeed
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        
        # Push fails
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Permission denied"
        
        mock_git_client.run_git_command.side_effect = [
            mock_success,
            mock_success,
            mock_success,
            mock_success,
            mock_fail
        ]
        
        result = service.commit_submodule(repo_path, submodule_path, "msg", push=True)
        
        assert result.success is False
        assert "Permission denied" in result.status
        assert result.pushed is False


# ============================================================================
# Get Submodule Status Tests
# ============================================================================

class TestGetSubmoduleStatus:
    """Tests for get_submodule_status method."""
    
    def test_get_submodule_status_success(self, service, mock_git_client, tmp_path):
        """Test getting submodule status successfully."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # Mock git commands
        results = [
            MagicMock(returncode=0, stdout="main"),  # branch
            MagicMock(returncode=0, stdout="abc1234"),  # commit
            MagicMock(returncode=0, stdout=""),  # status (clean)
            MagicMock(returncode=0, stdout="2 5"),  # ahead/behind
        ]
        mock_git_client.run_git_command.side_effect = results
        
        result = service.get_submodule_status(repo_path, submodule_path)
        
        assert result.path == submodule_path
        assert result.branch == "main"
        assert result.commit == "abc1234"
        assert result.dirty is False
        assert result.ahead == 5
        assert result.behind == 2
        assert result.error == ""
    
    def test_get_submodule_status_branch_fails(self, service, mock_git_client, tmp_path):
        """Test status when branch check fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "fatal: not a git repository"
        mock_git_client.run_git_command.return_value = mock_fail
        
        result = service.get_submodule_status(repo_path, submodule_path)
        
        assert result.branch == "?"
        assert result.commit == "?"
        assert "not a git repository" in result.error
    
    def test_get_submodule_status_dirty(self, service, mock_git_client, tmp_path):
        """Test status when submodule has uncommitted changes."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        results = [
            MagicMock(returncode=0, stdout="main"),  # branch
            MagicMock(returncode=0, stdout="abc1234"),  # commit
            MagicMock(returncode=0, stdout="M file.txt"),  # status (dirty)
            MagicMock(returncode=0, stdout="1 2"),  # ahead/behind
        ]
        mock_git_client.run_git_command.side_effect = results
        
        result = service.get_submodule_status(repo_path, submodule_path)
        
        assert result.dirty is True
    
    def test_get_submodule_status_default_values(self, service, mock_git_client, tmp_path):
        """Test status with default values for ahead/behind."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # ahead/behind returns empty or invalid
        results = [
            MagicMock(returncode=0, stdout="main"),
            MagicMock(returncode=0, stdout="abc1234"),
            MagicMock(returncode=0, stdout=""),
            MagicMock(returncode=1, stdout=""),  # ahead/behind fails
        ]
        mock_git_client.run_git_command.side_effect = results
        
        result = service.get_submodule_status(repo_path, submodule_path)
        
        assert result.ahead == 0
        assert result.behind == 0
    
    def test_get_submodule_status_invalid_numbers(self, service, mock_git_client, tmp_path):
        """Test status with invalid ahead/behind numbers."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        results = [
            MagicMock(returncode=0, stdout="main"),
            MagicMock(returncode=0, stdout="abc1234"),
            MagicMock(returncode=0, stdout=""),
            MagicMock(returncode=0, stdout="abc def"),  # invalid numbers
        ]
        mock_git_client.run_git_command.side_effect = results
        
        result = service.get_submodule_status(repo_path, submodule_path)
        
        assert result.ahead == 0
        assert result.behind == 0


# ============================================================================
# Sync Submodule Tests
# ============================================================================

class TestSyncSubmodule:
    """Tests for sync_submodule method."""
    
    def test_sync_submodule_success(self, service, mock_git_client, tmp_path):
        """Test successfully syncing a submodule."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        message = "Sync submodule"
        
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        result = service.sync_submodule(repo_path, submodule_path, message)
        
        assert result.path == submodule_path
        assert result.success is True
        assert result.update_status == "Updated"
        assert result.commit_status == "Committed & pushed"
    
    def test_sync_submodule_update_fails(self, service, mock_git_client, tmp_path):
        """Test sync when update fails."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        mock_fail = MagicMock()
        mock_fail.returncode = 1
        mock_fail.stderr = "Network error"
        mock_git_client.run_git_command.return_value = mock_fail
        
        result = service.sync_submodule(repo_path, submodule_path, "Sync")
        
        # Update fails, so sync should fail
        assert result.success is False
    
    def test_sync_submodule_combines_results(self, service, mock_git_client, tmp_path):
        """Test that sync combines update and commit results."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        message = "Sync"
        
        # Mock successful operations
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        result = service.sync_submodule(repo_path, submodule_path, message)
        
        # Should have results from both update and commit
        assert result.update_status == "Updated"
        assert result.commit_status == "Committed & pushed"
        assert result.success is True


# ============================================================================
# Integration Tests
# ============================================================================

class TestSubmoduleServiceIntegration:
    """Integration tests for SubmoduleService."""
    
    def test_update_and_commit_workflow(self, service, mock_git_client, tmp_path):
        """Test complete update and commit workflow."""
        repo_path = tmp_path / "repo"
        submodule_path = Path("sub1")
        
        # Mock all operations
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "M file.txt"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        # Update
        update_result = service.update_submodule(repo_path, submodule_path)
        assert update_result.success is True
        
        # Commit
        commit_result = service.commit_submodule(repo_path, submodule_path, "msg")
        assert commit_result.success is True
    
    def test_multiple_submodules(self, service, mock_git_client, tmp_path):
        """Test operations on multiple submodules."""
        repo_path = tmp_path / "repo"
        submodules = [Path("sub1"), Path("sub2"), Path("sub3")]
        
        mock_success = MagicMock()
        mock_success.returncode = 0
        mock_success.stdout = "submodule.sub1.path sub1\nsubmodule.sub2.path sub2\nsubmodule.sub3.path sub3"
        mock_success.stderr = ""
        mock_git_client.run_git_command.return_value = mock_success
        
        # List submodules
        results = service.list_submodules(repo_path)
        assert len(results) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
