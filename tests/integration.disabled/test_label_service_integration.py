"""Integration tests for LabelService.

Tests end-to-end workflows using real .chimera-lab/labels.json files:
- Loading existing labels
- Planning new labels
- Status summary generation
- File persistence
- Label updates and deletions
"""

import json
from pathlib import Path

import pytest

from cmrlab.services.git_client import GitClient
from cmrlab.services.label_service import LabelService
from cmrlab.types.labels import LabelModel


class TestLabelServiceIntegration:
    """Integration tests for LabelService with real repository data."""

    @pytest.fixture
    def git_client(self, temp_test_repo: Path) -> GitClient:
        """Create GitClient for test repository."""
        return GitClient(temp_test_repo)

    @pytest.fixture
    def label_service(self, temp_test_repo: Path) -> LabelService:
        """Create LabelService instance."""
        return LabelService(temp_test_repo)

    def test_load_existing_labels(
        self, label_service: LabelService, labels_file: Path
    ):
        """Test loading real labels.json file."""
        state = label_service.load_labels()
        
        assert state is not None
        assert state.version == 1
        assert len(state.labels) > 0
        
        # Verify labels have expected structure
        for label in state.labels:
            assert label.name is not None
            assert label.color is not None
            assert label.status in ["planned", "created", "synced", "updated"]
            assert label.sync is not None

    def test_get_status_summary(
        self, label_service: LabelService, labels_file: Path
    ):
        """Test status summary with real data."""
        state = label_service.load_labels()
        summary = label_service.get_label_status_summary(state)
        
        assert "total" in summary
        assert "planned" in summary
        assert "created" in summary
        assert "synced" in summary
        assert "updated" in summary
        
        # Total should equal sum of all statuses
        total = sum(v for k, v in summary.items() if k != "total")
        assert summary["total"] == total

    def test_plan_new_label(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test planning a new label."""
        state = label_service.load_labels()
        original_count = len(state.labels)
        
        new_label = label_service.plan_label(
            state=state,
            name="integration-test",
            color="ff0000",
            description="Integration test label"
        )
        
        assert new_label is not None
        assert new_label.name == "integration-test"
        assert new_label.color == "ff0000"
        assert new_label.description == "Integration test label"
        assert new_label.status == "planned"
        assert len(state.labels) == original_count + 1

    def test_save_and_reload_labels(
        self, label_service: LabelService, temp_test_repo: Path, labels_file: Path
    ):
        """Test saving labels and reloading from disk."""
        # Load original state
        state = label_service.load_labels()
        original_count = len(state.labels)
        
        # Plan a new label
        label_service.plan_label(
            state=state,
            name="persistence-test",
            color="00ff00",
            description="Testing save/reload"
        )
        
        # Save state
        label_service.save_labels(state)
        
        # Reload from disk
        reloaded_state = label_service.load_labels()
        
        assert len(reloaded_state.labels) == original_count + 1
        
        # Find the new label
        new_label = next(
            (l for l in reloaded_state.labels if l.name == "persistence-test"),
            None
        )
        assert new_label is not None
        assert new_label.color == "00ff00"
        assert new_label.description == "Testing save/reload"

    def test_update_label(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test updating an existing label."""
        state = label_service.load_labels()
        
        # Get first label
        if len(state.labels) == 0:
            pytest.skip("No labels in test repository")
        
        first_label = state.labels[0]
        original_color = first_label.color
        
        # Update the label
        updated = label_service.update_label(
            state=state,
            name=first_label.name,
            color="123456",
            description="Updated in integration test"
        )
        
        assert updated is not None
        assert updated.color == "123456"
        assert updated.description == "Updated in integration test"
        assert updated.status == "updated"

    def test_delete_label(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test deleting a label."""
        state = label_service.load_labels()
        
        # Plan a new label to delete
        label_service.plan_label(
            state=state,
            name="to-delete",
            color="ffffff",
            description="Will be deleted"
        )
        
        original_count = len(state.labels)
        
        # Delete it
        deleted = label_service.delete_label(state, "to-delete")
        
        assert deleted is True
        assert len(state.labels) == original_count - 1
        
        # Verify it's gone
        label = state.get_label("to-delete")
        assert label is None

    def test_workflow_plan_to_update(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test complete workflow: plan → mark created → update → delete."""
        state = label_service.load_labels()
        
        # Step 1: Plan new label
        planned_label = label_service.plan_label(
            state=state,
            name="workflow-test",
            color="abcdef",
            description="Testing workflow"
        )
        
        assert planned_label.status == "planned"
        
        # Step 2: Mark as created (simulate GitHub creation)
        state.mark_created("workflow-test")
        label = state.get_label("workflow-test")
        assert label.status == "created"
        
        # Step 3: Mark as synced
        state.mark_synced("workflow-test")
        label = state.get_label("workflow-test")
        assert label.status == "synced"
        
        # Step 4: Update the label
        updated = label_service.update_label(
            state=state,
            name="workflow-test",
            color="fedcba",
            description="Updated workflow"
        )
        
        assert updated.status == "updated"
        assert updated.color == "fedcba"
        
        # Step 5: Delete the label
        deleted = label_service.delete_label(state, "workflow-test")
        assert deleted is True

    def test_duplicate_label_prevention(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test that duplicate labels are not created."""
        state = label_service.load_labels()
        
        # Plan a label
        label_service.plan_label(
            state=state,
            name="duplicate-test",
            color="111111",
            description="First"
        )
        
        original_count = len(state.labels)
        
        # Try to plan same name again
        duplicate = label_service.plan_label(
            state=state,
            name="duplicate-test",
            color="222222",
            description="Second"
        )
        
        # Should return existing label, not create duplicate
        assert len(state.labels) == original_count
        assert duplicate.color == "111111"  # Original color

    def test_file_format_validation(
        self, label_service: LabelService, labels_file: Path
    ):
        """Test that saved files maintain proper JSON format."""
        state = label_service.load_labels()
        
        # Add a new label
        label_service.plan_label(
            state=state,
            name="format-test",
            color="abcdef",
            description="Format validation"
        )
        
        # Save
        label_service.save_labels(state)
        
        # Read raw JSON and validate structure
        with open(labels_file, "r") as f:
            data = json.load(f)
        
        assert "version" in data
        assert "updated_at" in data
        assert "labels" in data
        assert isinstance(data["labels"], list)
        
        # Validate each label has required fields
        for label_data in data["labels"]:
            assert "name" in label_data
            assert "color" in label_data
            assert "status" in label_data
            assert "sync" in label_data

    def test_color_normalization(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test that colors are normalized correctly."""
        state = label_service.load_labels()
        
        # Plan label with # prefix
        label = label_service.plan_label(
            state=state,
            name="color-test",
            color="#ff0000",
            description="Color with hash"
        )
        
        # Color should be stored without #
        assert label.color == "ff0000"

    def test_empty_description(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test planning label without description."""
        state = label_service.load_labels()
        
        minimal_label = label_service.plan_label(
            state=state,
            name="minimal-label",
            color="000000"
            # No description
        )
        
        assert minimal_label.name == "minimal-label"
        assert minimal_label.color == "000000"
        assert minimal_label.description == ""
        assert minimal_label.status == "planned"

    def test_concurrent_label_planning(
        self, label_service: LabelService, temp_test_repo: Path
    ):
        """Test planning multiple labels sequentially."""
        state = label_service.load_labels()
        original_count = len(state.labels)
        
        labels_data = [
            ("label-1", "111111", "First label"),
            ("label-2", "222222", "Second label"),
            ("label-3", "333333", "Third label")
        ]
        
        for name, color, description in labels_data:
            label_service.plan_label(
                state=state,
                name=name,
                color=color,
                description=description
            )
        
        assert len(state.labels) == original_count + 3
        
        # Verify all labels exist
        for name, color, description in labels_data:
            label = state.get_label(name)
            assert label is not None
            assert label.color == color
            assert label.description == description
