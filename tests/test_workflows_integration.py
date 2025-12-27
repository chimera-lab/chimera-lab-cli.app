"""Integration tests for sync workflows without touching the network."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import pytest

from cmrlab.types.state import (
    ConflictResolution,
    IssueState,
    IssueStateCollection,
    LabelState,
    LabelStateCollection,
    StateStatus,
)
from cmrlab.utils.sync import SyncEngine


def build_engine(tmp_path: Path) -> SyncEngine:
    """Create a SyncEngine with explicit repo metadata for tests."""

    return SyncEngine(
        repo_path=tmp_path,
        owner="chimera-lab",
        repo="cli.app",
        token="test-token",
    )


def test_issue_sync_workflow_creates_refreshes_and_imports(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Issue sync should create planned work, refresh tracked issues, and import remote ones."""

    planned = IssueState(local_id=1, title="Plan release guidelines")
    existing = IssueState(
        local_id=2,
        title="Legacy title",
        github_id=101,
        status=StateStatus.SYNCED,
    )
    existing.labels = ["ops"]
    existing.milestone = "Legacy"
    existing.assignees = ["octocat"]
    existing.sync.github_updated_at = "2024-01-01T00:00:00Z"

    collection = IssueStateCollection(issues=[planned, existing])
    initial_timestamp = collection.updated_at

    remote_items = [
        {
            "number": 101,
            "title": "Remote source of truth",
            "body": "Authoritative body",
            "state": "open",
            "labels": [{"name": "priority:high"}],
            "milestone": {"title": "vNext"},
            "assignees": [{"login": "octo"}],
            "updated_at": "2025-01-10T00:00:00Z",
        },
        {
            "number": 202,
            "title": "Remote only",
            "body": "Needs import",
            "state": "open",
            "labels": [],
            "assignees": [],
            "milestone": None,
            "updated_at": "2025-01-11T00:00:00Z",
        },
    ]

    engine = build_engine(tmp_path)
    monkeypatch.setattr(engine, "_paginate", lambda _path, params=None: remote_items)

    created_payloads: List[Dict[str, Any]] = []

    def fake_request(
        method: str,
        path: str,
        *,
        params: Dict[str, Any] | None = None,
        json: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        if method.lower() == "post" and path.endswith("/issues"):
            created_payloads.append(json or {})
            labels = json.get("labels", []) if json else []
            assignees = json.get("assignees", []) if json else []
            return {
                "number": 500,
                "title": json.get("title", ""),
                "body": json.get("body", ""),
                "state": json.get("state", "open"),
                "labels": [{"name": label} for label in labels],
                "milestone": ({"title": json.get("milestone")}) if json and json.get("milestone") else None,
                "assignees": [{"login": login} for login in assignees],
                "updated_at": "2025-01-12T00:00:00Z",
            }
        raise AssertionError(f"Unexpected request {method} {path}")

    monkeypatch.setattr(engine, "_request", fake_request)

    result = engine.sync_issues(collection)

    assert result.success is True
    assert result.created == 1
    assert result.synced == 2
    assert result.total_operations() == 3
    assert planned.status == StateStatus.SYNCED
    assert planned.github_id == 500
    assert created_payloads and created_payloads[0]["title"] == "Plan release guidelines"

    refreshed = collection.get_by_github_id(101)
    assert refreshed is not None
    assert refreshed.title == "Remote source of truth"
    assert refreshed.labels == ["priority:high"]
    assert refreshed.milestone == "vNext"
    assert refreshed.assignees == ["octo"]

    imported = collection.get_by_github_id(202)
    assert imported is not None
    assert imported.status == StateStatus.SYNCED
    assert imported.local_id == 3

    assert collection.updated_at != initial_timestamp


def test_label_sync_workflow_creates_updates_and_imports(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Label sync should handle create/update flows and import missing labels."""

    planned = LabelState(local_id=1, name="team/cli", color="ffaa00")
    updated = LabelState(
        local_id=2,
        name="priority:high",
        color="00ff00",
        status=StateStatus.UPDATED,
    )
    updated.sync.github_updated_at = "2025-01-05T00:00:00Z"

    collection = LabelStateCollection(labels=[planned, updated])

    remote_labels = [
        {
            "id": 300,
            "name": "priority:high",
            "color": "ffffff",
            "description": "Remote copy",
            "updated_at": "2024-12-01T00:00:00Z",
        },
        {
            "id": 400,
            "name": "status:blocked",
            "color": "111111",
            "description": "Remote only",
            "updated_at": "2025-01-02T00:00:00Z",
        },
    ]

    engine = build_engine(tmp_path)
    monkeypatch.setattr(engine, "_paginate", lambda _path, params=None: remote_labels)

    operations: List[str] = []

    def fake_request(
        method: str,
        path: str,
        *,
        params: Dict[str, Any] | None = None,
        json: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        operations.append(method.lower())
        payload = json or {}
        if method.lower() == "post":
            return {
                "id": 555,
                "name": payload.get("name", ""),
                "color": payload.get("color", ""),
                "description": payload.get("description"),
                "updated_at": "2025-01-04T00:00:00Z",
            }
        if method.lower() == "patch":
            return {
                "id": 300,
                "name": payload.get("name", ""),
                "color": payload.get("color", ""),
                "description": payload.get("description"),
                "updated_at": "2025-01-06T00:00:00Z",
            }
        raise AssertionError(f"Unexpected request {method} {path}")

    monkeypatch.setattr(engine, "_request", fake_request)

    result = engine.sync_labels(collection)

    assert result.created == 1
    assert result.updated == 1
    assert result.synced == 1
    assert operations == ["post", "patch"]

    assert planned.status == StateStatus.SYNCED
    assert planned.github_id == 555
    assert updated.status == StateStatus.SYNCED
    assert updated.github_id == 300

    imported = next((label for label in collection.labels if label.github_id == 400), None)
    assert imported is not None
    assert imported.name == "status:blocked"
    assert imported.status == StateStatus.SYNCED
    assert imported.local_id == 3


def test_issue_sync_records_conflicts_when_remote_is_newer(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Conflicts should be recorded when GitHub data is newer and strategy is manual."""

    conflicting = IssueState(
        local_id=1,
        title="Conflicting payload",
        github_id=77,
        status=StateStatus.UPDATED,
    )
    conflicting.labels = ["core"]
    conflicting.sync.github_updated_at = "2025-01-01T00:00:00Z"

    collection = IssueStateCollection(issues=[conflicting])

    remote_items = [
        {
            "number": 77,
            "title": "Remote edit",
            "body": "Changed upstream",
            "state": "open",
            "labels": [{"name": "core"}],
            "assignees": [],
            "milestone": None,
            "updated_at": "2025-02-01T00:00:00Z",
        }
    ]

    engine = build_engine(tmp_path)
    monkeypatch.setattr(engine, "_paginate", lambda _path, params=None: remote_items)

    def fail_request(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise AssertionError("No outbound requests expected when conflicts remain unresolved")

    monkeypatch.setattr(engine, "_request", fail_request)

    result = engine.sync_issues(collection, conflict_strategy=ConflictResolution.MANUAL)

    assert result.has_conflicts() is True
    assert len(result.conflicts) == 1
    assert result.conflicts[0].entity_type == "issue"
    assert result.conflicts[0].github_id == 77
    assert conflicting.status == StateStatus.CONFLICT
    assert result.updated == 0
