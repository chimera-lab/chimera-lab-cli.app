"""Integration tests for IssueService.

Tests end-to-end workflows using real .chimera-lab/issues.json files:
- Loading existing issues
- Planning new issues
- Status summary generation
- File persistence
"""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from cmrlab.services.git_client import GitClient
from cmrlab.services.issue_service import IssueService
from cmrlab.types.issues import IssueModel


class TestIssueServiceIntegration:
    """Integration tests for IssueService with real repository data."""

    @pytest.fixture
    def git_client(self, temp_test_repo: Path) -> GitClient:
        """Create GitClient for test repository."""
        return GitClient(temp_test_repo)

    @pytest.fixture
    def issue_service(self, temp_test_repo: Path, git_client: GitClient) -> IssueService:
        """Create IssueService instance."""
        return IssueService()

    def test_load_existing_issues(
        self, issue_service: IssueService, temp_test_repo: Path, issues_file: Path
    ):
        """Test loading real issues.json file."""
        state = issue_service.load_issues(temp_test_repo)
        
        assert state is not None
        assert state.version == 1
        assert len(state.issues) > 0
        
        # Verify issues have expected structure
        for issue in state.issues:
            assert issue.local_id is not None
            assert issue.title is not None
            assert issue.status in ["planned", "created", "synced", "updated"]
            assert issue.sync is not None

    def test_get_status_summary(
        self, issue_service: IssueService, temp_test_repo: Path, issues_file: Path
    ):
        """Test status summary with real data."""
        state = issue_service.load_issues(temp_test_repo)
        summary = issue_service.get_issue_status_summary(state)
        
        assert "total" in summary
        assert "planned" in summary
        assert "created" in summary
        assert "synced" in summary
        assert "updated" in summary
        
        # Total should equal sum of all statuses
        total = sum(v for k, v in summary.items() if k != "total")
        assert summary["total"] == total

    def test_plan_new_issue(
        self, issue_service: IssueService, temp_test_repo: Path
    ):
        """Test planning a new issue."""
        state = issue_service.load_issues(temp_test_repo)
        original_count = len(state.issues)
        
        new_issue = issue_service.plan_issue(
            state=state,
            title="Integration test issue",
            body="Test body",
            labels=["test", "integration"],
            milestone="v1.0"
        )
        
        assert new_issue is not None
        assert new_issue.title == "Integration test issue"
        assert new_issue.status == "planned"
        assert set(new_issue.labels) == {"test", "integration"}
        assert new_issue.milestone == "v1.0"
        assert len(state.issues) == original_count + 1

    def test_save_and_reload_issues(
        self, issue_service: IssueService, temp_test_repo: Path, issues_file: Path
    ):
        """Test saving issues and reloading from disk."""
        # Load original state
        state = issue_service.load_issues(temp_test_repo)
        original_count = len(state.issues)
        
        # Plan a new issue
        issue_service.plan_issue(
            state=state,
            title="Persistence test issue",
            body="Testing save/reload",
            labels=["test"]
        )
        
        # Save state
        issue_service.save_issues(state, temp_test_repo)
        
        # Reload from disk
        reloaded_state = issue_service.load_issues(temp_test_repo)
        
        assert len(reloaded_state.issues) == original_count + 1
        
        # Find the new issue
        new_issue = next(
            (i for i in reloaded_state.issues if i.title == "Persistence test issue"),
            None
        )
        assert new_issue is not None
        assert new_issue.body == "Testing save/reload"
        assert "test" in new_issue.labels

    def test_update_issue(
        self, issue_service: IssueService, temp_test_repo: Path
    ):
        """Test updating an existing issue."""
        state = issue_service.load_issues(temp_test_repo)
        
        # Get first issue
        if len(state.issues) == 0:
            pytest.skip("No issues in test repository")
        
        first_issue = state.issues[0]
        original_title = first_issue.title
        
        # Update the issue
        updated = issue_service.update_issue(
            state=state,
            local_id=first_issue.local_id,
            title="Updated in integration test",
            labels=["updated", "integration-test"]
        )
        
        assert updated is not None
        assert updated.title == "Updated in integration test"
        assert updated.status == "updated"
        assert set(updated.labels) == {"updated", "integration-test"}
        
        # Verify status changed
        assert updated.status != first_issue.status or original_title != updated.title

    def test_workflow_plan_to_update(
        self, issue_service: IssueService, temp_test_repo: Path
    ):
        """Test complete workflow: plan → mark created → update."""
        state = issue_service.load_issues(temp_test_repo)
        
        # Step 1: Plan new issue
        planned_issue = issue_service.plan_issue(
            state=state,
            title="Workflow test issue",
            body="Testing complete workflow",
            labels=["workflow-test"]
        )
        
        assert planned_issue.status == "planned"
        local_id = planned_issue.local_id
        
        # Step 2: Mark as created (simulate GitHub creation)
        state.mark_created(local_id, github_id=999)
        issue = state.get_issue(local_id)
        assert issue.status == "created"
        assert issue.github_id == 999
        
        # Step 3: Mark as synced
        state.mark_synced(local_id)
        issue = state.get_issue(local_id)
        assert issue.status == "synced"
        
        # Step 4: Update the issue
        updated = issue_service.update_issue(
            state=state,
            local_id=local_id,
            title="Updated workflow test",
            labels=["updated", "workflow"]
        )
        
        assert updated.status == "updated"
        assert updated.title == "Updated workflow test"

    def test_file_format_validation(
        self, issue_service: IssueService, issues_file: Path, temp_test_repo: Path
    ):
        """Test that saved files maintain proper JSON format."""
        state = issue_service.load_issues(temp_test_repo)
        
        # Add a new issue
        issue_service.plan_issue(
            state=state,
            title="Format validation test",
            body="Testing JSON format",
            labels=["test"]
        )
        
        # Save
        issue_service.save_issues(state, temp_test_repo)
        
        # Read raw JSON and validate structure
        with open(issues_file, "r") as f:
            data = json.load(f)
        
        assert "version" in data
        assert "updated_at" in data
        assert "issues" in data
        assert isinstance(data["issues"], list)
        
        # Validate each issue has required fields
        for issue_data in data["issues"]:
            assert "local_id" in issue_data
            assert "title" in issue_data
            assert "status" in issue_data
            assert "sync" in issue_data
            assert "created_at" in issue_data["sync"]

    def test_concurrent_issue_planning(
        self, issue_service: IssueService, temp_test_repo: Path
    ):
        """Test planning multiple issues sequentially."""
        state = issue_service.load_issues(temp_test_repo)
        original_count = len(state.issues)
        
        titles = [
            "First concurrent issue",
            "Second concurrent issue",
            "Third concurrent issue"
        ]
        
        for title in titles:
            issue_service.plan_issue(
                state=state,
                title=title,
                body=f"Body for {title}",
                labels=["concurrent"]
            )
        
        assert len(state.issues) == original_count + 3
        
        # Verify all issues have unique local_ids
        local_ids = [issue.local_id for issue in state.issues]
        assert len(local_ids) == len(set(local_ids))

    def test_empty_optional_fields(
        self, issue_service: IssueService, temp_test_repo: Path
    ):
        """Test planning issue with minimal required fields."""
        state = issue_service.load_issues(temp_test_repo)
        
        minimal_issue = issue_service.plan_issue(
            state=state,
            title="Minimal issue"
            # No body, labels, milestone, assignees
        )
        
        assert minimal_issue.title == "Minimal issue"
        assert minimal_issue.body is None
        assert minimal_issue.labels == []
        assert minimal_issue.milestone is None
        assert minimal_issue.assignees == []
        assert minimal_issue.status == "planned"
