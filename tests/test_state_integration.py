"""Integration tests for state lifecycle models and collections."""

from __future__ import annotations

import pytest

from cmrlab.types.state import (
    IssueState,
    IssueStateCollection,
    LabelState,
    LabelStateCollection,
    MilestoneState,
    MilestoneStateCollection,
    StateStatus,
)


def test_issue_state_lifecycle_transitions_and_status_helpers() -> None:
    """IssueState should flow through lifecycle helpers and expose status flags."""

    issue = IssueState(local_id=1, title="Stabilize infra pipeline")

    assert issue.status == StateStatus.PLANNED
    assert issue.status.is_pending_sync()

    issue.mark_created(42, github_updated_at="2025-01-01T00:00:00Z")
    assert issue.github_id == 42
    assert issue.status == StateStatus.CREATED
    assert issue.sync.synced_at is not None
    assert issue.sync.github_updated_at == "2025-01-01T00:00:00Z"

    issue.mark_synced()
    assert issue.status == StateStatus.SYNCED
    assert issue.status.is_stable()

    issue.mark_updated()
    assert issue.status == StateStatus.UPDATED
    assert issue.status.is_pending_sync()

    issue.mark_conflict()
    assert issue.status == StateStatus.CONFLICT
    assert issue.status.needs_resolution()

    issue.mark_deleted()
    assert issue.status == StateStatus.DELETED
    assert issue.status.is_pending_sync()


def test_issue_state_collection_operations() -> None:
    """Collections should manage IDs, lookups, pending sync, and timestamps."""

    collection = IssueStateCollection()

    assert collection.get_next_local_id() == 1
    issue = IssueState(local_id=collection.get_next_local_id(), title="Docs audit")
    collection.issues.append(issue)

    # Touch updates timestamp
    previous_timestamp = collection.updated_at
    collection.touch()
    assert collection.updated_at != previous_timestamp

    # Lifecycle interactions reflected in helpers
    issue.mark_created(100)
    assert collection.get_pending_sync()[0].local_id == issue.local_id

    issue.mark_synced()
    assert collection.get_pending_sync() == []

    issue.mark_updated()
    assert collection.filter_by_status(StateStatus.UPDATED)[0] is issue

    assert collection.get_by_local_id(issue.local_id) is issue
    assert collection.get_by_github_id(100) is issue


def test_milestone_completion_and_collection_helpers() -> None:
    """Milestones expose completion percentage and collection pending sync helpers."""

    milestone = MilestoneState(
        local_id=1,
        title="Release v1",
        open_issues=2,
        closed_issues=3,
    )
    assert milestone.completion_percentage() == pytest.approx(60.0)

    collection = MilestoneStateCollection(milestones=[milestone])
    assert collection.get_next_local_id() == 2

    milestone.mark_updated()
    pending = collection.get_pending_sync()
    assert pending and pending[0].local_id == milestone.local_id


def test_label_state_validation_and_lookup() -> None:
    """LabelState should normalize colors and collections should support lookups."""

    label = LabelState(local_id=1, name="priority:high", color="ABCDEF")
    assert label.color == "abcdef"

    collection = LabelStateCollection(labels=[label])
    assert collection.get_by_name("priority:high") is label
    assert collection.filter_by_status(StateStatus.PLANNED)[0] is label

    # Invalid colors raise validation errors
    with pytest.raises(ValueError):
        LabelState(local_id=2, name="bad", color="1234")

    with pytest.raises(ValueError):
        LabelState(local_id=3, name="bad", color="not-hex")
