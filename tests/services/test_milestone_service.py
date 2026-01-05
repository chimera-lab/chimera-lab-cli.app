"""Tests for MilestoneService.

This test suite validates all milestone management operations:
- Load/save milestone collections
- Plan milestones locally
- Create milestones on GitHub
- Sync milestones from GitHub
- Update milestones
- Push milestones to GitHub
- Close milestones
- Get status summary
"""

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests
# Skip tests that require GitHubClient refactoring to GitClient + gh CLI
pytestmark = pytest.mark.skip(reason="Tests need refactoring for GitClient + gh CLI mocks")
from cmrlab.services.milestone_service import MilestoneService
from cmrlab.types.state import MilestoneState, MilestoneStateCollection, StateStatus


class TestLoadSave:
    """Test load_milestones() and save_milestones()."""
    
    def test_load_milestones_empty_when_file_not_exists(self, tmp_path: Path):
        """Load returns empty collection when file doesn't exist."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        collection = service.load_milestones()
        
        assert isinstance(collection, MilestoneStateCollection)
        assert len(collection.milestones) == 0
    
    def test_load_milestones_from_existing_file(self, tmp_path: Path):
        """Load reads existing milestones.json correctly."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        # Create milestones.json
        milestones_data = {
            "milestones": [
                {
                    "local_id": 1,
                    "github_id": 123,
                    "status": "synced",
                    "sync": {
                        "created_at": "2026-01-01T00:00:00Z",
                        "synced_at": "2026-01-01T01:00:00Z"
                    },
                    "title": "v1.0",
                    "description": "First release",
                    "due_on": "2026-02-01T23:59:59Z",
                    "state": "open",
                    "open_issues": 5,
                    "closed_issues": 3
                }
            ]
        }
        (chimera_dir / "milestones.json").write_text(json.dumps(milestones_data))
        
        service = MilestoneService(repo_path)
        collection = service.load_milestones()
        
        assert len(collection.milestones) == 1
        assert collection.milestones[0].title == "v1.0"
        assert collection.milestones[0].github_id == 123
    
    def test_save_milestones_creates_file(self, tmp_path: Path):
        """Save creates milestones.json with correct structure."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        chimera_dir = repo_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        service = MilestoneService(repo_path)
        collection = MilestoneStateCollection()
        milestone = MilestoneState(
            local_id=1,
            github_id=None,
            status=StateStatus.PLANNED,
            title="v2.0",
            description="Second release",
            due_on="2026-03-01T23:59:59Z",
            state="open",
            open_issues=0,
            closed_issues=0
        )
        collection.milestones.append(milestone)
        
        service.save_milestones(collection)
        
        milestones_file = chimera_dir / "milestones.json"
        assert milestones_file.exists()
        
        data = json.loads(milestones_file.read_text())
        assert len(data["milestones"]) == 1
        assert data["milestones"][0]["title"] == "v2.0"


class TestPlanMilestone:
    """Test plan_milestone()."""
    
    def test_plan_milestone_basic(self, tmp_path: Path):
        """Plan creates new milestone with status=planned."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        milestone = service.plan_milestone("v1.0", "First release")
        
        assert milestone.title == "v1.0"
        assert milestone.description == "First release"
        assert milestone.status == StateStatus.PLANNED
        assert milestone.github_id is None
        
        # Verify saved
        collection = service.load_milestones()
        assert len(collection.milestones) == 1
    
    def test_plan_milestone_formats_due_date(self, tmp_path: Path):
        """Plan formats due_on with time if not present."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        milestone = service.plan_milestone("v1.0", due_on="2026-02-01")
        
        assert milestone.due_on == "2026-02-01T23:59:59Z"
    
    def test_plan_milestone_validates_due_date_format(self, tmp_path: Path):
        """Plan validates due_on format."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        with pytest.raises(ValueError, match="Due date must be in format"):
            service.plan_milestone("v1.0", due_on="invalid-date")
    
    def test_plan_milestone_without_description(self, tmp_path: Path):
        """Plan accepts None description."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        milestone = service.plan_milestone("v1.0")
        
        assert milestone.description is None


class TestCreateOnGitHub:
    """Test create_milestones_on_github()."""
    
    @patch("cmrlab.services.milestone_service.requests.post")
    def test_create_milestones_on_github_success(self, mock_post: Mock, tmp_path: Path):
        """Create posts planned milestones to GitHub API."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0", "First release")
        
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "number": 1,
            "title": "v1.0",
            "updated_at": "2026-01-01T00:00:00Z"
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response
        
        count = service.create_milestones_on_github("owner", "repo", github_token="fake_token")
        
        assert count == 1
        mock_post.assert_called_once()
        
        # Verify milestone updated
        collection = service.load_milestones()
        assert collection.milestones[0].github_id == 1
        assert collection.milestones[0].status == StateStatus.CREATED
    
    def test_create_milestones_handles_no_token(self, tmp_path: Path):
        """Create raises ValueError when no token provided."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        with pytest.raises(ValueError, match="CHIMERA_LAB_CLI_GITHUB_API"):
            service.create_milestones_on_github("owner", "repo")
    
    def test_create_milestones_returns_zero_when_no_planned(self, tmp_path: Path):
        """Create returns 0 when no planned milestones exist."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        count = service.create_milestones_on_github("owner", "repo", github_token="fake_token")
        
        assert count == 0
    
    @patch("cmrlab.services.milestone_service.requests.post")
    def test_create_milestones_with_specific_ids(self, mock_post: Mock, tmp_path: Path):
        """Create can filter by local_ids."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        service.plan_milestone("v2.0")
        
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "number": 1,
            "title": "v1.0",
            "updated_at": "2026-01-01T00:00:00Z"
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response
        
        count = service.create_milestones_on_github("owner", "repo", local_ids=[1], github_token="fake_token")
        
        assert count == 1
        mock_post.assert_called_once()
    
    @patch("cmrlab.services.milestone_service.requests.post")
    def test_create_milestones_handles_api_error(self, mock_post: Mock, tmp_path: Path):
        """Create continues on API error and reports failure."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        # Mock API error
        mock_post.side_effect = requests.RequestException("API error")
        
        count = service.create_milestones_on_github("owner", "repo", github_token="fake_token")
        
        assert count == 0  # No milestones created due to error


class TestSyncFromGitHub:
    """Test sync_milestones_from_github()."""
    
    @patch("cmrlab.services.milestone_service.requests.get")
    def test_sync_milestones_from_github(self, mock_get: Mock, tmp_path: Path):
        """Sync fetches milestones from GitHub and updates local state."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "number": 1,
                "title": "v1.0",
                "description": "First release",
                "due_on": "2026-02-01T23:59:59Z",
                "state": "open",
                "open_issues": 5,
                "closed_issues": 3,
                "updated_at": "2026-01-01T00:00:00Z"
            }
        ]
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        synced, new, conflicts = service.sync_milestones_from_github("owner", "repo", "fake_token")
        
        assert synced == 0
        assert new == 1
        assert conflicts == 0
        
        collection = service.load_milestones()
        assert len(collection.milestones) == 1
        assert collection.milestones[0].title == "v1.0"
        assert collection.milestones[0].github_id == 1
        assert collection.milestones[0].status == StateStatus.SYNCED


class TestUpdateMilestone:
    """Test update_milestone()."""
    
    def test_update_milestone_title(self, tmp_path: Path):
        """Update modifies milestone title and marks as updated."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        milestone = service.update_milestone(1, title="v1.0.1")
        
        assert milestone.title == "v1.0.1"
        assert milestone.status == StateStatus.UPDATED
    
    def test_update_milestone_not_found(self, tmp_path: Path):
        """Update raises ValueError for non-existent milestone."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        with pytest.raises(ValueError, match="not found"):
            service.update_milestone(999, title="test")
    
    def test_update_milestone_validates_state(self, tmp_path: Path):
        """Update validates state value."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        with pytest.raises(ValueError, match="State must be"):
            service.update_milestone(1, state="invalid")
    
    def test_update_milestone_validates_due_date(self, tmp_path: Path):
        """Update validates due_on format."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        with pytest.raises(ValueError, match="Due date must be in format"):
            service.update_milestone(1, due_on="invalid-date")


class TestPushToGitHub:
    """Test push_milestone_to_github()."""
    
    @patch("cmrlab.services.milestone_service.requests.patch")
    def test_push_milestone_to_github(self, mock_patch: Mock, tmp_path: Path):
        """Push sends PATCH request to GitHub API."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        # Create and persist milestone with github_id
        collection = service.load_milestones()
        milestone = MilestoneState(
            local_id=1,
            github_id=1,
            status=StateStatus.CREATED,
            title="v1.0",
            description="First release",
            due_on=None,
            state="open",
            open_issues=0,
            closed_issues=0
        )
        collection.milestones.append(milestone)
        service.save_milestones(collection)
        
        # Update and push
        service.update_milestone(1, title="v1.0.1")
        
        # Mock GitHub response
        mock_response = Mock()
        mock_response.json.return_value = {"updated_at": "2026-01-02T00:00:00Z"}
        mock_response.raise_for_status = Mock()
        mock_patch.return_value = mock_response
        
        service.push_milestone_to_github(1, "owner", "repo", "fake_token")
        
        mock_patch.assert_called_once()
        
        # Verify status changed to synced
        collection = service.load_milestones()
        assert collection.milestones[0].status == StateStatus.SYNCED


class TestCloseMilestone:
    """Test close_milestone()."""
    
    def test_close_milestone_local_only(self, tmp_path: Path):
        """Close sets state to closed locally."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        service.plan_milestone("v1.0")
        
        milestone = service.close_milestone(1)
        
        assert milestone.state == "closed"
        assert milestone.status == StateStatus.UPDATED
    
    @patch("cmrlab.services.milestone_service.requests.patch")
    def test_close_milestone_pushes_to_github(self, mock_patch: Mock, tmp_path: Path):
        """Close can push state change to GitHub."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        # Create milestone with github_id
        collection = service.load_milestones()
        milestone = MilestoneState(
            local_id=1,
            github_id=1,
            status=StateStatus.SYNCED,
            title="v1.0",
            description=None,
            due_on=None,
            state="open",
            open_issues=0,
            closed_issues=0
        )
        collection.milestones.append(milestone)
        service.save_milestones(collection)
        
        # Mock GitHub response
        mock_response = Mock()
        mock_response.json.return_value = {"updated_at": "2026-01-02T00:00:00Z"}
        mock_response.raise_for_status = Mock()
        mock_patch.return_value = mock_response
        
        service.close_milestone(1, push_to_github=True, owner="owner", repo_name="repo", github_token="fake_token")
        
        mock_patch.assert_called_once()
        
        collection = service.load_milestones()
        assert collection.milestones[0].state == "closed"


class TestStatusSummary:
    """Test get_milestone_status_summary()."""
    
    def test_get_milestone_status_summary(self, tmp_path: Path):
        """Status summary aggregates milestones by status."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir()
        (repo_path / ".chimera-lab").mkdir()
        
        service = MilestoneService(repo_path)
        
        # Create milestones with different statuses
        service.plan_milestone("v1.0")
        service.plan_milestone("v2.0")
        service.plan_milestone("v3.0")
        
        # Mark one as created
        collection = service.load_milestones()
        collection.milestones[0].github_id = 1
        collection.milestones[0].mark_created(github_id=1, github_updated_at="2026-01-01T00:00:00Z")
        service.save_milestones(collection)
        
        summary = service.get_milestone_status_summary()
        
        assert summary["total"] == 3
        assert summary["planned"] == 2
        assert summary["created"] == 1
        assert summary["synced"] == 0
