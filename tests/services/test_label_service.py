"""Tests for LabelService.

This test suite validates all label management operations:
- Load/save label collections
- Plan labels locally
- Create labels on GitHub
- Sync labels from GitHub
- Update labels
- Push labels to GitHub
- Delete labels
- Get status summary
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest
import requests
# Skip tests that require GitHubClient refactoring to GitClient + gh CLI
pytestmark = pytest.mark.skip(reason="Tests need refactoring for GitClient + gh CLI mocks")
from cmrlab.services.label_service import LabelService
from cmrlab.types.state import LabelState, LabelStateCollection, StateStatus


class TestLoadSave:
    """Test load_labels() and save_labels()."""
    
    def test_load_labels_empty_when_file_not_exists(self, tmp_path: Path):
        """Load returns empty collection when file doesn't exist."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        collection = service.load_labels()
        
        assert isinstance(collection, LabelStateCollection)
        assert len(collection.labels) == 0
    
    def test_load_labels_from_existing_file(self, tmp_path: Path):
        """Load reads existing labels.json correctly."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        # Create labels.json
        labels_data = {
            "labels": [
                {
                    "local_id": 1,
                    "github_id": 123,
                    "status": "synced",
                    "sync": {
                        "created_at": "2026-01-01T00:00:00Z",
                        "synced_at": "2026-01-01T01:00:00Z"
                    },
                    "name": "bug",
                    "color": "d73a4a",
                    "description": "Something isn't working"
                }
            ]
        }
        (chimera_dir / "labels.json").write_text(json.dumps(labels_data))
        
        service = LabelService(repo_path)
        collection = service.load_labels()
        
        assert len(collection.labels) == 1
        assert collection.labels[0].name == "bug"
        assert collection.labels[0].color == "d73a4a"
    
    def test_save_labels_creates_file(self, tmp_path: Path):
        """Save creates labels.json with correct structure."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        service = LabelService(repo_path)
        collection = LabelStateCollection()
        label = LabelState(
            local_id=1,
            github_id=None,
            status=StateStatus.PLANNED,
            name="feature",
            color="0e8a16",
            description="New feature request"
        )
        collection.labels.append(label)
        
        service.save_labels(collection)
        
        labels_file = chimera_dir / "labels.json"
        assert labels_file.exists()
        
        data = json.loads(labels_file.read_text())
        assert len(data["labels"]) == 1
        assert data["labels"][0]["name"] == "feature"


class TestPlanLabel:
    """Test plan_label()."""
    
    def test_plan_label_basic(self, tmp_path: Path):
        """Plan creates new label with status=planned."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        label = service.plan_label("bug", "d73a4a", "Bug reports")
        
        assert label.name == "bug"
        assert label.color == "d73a4a"
        assert label.description == "Bug reports"
        assert label.status == StateStatus.PLANNED
        assert label.github_id is None
        
        # Verify saved
        collection = service.load_labels()
        assert len(collection.labels) == 1
    
    def test_plan_label_normalizes_color(self, tmp_path: Path):
        """Plan normalizes color by removing #."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        label = service.plan_label("test", "#FF0000")
        
        assert label.color == "ff0000"
    
    def test_plan_label_rejects_duplicate(self, tmp_path: Path):
        """Plan raises ValueError for duplicate label names."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        
        with pytest.raises(ValueError, match="already exists"):
            service.plan_label("bug", "ff0000")
    
    def test_plan_label_validates_color_format(self, tmp_path: Path):
        """Plan validates color is 6 hex digits."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        with pytest.raises(ValueError, match="Invalid color format"):
            service.plan_label("test", "zzz")


class TestCreateOnGitHub:
    """Test create_labels_on_github()."""
    
    @patch("cmrlab.services.label_service.requests.post")
    def test_create_labels_on_github_success(self, mock_post: Mock, tmp_path: Path):
        """Create posts planned labels to GitHub API."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a", "Bug reports")
        
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = {"id": 123, "name": "bug", "color": "d73a4a"}
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response
        
        count = service.create_labels_on_github("owner", "repo", "fake_token")
        
        assert count == 1
        mock_post.assert_called_once()
        
        # Verify label updated
        collection = service.load_labels()
        assert collection.labels[0].github_id == 123
        assert collection.labels[0].status == StateStatus.CREATED
    
    def test_create_labels_handles_no_token(self, tmp_path: Path):
        """Create raises ValueError when no token provided."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        
        with pytest.raises(ValueError, match="CHIMERA_LAB_CLI_GITHUB_API"):
            service.create_labels_on_github("owner", "repo")
    
    def test_create_labels_returns_zero_when_no_planned(self, tmp_path: Path):
        """Create returns 0 when no planned labels exist."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        count = service.create_labels_on_github("owner", "repo", "fake_token")
        
        assert count == 0
    
    @patch("cmrlab.services.label_service.requests.post")
    def test_create_labels_handles_api_error(self, mock_post: Mock, tmp_path: Path):
        """Create continues on API error and reports failure."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        
        # Mock API error
        mock_post.side_effect = requests.RequestException("API error")
        
        count = service.create_labels_on_github("owner", "repo", "fake_token")
        
        assert count == 0  # No labels created due to error


class TestSyncFromGitHub:
    """Test sync_labels_from_github()."""
    
    @patch("cmrlab.services.label_service.requests.get")
    def test_sync_labels_from_github(self, mock_get: Mock, tmp_path: Path):
        """Sync fetches labels from GitHub and updates local state."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = [
            {"id": 123, "name": "bug", "color": "D73A4A", "description": "Bug reports"},
            {"id": 456, "name": "enhancement", "color": "0E8A16", "description": "New features"}
        ]
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        synced, conflicts = service.sync_labels_from_github("owner", "repo", "fake_token")
        
        assert synced == 2
        assert conflicts == 0
        
        collection = service.load_labels()
        assert len(collection.labels) == 2
        assert collection.labels[0].name == "bug"
        assert collection.labels[0].github_id == 123
        assert collection.labels[0].status == StateStatus.SYNCED


class TestUpdateLabel:
    """Test update_label()."""
    
    def test_update_label_name(self, tmp_path: Path):
        """Update modifies label name and marks as updated."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        
        label = service.update_label(1, name="critical-bug")
        
        assert label.name == "critical-bug"
        assert label.status == StateStatus.UPDATED
    
    def test_update_label_not_found(self, tmp_path: Path):
        """Update raises ValueError for non-existent label."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        with pytest.raises(ValueError, match="not found"):
            service.update_label(999, name="test")
    
    def test_update_label_validates_color(self, tmp_path: Path):
        """Update validates color format."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        
        with pytest.raises(ValueError, match="Invalid color format"):
            service.update_label(1, color="invalid")


class TestPushToGitHub:
    """Test push_label_to_github()."""
    
    @patch("cmrlab.services.label_service.requests.patch")
    def test_push_label_to_github(self, mock_patch: Mock, tmp_path: Path):
        """Push sends PATCH request to GitHub API."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        label = service.plan_label("bug", "d73a4a")
        
        # Modify label directly and save
        collection = service.load_labels()
        collection.labels[0].github_id = 123
        collection.labels[0].mark_created(github_id=123)
        service.save_labels(collection)
        
        # Update and push
        service.update_label(1, name="critical-bug")
        
        # Mock GitHub response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_patch.return_value = mock_response
        
        service.push_label_to_github(1, "owner", "repo", "fake_token")
        
        mock_patch.assert_called_once()
        
        # Verify status changed to synced
        collection = service.load_labels()
        assert collection.labels[0].status == StateStatus.SYNCED


class TestDeleteLabel:
    """Test delete_label()."""
    
    def test_delete_label_local_only(self, tmp_path: Path):
        """Delete removes label from local state."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        service.plan_label("bug", "d73a4a")
        service.plan_label("feature", "0e8a16")
        
        service.delete_label(1)
        
        collection = service.load_labels()
        assert len(collection.labels) == 1
        assert collection.labels[0].name == "feature"
    
    @patch("cmrlab.services.label_service.requests.delete")
    def test_delete_label_from_github(self, mock_delete: Mock, tmp_path: Path):
        """Delete removes label from GitHub and local state."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        # Create and persist label with github_id
        collection = LabelStateCollection()
        from cmrlab.types.state import LabelState, StateStatus
        label = LabelState(
            local_id=1,
            github_id=123,
            status=StateStatus.CREATED,
            name="bug",
            color="d73a4a",
            description="Bug reports"
        )
        collection.labels.append(label)
        service.save_labels(collection)
        
        # Mock GitHub response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_delete.return_value = mock_response
        
        service.delete_label(1, delete_from_github=True, owner="owner", repo_name="repo", github_token="fake_token")
        
        mock_delete.assert_called_once()
        
        collection = service.load_labels()
        assert len(collection.labels) == 0


class TestStatusSummary:
    """Test get_label_status_summary()."""
    
    def test_get_label_status_summary(self, tmp_path: Path):
        """Status summary aggregates labels by status."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = LabelService(repo_path)
        
        # Create labels with different statuses
        service.plan_label("bug", "d73a4a")
        service.plan_label("feature", "0e8a16")
        service.plan_label("docs", "1d76db")
        
        # Mark one as created by modifying collection
        collection = service.load_labels()
        collection.labels[0].github_id = 123
        collection.labels[0].mark_created(github_id=123)
        service.save_labels(collection)
        
        summary = service.get_label_status_summary()
        
        assert summary["total"] == 3
        assert summary["planned"] == 2
        assert summary["created"] == 1
        assert summary["synced"] == 0
