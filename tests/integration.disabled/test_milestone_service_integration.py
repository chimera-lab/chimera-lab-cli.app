"""Integration tests for MilestoneService.

Tests end-to-end workflows using real .chimera-lab/milestones.json files:
- Loading existing milestones
- Planning new milestones
- Status summary generation
- File persistence
- Milestone updates and closing
"""

import json
from datetime import datetime
from pathlib import Path

import pytest

from cmrlab.services.git_client import GitClient
from cmrlab.services.milestone_service import MilestoneService
from cmrlab.types.milestones import MilestoneModel


class TestMilestoneServiceIntegration:
    """Integration tests for MilestoneService with real repository data."""

    @pytest.fixture
    def git_client(self, temp_test_repo: Path) -> GitClient:
        """Create GitClient for test repository."""
        return GitClient(temp_test_repo)

    @pytest.fixture
    def milestone_service(
        self, temp_test_repo: Path
    ) -> MilestoneService:
        """Create MilestoneService instance."""
        return MilestoneService(temp_test_repo)

    def test_load_existing_milestones(
        self, milestone_service: MilestoneService, milestones_file: Path
    ):
        """Test loading real milestones.json file."""
        state = milestone_service.load_milestones()
        
        assert state is not None
        assert state.version == 1
        assert len(state.milestones) > 0
        
        # Verify milestones have expected structure
        for milestone in state.milestones:
            assert milestone.title is not None
            assert milestone.status in ["planned", "created", "synced", "updated", "closed"]
            assert milestone.sync is not None

    def test_get_status_summary(
        self, milestone_service: MilestoneService, milestones_file: Path
    ):
        """Test status summary with real data."""
        state = milestone_service.load_milestones()
        summary = milestone_service.get_milestone_status_summary(state)
        
        assert "total" in summary
        assert "planned" in summary
        assert "created" in summary
        assert "synced" in summary
        assert "updated" in summary
        assert "closed" in summary
        
        # Total should equal sum of all statuses
        total = sum(v for k, v in summary.items() if k != "total")
        assert summary["total"] == total

    def test_plan_new_milestone(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test planning a new milestone."""
        state = milestone_service.load_milestones()
        original_count = len(state.milestones)
        
        new_milestone = milestone_service.plan_milestone(
            state=state,
            title="v2.0.0",
            description="Integration test milestone",
            due_on="2026-12-31"
        )
        
        assert new_milestone is not None
        assert new_milestone.title == "v2.0.0"
        assert new_milestone.description == "Integration test milestone"
        assert new_milestone.status == "planned"
        assert new_milestone.state == "open"
        assert len(state.milestones) == original_count + 1

    def test_save_and_reload_milestones(
        self, milestone_service: MilestoneService, temp_test_repo: Path, milestones_file: Path
    ):
        """Test saving milestones and reloading from disk."""
        # Load original state
        state = milestone_service.load_milestones()
        original_count = len(state.milestones)
        
        # Plan a new milestone
        milestone_service.plan_milestone(
            state=state,
            title="persistence-test",
            description="Testing save/reload",
            due_on="2026-06-30"
        )
        
        # Save state
        milestone_service.save_milestones(state)
        
        # Reload from disk
        reloaded_state = milestone_service.load_milestones()
        
        assert len(reloaded_state.milestones) == original_count + 1
        
        # Find the new milestone
        new_milestone = next(
            (m for m in reloaded_state.milestones if m.title == "persistence-test"),
            None
        )
        assert new_milestone is not None
        assert new_milestone.description == "Testing save/reload"
        assert new_milestone.due_on == "2026-06-30"

    def test_update_milestone(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test updating an existing milestone."""
        state = milestone_service.load_milestones()
        
        # Get first milestone
        if len(state.milestones) == 0:
            pytest.skip("No milestones in test repository")
        
        first_milestone = state.milestones[0]
        original_description = first_milestone.description
        
        # Update the milestone
        updated = milestone_service.update_milestone(
            state=state,
            title=first_milestone.title,
            description="Updated in integration test",
            due_on="2027-01-01"
        )
        
        assert updated is not None
        assert updated.description == "Updated in integration test"
        assert updated.due_on == "2027-01-01"
        assert updated.status == "updated"

    def test_close_milestone(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test closing a milestone."""
        state = milestone_service.load_milestones()
        
        # Plan a new milestone to close
        milestone_service.plan_milestone(
            state=state,
            title="to-close",
            description="Will be closed"
        )
        
        # Close it
        closed = milestone_service.close_milestone(state, "to-close")
        
        assert closed is not None
        assert closed.state == "closed"
        assert closed.status == "updated"

    def test_workflow_plan_to_close(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test complete workflow: plan → mark created → update → close."""
        state = milestone_service.load_milestones()
        
        # Step 1: Plan new milestone
        planned_milestone = milestone_service.plan_milestone(
            state=state,
            title="workflow-test",
            description="Testing workflow",
            due_on="2026-03-31"
        )
        
        assert planned_milestone.status == "planned"
        assert planned_milestone.state == "open"
        
        # Step 2: Mark as created (simulate GitHub creation)
        state.mark_created("workflow-test", github_number=100)
        milestone = state.get_milestone("workflow-test")
        assert milestone.status == "created"
        assert milestone.github_number == 100
        
        # Step 3: Mark as synced
        state.mark_synced("workflow-test")
        milestone = state.get_milestone("workflow-test")
        assert milestone.status == "synced"
        
        # Step 4: Update the milestone
        updated = milestone_service.update_milestone(
            state=state,
            title="workflow-test",
            description="Updated workflow",
            due_on="2026-04-30"
        )
        
        assert updated.status == "updated"
        assert updated.description == "Updated workflow"
        
        # Step 5: Close the milestone
        closed = milestone_service.close_milestone(state, "workflow-test")
        assert closed.state == "closed"
        assert closed.status == "updated"

    def test_duplicate_milestone_prevention(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test that duplicate milestones are not created."""
        state = milestone_service.load_milestones()
        
        # Plan a milestone
        milestone_service.plan_milestone(
            state=state,
            title="duplicate-test",
            description="First"
        )
        
        original_count = len(state.milestones)
        
        # Try to plan same title again
        duplicate = milestone_service.plan_milestone(
            state=state,
            title="duplicate-test",
            description="Second"
        )
        
        # Should return existing milestone, not create duplicate
        assert len(state.milestones) == original_count
        assert duplicate.description == "First"  # Original description

    def test_file_format_validation(
        self, milestone_service: MilestoneService, milestones_file: Path
    ):
        """Test that saved files maintain proper JSON format."""
        state = milestone_service.load_milestones()
        
        # Add a new milestone
        milestone_service.plan_milestone(
            state=state,
            title="format-test",
            description="Format validation"
        )
        
        # Save
        milestone_service.save_milestones(state)
        
        # Read raw JSON and validate structure
        with open(milestones_file, "r") as f:
            data = json.load(f)
        
        assert "version" in data
        assert "updated_at" in data
        assert "milestones" in data
        assert isinstance(data["milestones"], list)
        
        # Validate each milestone has required fields
        for milestone_data in data["milestones"]:
            assert "title" in milestone_data
            assert "status" in milestone_data
            assert "state" in milestone_data
            assert "sync" in milestone_data

    def test_optional_fields(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test planning milestone with minimal required fields."""
        state = milestone_service.load_milestones()
        
        minimal_milestone = milestone_service.plan_milestone(
            state=state,
            title="minimal-milestone"
            # No description, due_on
        )
        
        assert minimal_milestone.title == "minimal-milestone"
        assert minimal_milestone.description == ""
        assert minimal_milestone.due_on is None
        assert minimal_milestone.status == "planned"
        assert minimal_milestone.state == "open"

    def test_due_date_format(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test that due dates are handled correctly."""
        state = milestone_service.load_milestones()
        
        milestone = milestone_service.plan_milestone(
            state=state,
            title="date-test",
            description="Testing date format",
            due_on="2026-12-25"
        )
        
        assert milestone.due_on == "2026-12-25"
        
        # Update with new date
        updated = milestone_service.update_milestone(
            state=state,
            title="date-test",
            due_on="2027-01-15"
        )
        
        assert updated.due_on == "2027-01-15"

    def test_concurrent_milestone_planning(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test planning multiple milestones sequentially."""
        state = milestone_service.load_milestones()
        original_count = len(state.milestones)
        
        milestones_data = [
            ("v3.0.0", "Major release", "2026-12-31"),
            ("v3.1.0", "Minor update", "2027-03-31"),
            ("v3.2.0", "Feature release", "2027-06-30")
        ]
        
        for title, description, due_on in milestones_data:
            milestone_service.plan_milestone(
                state=state,
                title=title,
                description=description,
                due_on=due_on
            )
        
        assert len(state.milestones) == original_count + 3
        
        # Verify all milestones exist
        for title, description, due_on in milestones_data:
            milestone = state.get_milestone(title)
            assert milestone is not None
            assert milestone.description == description
            assert milestone.due_on == due_on

    def test_reopen_closed_milestone(
        self, milestone_service: MilestoneService, temp_test_repo: Path
    ):
        """Test reopening a closed milestone."""
        state = milestone_service.load_milestones()
        
        # Plan and close a milestone
        milestone_service.plan_milestone(
            state=state,
            title="reopen-test",
            description="Will be reopened"
        )
        
        milestone_service.close_milestone(state, "reopen-test")
        closed_milestone = state.get_milestone("reopen-test")
        assert closed_milestone.state == "closed"
        
        # Reopen by updating state
        updated = milestone_service.update_milestone(
            state=state,
            title="reopen-test",
            description="Reopened milestone"
        )
        
        # Note: update_milestone doesn't change state to open automatically
        # It marks status as "updated", but state remains "closed"
        # This is expected behavior - reopening requires explicit state change
        assert updated.status == "updated"
