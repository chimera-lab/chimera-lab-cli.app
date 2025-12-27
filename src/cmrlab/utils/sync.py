"""GitHub synchronization utilities for chimera-lab state collections.

This module centralizes the logic for synchronizing Issue, Milestone, and Label
state collections with the GitHub REST API. It encapsulates:

- Repository discovery (owner/repo) using the local git remote
- Authenticated GitHub requests with pagination helpers
- Conflict detection using SyncMetadata timestamps
- Resolution strategies (local, remote, merge, manual)
- Creation, update, and deletion workflows per entity type

Commands can instantiate `SyncEngine` and invoke the entity-specific methods to
perform sync operations and receive a `SyncResult` summary.
"""

from __future__ import annotations

from datetime import datetime
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from cmrlab.types.state import (
    ConflictResolution,
    IssueState,
    IssueStateCollection,
    LabelState,
    LabelStateCollection,
    MilestoneState,
    MilestoneStateCollection,
    StateStatus,
    SyncConflict,
    SyncResult,
)


class GitHubSyncError(RuntimeError):
    """Raised when GitHub synchronization cannot proceed."""


def _parse_iso8601(timestamp: Optional[str]) -> Optional[datetime]:
    """Convert ISO 8601 strings (including GitHub's Z suffix) to datetime."""

    if not timestamp:
        return None
    ts = timestamp.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


class SyncEngine:
    """Synchronize issue, milestone, and label state with GitHub."""

    def __init__(
        self,
        repo_path: Path,
        owner: Optional[str] = None,
        repo: Optional[str] = None,
        token: Optional[str] = None,
        base_url: str = "https://api.github.com",
        timeout: int = 30,
    ) -> None:
        self.repo_path = repo_path
        self.owner = owner
        self.repo = repo
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token = token or os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
        if not self.token:
            raise GitHubSyncError(
                "CHIMERA_LAB_CLI_GITHUB_API environment variable not set"
            )
        if not self.owner or not self.repo:
            self.owner, self.repo = self._detect_repo()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "chimera-lab-cli-sync",
            }
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def sync_issues(
        self,
        collection: IssueStateCollection,
        *,
        conflict_strategy: ConflictResolution = ConflictResolution.MANUAL,
    ) -> SyncResult:
        """Synchronize IssueStateCollection with GitHub issues."""

        result = SyncResult(success=True, entity_type="issues")
        try:
            remote_items = self._paginate(
                f"/repos/{self.owner}/{self.repo}/issues",
                params={"state": "all", "per_page": 100},
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return result

        remote_map = {
            item["number"]: item
            for item in remote_items
            if "pull_request" not in item
        }
        processed_remote_ids: set[int] = set()

        for issue in collection.issues:
            if issue.github_id:
                processed_remote_ids.add(issue.github_id)
            if issue.status == StateStatus.PLANNED:
                if self._create_issue(issue, result):
                    processed_remote_ids.add(issue.github_id or -1)
            elif issue.status == StateStatus.CREATED:
                self._refresh_issue_from_remote(issue, remote_map.get(issue.github_id), result)
            elif issue.status == StateStatus.UPDATED:
                self._update_issue(issue, remote_map.get(issue.github_id), result, conflict_strategy)
            elif issue.status == StateStatus.DELETED:
                self._delete_issue(issue, result)
            elif issue.status == StateStatus.SYNCED:
                self._refresh_issue_from_remote(issue, remote_map.get(issue.github_id), result)
            elif issue.status == StateStatus.CONFLICT:
                self._resolve_issue_conflict(issue, remote_map.get(issue.github_id), result, conflict_strategy)

        # Import remote issues not tracked locally
        for github_id, remote in remote_map.items():
            if github_id in processed_remote_ids:
                continue
            new_issue = IssueState(
                local_id=collection.get_next_local_id(),
                github_id=github_id,
                title=remote["title"],
                body=remote.get("body"),
                state=remote["state"],
                labels=[label["name"] for label in remote.get("labels", [])],
                milestone=(remote.get("milestone") or {}).get("title"),
                assignees=[assignee["login"] for assignee in remote.get("assignees", [])],
                status=StateStatus.SYNCED,
            )
            new_issue.mark_synced(remote.get("updated_at"))
            collection.issues.append(new_issue)
            result.synced += 1

        collection.touch()
        return result

    def sync_milestones(
        self,
        collection: MilestoneStateCollection,
        *,
        conflict_strategy: ConflictResolution = ConflictResolution.MANUAL,
    ) -> SyncResult:
        """Synchronize MilestoneStateCollection with GitHub milestones."""

        result = SyncResult(success=True, entity_type="milestones")
        try:
            remote_items = self._paginate(
                f"/repos/{self.owner}/{self.repo}/milestones",
                params={"state": "all", "per_page": 100},
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return result

        remote_map = {item["number"]: item for item in remote_items}
        processed_remote_ids: set[int] = set()

        for milestone in collection.milestones:
            if milestone.github_id:
                processed_remote_ids.add(milestone.github_id)
            if milestone.status == StateStatus.PLANNED:
                if self._create_milestone(milestone, result):
                    processed_remote_ids.add(milestone.github_id or -1)
            elif milestone.status == StateStatus.CREATED:
                self._refresh_milestone_from_remote(milestone, remote_map.get(milestone.github_id), result)
            elif milestone.status == StateStatus.UPDATED:
                self._update_milestone(milestone, remote_map.get(milestone.github_id), result, conflict_strategy)
            elif milestone.status == StateStatus.DELETED:
                self._delete_milestone(milestone, result)
            elif milestone.status == StateStatus.SYNCED:
                self._refresh_milestone_from_remote(milestone, remote_map.get(milestone.github_id), result)
            elif milestone.status == StateStatus.CONFLICT:
                self._resolve_milestone_conflict(milestone, remote_map.get(milestone.github_id), result, conflict_strategy)

        for github_id, remote in remote_map.items():
            if github_id in processed_remote_ids:
                continue
            new_ms = MilestoneState(
                local_id=collection.get_next_local_id(),
                github_id=github_id,
                title=remote["title"],
                description=remote.get("description"),
                due_on=remote.get("due_on"),
                state=remote["state"],
                open_issues=remote.get("open_issues", 0),
                closed_issues=remote.get("closed_issues", 0),
                status=StateStatus.SYNCED,
            )
            new_ms.mark_synced(remote.get("updated_at"))
            collection.milestones.append(new_ms)
            result.synced += 1

        collection.touch()
        return result

    def sync_labels(
        self,
        collection: LabelStateCollection,
        *,
        conflict_strategy: ConflictResolution = ConflictResolution.MANUAL,
    ) -> SyncResult:
        """Synchronize LabelStateCollection with GitHub labels."""

        result = SyncResult(success=True, entity_type="labels")
        try:
            remote_items = self._paginate(
                f"/repos/{self.owner}/{self.repo}/labels",
                params={"per_page": 100},
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return result

        remote_by_id = {item["id"]: item for item in remote_items}
        remote_by_name = {item["name"]: item for item in remote_items}
        processed_remote_ids: set[int] = set()

        for label in collection.labels:
            remote = None
            if label.github_id and label.github_id in remote_by_id:
                remote = remote_by_id[label.github_id]
                processed_remote_ids.add(label.github_id)
            elif label.name in remote_by_name:
                remote = remote_by_name[label.name]
                processed_remote_ids.add(remote["id"])
                label.github_id = remote["id"]

            if label.status == StateStatus.PLANNED:
                self._create_label(label, result)
            elif label.status == StateStatus.CREATED:
                self._refresh_label_from_remote(label, remote, result)
            elif label.status == StateStatus.UPDATED:
                self._update_label(label, remote, result, conflict_strategy)
            elif label.status == StateStatus.DELETED:
                self._delete_label(label, result)
            elif label.status == StateStatus.SYNCED:
                self._refresh_label_from_remote(label, remote, result)
            elif label.status == StateStatus.CONFLICT:
                self._resolve_label_conflict(label, remote, result, conflict_strategy)

        for remote in remote_items:
            remote_id = remote["id"]
            if remote_id in processed_remote_ids:
                continue
            new_label = LabelState(
                local_id=collection.get_next_local_id(),
                github_id=remote_id,
                name=remote["name"],
                color=remote["color"],
                description=remote.get("description"),
                status=StateStatus.SYNCED,
            )
            new_label.mark_synced(remote.get("updated_at"))
            collection.labels.append(new_label)
            result.synced += 1

        collection.touch()
        return result

    # ------------------------------------------------------------------
    # Issue helpers
    # ------------------------------------------------------------------

    def _create_issue(self, issue: IssueState, result: SyncResult) -> bool:
        if issue.status != StateStatus.PLANNED:
            return False
        payload = self._issue_payload(issue)
        try:
            data = self._request("post", f"/repos/{self.owner}/{self.repo}/issues", json=payload)
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return False
        issue.mark_created(data["number"], data.get("updated_at"))
        issue.title = data["title"]
        issue.body = data.get("body")
        issue.state = data["state"]
        issue.labels = [label["name"] for label in data.get("labels", [])]
        issue.milestone = (data.get("milestone") or {}).get("title")
        issue.assignees = [assignee["login"] for assignee in data.get("assignees", [])]
        issue.mark_synced(data.get("updated_at"))
        result.created += 1
        return True

    def _update_issue(
        self,
        issue: IssueState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        conflict_strategy: ConflictResolution,
    ) -> None:
        if not issue.github_id:
            result.success = False
            result.errors.append(
                f"Issue #{issue.local_id} has no GitHub ID; cannot update"
            )
            return
        if remote and self._remote_is_newer(issue, remote.get("updated_at")):
            conflict = self._issue_conflict(issue, remote)
            if not self._handle_issue_conflict(issue, remote, conflict, result, conflict_strategy):
                result.conflicts.append(conflict)
                issue.mark_conflict()
            return
        payload = self._issue_payload(issue)
        try:
            data = self._request(
                "patch",
                f"/repos/{self.owner}/{self.repo}/issues/{issue.github_id}",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        issue.mark_synced(data.get("updated_at"))
        issue.state = data["state"]
        result.updated += 1

    def _delete_issue(self, issue: IssueState, result: SyncResult) -> None:
        if not issue.github_id:
            issue.status = StateStatus.SYNCED
            return
        payload = {"state": "closed"}
        try:
            data = self._request(
                "patch",
                f"/repos/{self.owner}/{self.repo}/issues/{issue.github_id}",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        issue.state = data["state"]
        issue.mark_synced(data.get("updated_at"))
        issue.status = StateStatus.SYNCED
        result.deleted += 1

    def _refresh_issue_from_remote(
        self,
        issue: IssueState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
    ) -> None:
        if not remote:
            return
        if not issue.sync.github_updated_at or self._remote_is_newer(issue, remote.get("updated_at")):
            issue.title = remote["title"]
            issue.body = remote.get("body")
            issue.state = remote["state"]
            issue.labels = [label["name"] for label in remote.get("labels", [])]
            issue.milestone = (remote.get("milestone") or {}).get("title")
            issue.assignees = [assignee["login"] for assignee in remote.get("assignees", [])]
            issue.mark_synced(remote.get("updated_at"))
            issue.status = StateStatus.SYNCED
            result.synced += 1

    def _issue_payload(self, issue: IssueState) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "title": issue.title,
            "body": issue.body or "",
            "labels": issue.labels,
            "state": issue.state,
        }
        if issue.milestone:
            payload["milestone"] = issue.milestone
        if issue.assignees:
            payload["assignees"] = issue.assignees
        return payload

    def _issue_conflict(self, issue: IssueState, remote: Dict[str, Any]) -> SyncConflict:
        return SyncConflict(
            entity_type="issue",
            local_id=issue.local_id,
            github_id=issue.github_id,
            field="metadata",
            local_value=issue.model_dump(),
            remote_value=self._remote_issue_snapshot(remote),
            local_updated_at=issue.sync.updated_at,
            remote_updated_at=remote.get("updated_at") or "",
        )

    def _handle_issue_conflict(
        self,
        issue: IssueState,
        remote: Dict[str, Any],
        conflict: SyncConflict,
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> bool:
        if strategy == ConflictResolution.REMOTE:
            self._refresh_issue_from_remote(issue, remote, result)
            conflict.resolution = ConflictResolution.REMOTE
            return True
        if strategy == ConflictResolution.LOCAL:
            payload = self._issue_payload(issue)
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/issues/{issue.github_id}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            issue.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.LOCAL
            result.updated += 1
            return True
        if strategy == ConflictResolution.MERGE:
            merged_labels = sorted({*issue.labels, *[l["name"] for l in remote.get("labels", [])]})
            issue.labels = merged_labels
            payload = self._issue_payload(issue)
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/issues/{issue.github_id}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            issue.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.MERGE
            result.updated += 1
            return True
        return False

    def _resolve_issue_conflict(
        self,
        issue: IssueState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> None:
        if not remote:
            return
        conflict = self._issue_conflict(issue, remote)
        if self._handle_issue_conflict(issue, remote, conflict, result, strategy):
            issue.status = StateStatus.SYNCED
        else:
            result.conflicts.append(conflict)

    def _remote_issue_snapshot(self, remote: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "title": remote.get("title"),
            "body": remote.get("body"),
            "state": remote.get("state"),
            "labels": [label["name"] for label in remote.get("labels", [])],
            "milestone": (remote.get("milestone") or {}).get("title"),
            "assignees": [assignee["login"] for assignee in remote.get("assignees", [])],
        }

    # ------------------------------------------------------------------
    # Milestone helpers
    # ------------------------------------------------------------------

    def _create_milestone(self, milestone: MilestoneState, result: SyncResult) -> bool:
        if milestone.status != StateStatus.PLANNED:
            return False
        payload = {
            "title": milestone.title,
            "description": milestone.description or "",
            "state": milestone.state,
        }
        if milestone.due_on:
            payload["due_on"] = milestone.due_on
        try:
            data = self._request(
                "post",
                f"/repos/{self.owner}/{self.repo}/milestones",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return False
        milestone.mark_created(data["number"], data.get("updated_at"))
        milestone.state = data["state"]
        milestone.open_issues = data.get("open_issues", 0)
        milestone.closed_issues = data.get("closed_issues", 0)
        milestone.mark_synced(data.get("updated_at"))
        result.created += 1
        return True

    def _update_milestone(
        self,
        milestone: MilestoneState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        conflict_strategy: ConflictResolution,
    ) -> None:
        if not milestone.github_id:
            result.success = False
            result.errors.append(
                f"Milestone #{milestone.local_id} has no GitHub ID; cannot update"
            )
            return
        if remote and self._remote_is_newer(milestone, remote.get("updated_at")):
            conflict = self._milestone_conflict(milestone, remote)
            if not self._handle_milestone_conflict(milestone, remote, conflict, result, conflict_strategy):
                result.conflicts.append(conflict)
                milestone.mark_conflict()
            return
        payload: Dict[str, Any] = {
            "title": milestone.title,
            "description": milestone.description or "",
            "state": milestone.state,
        }
        if milestone.due_on:
            payload["due_on"] = milestone.due_on
        try:
            data = self._request(
                "patch",
                f"/repos/{self.owner}/{self.repo}/milestones/{milestone.github_id}",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        milestone.mark_synced(data.get("updated_at"))
        milestone.state = data["state"]
        milestone.open_issues = data.get("open_issues", 0)
        milestone.closed_issues = data.get("closed_issues", 0)
        result.updated += 1

    def _delete_milestone(self, milestone: MilestoneState, result: SyncResult) -> None:
        if not milestone.github_id:
            milestone.status = StateStatus.SYNCED
            return
        try:
            self._request(
                "delete",
                f"/repos/{self.owner}/{self.repo}/milestones/{milestone.github_id}",
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        milestone.status = StateStatus.SYNCED
        result.deleted += 1

    def _refresh_milestone_from_remote(
        self,
        milestone: MilestoneState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
    ) -> None:
        if not remote:
            return
        if not milestone.sync.github_updated_at or self._remote_is_newer(milestone, remote.get("updated_at")):
            milestone.title = remote["title"]
            milestone.description = remote.get("description")
            milestone.due_on = remote.get("due_on")
            milestone.state = remote["state"]
            milestone.open_issues = remote.get("open_issues", 0)
            milestone.closed_issues = remote.get("closed_issues", 0)
            milestone.mark_synced(remote.get("updated_at"))
            milestone.status = StateStatus.SYNCED
            result.synced += 1

    def _milestone_conflict(self, milestone: MilestoneState, remote: Dict[str, Any]) -> SyncConflict:
        return SyncConflict(
            entity_type="milestone",
            local_id=milestone.local_id,
            github_id=milestone.github_id,
            field="metadata",
            local_value=milestone.model_dump(),
            remote_value=self._remote_milestone_snapshot(remote),
            local_updated_at=milestone.sync.updated_at,
            remote_updated_at=remote.get("updated_at") or "",
        )

    def _handle_milestone_conflict(
        self,
        milestone: MilestoneState,
        remote: Dict[str, Any],
        conflict: SyncConflict,
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> bool:
        if strategy == ConflictResolution.REMOTE:
            self._refresh_milestone_from_remote(milestone, remote, result)
            conflict.resolution = ConflictResolution.REMOTE
            return True
        if strategy == ConflictResolution.LOCAL:
            payload = {
                "title": milestone.title,
                "description": milestone.description or "",
                "state": milestone.state,
            }
            if milestone.due_on:
                payload["due_on"] = milestone.due_on
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/milestones/{milestone.github_id}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            milestone.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.LOCAL
            result.updated += 1
            return True
        if strategy == ConflictResolution.MERGE:
            milestone.description = milestone.description or remote.get("description")
            if not milestone.due_on:
                milestone.due_on = remote.get("due_on")
            payload = {
                "title": milestone.title,
                "description": milestone.description or "",
                "state": milestone.state,
            }
            if milestone.due_on:
                payload["due_on"] = milestone.due_on
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/milestones/{milestone.github_id}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            milestone.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.MERGE
            result.updated += 1
            return True
        return False

    def _resolve_milestone_conflict(
        self,
        milestone: MilestoneState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> None:
        if not remote:
            return
        conflict = self._milestone_conflict(milestone, remote)
        if self._handle_milestone_conflict(milestone, remote, conflict, result, strategy):
            milestone.status = StateStatus.SYNCED
        else:
            result.conflicts.append(conflict)

    def _remote_milestone_snapshot(self, remote: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "title": remote.get("title"),
            "description": remote.get("description"),
            "due_on": remote.get("due_on"),
            "state": remote.get("state"),
            "open_issues": remote.get("open_issues", 0),
            "closed_issues": remote.get("closed_issues", 0),
        }

    # ------------------------------------------------------------------
    # Label helpers
    # ------------------------------------------------------------------

    def _create_label(self, label: LabelState, result: SyncResult) -> None:
        if label.status != StateStatus.PLANNED:
            return
        payload = {
            "name": label.name,
            "color": label.color,
            "description": label.description or "",
        }
        try:
            data = self._request(
                "post",
                f"/repos/{self.owner}/{self.repo}/labels",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        label.github_id = data.get("id")
        label.name = data["name"]
        label.color = data["color"]
        label.description = data.get("description")
        label.mark_synced(data.get("updated_at"))
        label.status = StateStatus.SYNCED
        result.created += 1

    def _update_label(
        self,
        label: LabelState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        conflict_strategy: ConflictResolution,
    ) -> None:
        target_name = remote["name"] if remote else label.name
        if remote and self._remote_is_newer(label, remote.get("updated_at")):
            conflict = self._label_conflict(label, remote)
            if not self._handle_label_conflict(label, remote, conflict, result, conflict_strategy):
                result.conflicts.append(conflict)
                label.mark_conflict()
            return
        payload = {
            "name": label.name,
            "color": label.color,
            "description": label.description or "",
        }
        try:
            data = self._request(
                "patch",
                f"/repos/{self.owner}/{self.repo}/labels/{target_name}",
                json=payload,
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        label.github_id = data.get("id")
        label.name = data["name"]
        label.color = data["color"]
        label.description = data.get("description")
        label.mark_synced(data.get("updated_at"))
        result.updated += 1

    def _delete_label(self, label: LabelState, result: SyncResult) -> None:
        target = label.name
        try:
            self._request(
                "delete",
                f"/repos/{self.owner}/{self.repo}/labels/{target}",
            )
        except GitHubSyncError as exc:
            result.success = False
            result.errors.append(str(exc))
            return
        label.status = StateStatus.SYNCED
        result.deleted += 1

    def _refresh_label_from_remote(
        self,
        label: LabelState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
    ) -> None:
        if not remote:
            return
        if not label.sync.github_updated_at or self._remote_is_newer(label, remote.get("updated_at")):
            label.github_id = remote.get("id")
            label.name = remote["name"]
            label.color = remote["color"]
            label.description = remote.get("description")
            label.mark_synced(remote.get("updated_at"))
            label.status = StateStatus.SYNCED
            result.synced += 1

    def _label_conflict(self, label: LabelState, remote: Dict[str, Any]) -> SyncConflict:
        return SyncConflict(
            entity_type="label",
            local_id=label.local_id,
            github_id=label.github_id,
            field="metadata",
            local_value=label.model_dump(),
            remote_value=self._remote_label_snapshot(remote),
            local_updated_at=label.sync.updated_at,
            remote_updated_at=remote.get("updated_at") or "",
        )

    def _handle_label_conflict(
        self,
        label: LabelState,
        remote: Dict[str, Any],
        conflict: SyncConflict,
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> bool:
        target_name = remote["name"]
        if strategy == ConflictResolution.REMOTE:
            self._refresh_label_from_remote(label, remote, result)
            conflict.resolution = ConflictResolution.REMOTE
            return True
        if strategy == ConflictResolution.LOCAL:
            payload = {
                "name": label.name,
                "color": label.color,
                "description": label.description or "",
            }
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/labels/{target_name}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            label.github_id = data.get("id")
            label.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.LOCAL
            result.updated += 1
            return True
        if strategy == ConflictResolution.MERGE:
            label.description = label.description or remote.get("description")
            if not label.color:
                label.color = remote.get("color", label.color)
            payload = {
                "name": label.name,
                "color": label.color,
                "description": label.description or "",
            }
            try:
                data = self._request(
                    "patch",
                    f"/repos/{self.owner}/{self.repo}/labels/{target_name}",
                    json=payload,
                )
            except GitHubSyncError as exc:
                result.success = False
                result.errors.append(str(exc))
                return False
            label.github_id = data.get("id")
            label.mark_synced(data.get("updated_at"))
            conflict.resolution = ConflictResolution.MERGE
            result.updated += 1
            return True
        return False

    def _resolve_label_conflict(
        self,
        label: LabelState,
        remote: Optional[Dict[str, Any]],
        result: SyncResult,
        strategy: ConflictResolution,
    ) -> None:
        if not remote:
            return
        conflict = self._label_conflict(label, remote)
        if self._handle_label_conflict(label, remote, conflict, result, strategy):
            label.status = StateStatus.SYNCED
        else:
            result.conflicts.append(conflict)

    def _remote_label_snapshot(self, remote: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "name": remote.get("name"),
            "color": remote.get("color"),
            "description": remote.get("description"),
        }

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _remote_is_newer(self, entity: Any, remote_updated_at: Optional[str]) -> bool:
        remote_dt = _parse_iso8601(remote_updated_at)
        local_dt = _parse_iso8601(entity.sync.github_updated_at)
        if not remote_dt or not local_dt:
            return bool(remote_dt)
        return remote_dt > local_dt

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        response = self.session.request(
            method=method.upper(),
            url=url,
            params=params,
            json=json,
            timeout=self.timeout,
        )
        if response.status_code >= 400:
            raise GitHubSyncError(
                f"{method.upper()} {path} failed ({response.status_code}): {response.text.strip()}"
            )
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    def _paginate(
        self,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
    ) -> List[Any]:
        items: List[Any] = []
        page = 1
        per_page = (params or {}).get("per_page", 100)
        while True:
            page_params = dict(params or {})
            page_params["page"] = page
            page_params["per_page"] = per_page
            data = self._request("get", path, params=page_params)
            if not isinstance(data, list):
                raise GitHubSyncError("Expected list response from GitHub")
            items.extend(data)
            if len(data) < per_page:
                break
            page += 1
        return items

    def _detect_repo(self) -> Tuple[str, str]:
        try:
            result = subprocess.run(
                ["git", "remote", "get-url", "origin"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
            raise GitHubSyncError(f"Failed to inspect git remote: {exc}") from exc
        if result.returncode != 0:
            raise GitHubSyncError("Could not read git remote origin")
        url = result.stdout.strip()
        match = re.search(r"[:/]([^/]+)/([^/.]+)(?:\.git)?$", url)
        if not match:
            raise GitHubSyncError(f"Cannot parse owner/repo from URL: {url}")
        owner, repo = match.groups()
        return owner, repo
