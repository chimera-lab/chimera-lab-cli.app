"""State management models for issues, milestones, and labels.

Provides local state tracking with GitHub synchronization support:
- StateStatus: Enum for tracking entity lifecycle (planned, created, synced, etc.)
- IssueState: Local issue with sync status
- MilestoneState: Local milestone with sync status
- LabelState: Local label with sync status
- Conflict detection and resolution strategies
- Bulk operation support

Architecture:
- Local state stored in: {repo}/.chimera-lab/meta.json (sections: issues, milestones, labels)
- Each entity tracks: local data + GitHub sync status + timestamps
- Sync logic detects: new, modified, deleted entities
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ============================================================================
# State Status Enum
# ============================================================================


class StateStatus(str, Enum):
    """Status of an entity in the local/GitHub synchronization workflow.
    
    Lifecycle:
        planned -> created -> synced -> updated -> synced -> deleted
        
    States:
        - planned: Entity defined locally, not yet created on GitHub
        - created: Entity created on GitHub, pending first sync confirmation
        - synced: Entity synchronized with GitHub (no local changes)
        - updated: Entity modified locally, pending sync to GitHub
        - deleted: Entity marked for deletion, pending removal from GitHub
        - conflict: Entity has conflicting changes (local vs GitHub)
    """

    PLANNED = "planned"
    CREATED = "created"
    SYNCED = "synced"
    UPDATED = "updated"
    DELETED = "deleted"
    CONFLICT = "conflict"

    def is_pending_sync(self) -> bool:
        """Check if entity needs synchronization with GitHub."""
        return self in (
            StateStatus.PLANNED,
            StateStatus.CREATED,
            StateStatus.UPDATED,
            StateStatus.DELETED,
        )

    def is_stable(self) -> bool:
        """Check if entity is synchronized and stable."""
        return self == StateStatus.SYNCED

    def needs_resolution(self) -> bool:
        """Check if entity has conflicts needing resolution."""
        return self == StateStatus.CONFLICT


# ============================================================================
# Sync Metadata
# ============================================================================


class SyncMetadata(BaseModel):
    """Metadata for tracking synchronization state.
    
    Tracks when entities were created, updated, and last synced with GitHub.
    Used to detect conflicts and determine sync strategy.
    """

    model_config = ConfigDict(extra="ignore")

    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 timestamp of local creation"
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 timestamp of last local modification"
    )
    synced_at: Optional[str] = Field(
        default=None,
        description="ISO 8601 timestamp of last successful sync with GitHub"
    )
    github_updated_at: Optional[str] = Field(
        default=None,
        description="ISO 8601 timestamp from GitHub (for conflict detection)"
    )

    def touch(self) -> None:
        """Update the updated_at timestamp to current UTC time."""
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def mark_synced(self, github_updated_at: Optional[str] = None) -> None:
        """Mark entity as synced with GitHub.
        
        Args:
            github_updated_at: Optional GitHub timestamp to track
        """
        now = datetime.now(timezone.utc).isoformat()
        self.synced_at = now
        if github_updated_at:
            self.github_updated_at = github_updated_at


# ============================================================================
# Base State Model
# ============================================================================


class BaseState(BaseModel):
    """Base model for stateful entities (issues, milestones, labels).
    
    Provides common fields and methods for tracking sync state.
    """

    model_config = ConfigDict(extra="ignore")

    # Local identifier (auto-incremented, local only)
    local_id: int = Field(
        description="Local ID (unique within this repository)"
    )

    # GitHub identifier (None until created on GitHub)
    # Note: Can be int (issues, milestones) or str (labels use node IDs)
    github_id: Optional[Union[int, str]] = Field(
        default=None,
        description="GitHub ID (None until created remotely)"
    )

    # Sync state
    status: StateStatus = Field(
        default=StateStatus.PLANNED,
        description="Current synchronization status"
    )

    # Sync metadata
    sync: SyncMetadata = Field(
        default_factory=SyncMetadata,
        description="Synchronization timestamps and metadata"
    )

    def is_on_github(self) -> bool:
        """Check if entity exists on GitHub."""
        return self.github_id is not None

    def mark_created(self, github_id: Union[int, str], github_updated_at: Optional[str] = None) -> None:
        """Mark entity as created on GitHub.
        
        Args:
            github_id: GitHub ID assigned to entity (int for issues/milestones, str for labels)
            github_updated_at: Optional GitHub timestamp
        """
        self.github_id = github_id
        self.status = StateStatus.CREATED
        self.sync.mark_synced(github_updated_at)

    def mark_updated(self) -> None:
        """Mark entity as locally updated (needs sync)."""
        self.status = StateStatus.UPDATED
        self.sync.touch()

    def mark_deleted(self) -> None:
        """Mark entity for deletion."""
        self.status = StateStatus.DELETED
        self.sync.touch()

    def mark_synced(self, github_updated_at: Optional[str] = None) -> None:
        """Mark entity as synchronized with GitHub.
        
        Args:
            github_updated_at: Optional GitHub timestamp
        """
        self.status = StateStatus.SYNCED
        self.sync.mark_synced(github_updated_at)

    def mark_conflict(self) -> None:
        """Mark entity as having sync conflicts."""
        self.status = StateStatus.CONFLICT
        self.sync.touch()


# ============================================================================
# Issue State
# ============================================================================


class IssueState(BaseState):
    """Local state for GitHub issues with sync tracking.
    
    Stores issue data locally and tracks synchronization with GitHub.
    Supports conflict detection and resolution.
    
    Example:
        {
            "local_id": 1,
            "github_id": 42,
            "status": "synced",
            "title": "Add new feature",
            "body": "Description...",
            "milestone": "v1.0",
            "labels": ["enhancement", "priority:high"],
            "assignees": ["user1"],
            "state": "open",
            "sync": {
                "created_at": "2025-12-26T10:00:00Z",
                "updated_at": "2025-12-26T11:00:00Z",
                "synced_at": "2025-12-26T11:00:00Z"
            }
        }
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "local_id": 1,
                "github_id": 42,
                "status": "synced",
                "title": "Add authentication",
                "labels": ["enhancement"]
            }
        }
    )

    # Issue content
    title: str = Field(
        description="Issue title",
        min_length=1
    )
    body: Optional[str] = Field(
        default=None,
        description="Issue description/body"
    )

    # Associations
    milestone: Optional[str] = Field(
        default=None,
        description="Associated milestone title"
    )
    labels: List[str] = Field(
        default_factory=list,
        description="Issue labels"
    )
    assignees: List[str] = Field(
        default_factory=list,
        description="Assigned users (GitHub usernames)"
    )

    # Issue state
    state: str = Field(
        default="open",
        description="Issue state (open/closed)"
    )

    # Metadata
    estimate_hours: Optional[int] = Field(
        default=None,
        description="Estimated hours to complete",
        ge=0
    )

    @field_validator("state")
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate issue state is valid."""
        if v not in ("open", "closed"):
            raise ValueError("state must be 'open' or 'closed'")
        return v

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate title is not empty."""
        if not v or not v.strip():
            raise ValueError("title cannot be empty")
        return v.strip()


# ============================================================================
# Milestone State
# ============================================================================


class MilestoneState(BaseState):
    """Local state for GitHub milestones with sync tracking.
    
    Stores milestone data locally and tracks synchronization with GitHub.
    Supports progress tracking and due dates.
    
    Example:
        {
            "local_id": 1,
            "github_id": 5,
            "status": "synced",
            "title": "v1.0 - Initial Release",
            "description": "First stable release",
            "due_on": "2025-12-31T23:59:59Z",
            "state": "open",
            "sync": {
                "created_at": "2025-12-01T10:00:00Z",
                "synced_at": "2025-12-01T10:05:00Z"
            }
        }
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "local_id": 1,
                "github_id": 5,
                "status": "synced",
                "title": "v1.0",
                "state": "open"
            }
        }
    )

    # Milestone content
    title: str = Field(
        description="Milestone title",
        min_length=1
    )
    description: Optional[str] = Field(
        default=None,
        description="Milestone description"
    )

    # Timeline
    due_on: Optional[str] = Field(
        default=None,
        description="ISO 8601 due date"
    )

    # Milestone state
    state: str = Field(
        default="open",
        description="Milestone state (open/closed)"
    )

    # Progress tracking (calculated from GitHub)
    open_issues: int = Field(
        default=0,
        description="Number of open issues",
        ge=0
    )
    closed_issues: int = Field(
        default=0,
        description="Number of closed issues",
        ge=0
    )

    @field_validator("state")
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate milestone state is valid."""
        if v not in ("open", "closed"):
            raise ValueError("state must be 'open' or 'closed'")
        return v

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate title is not empty."""
        if not v or not v.strip():
            raise ValueError("title cannot be empty")
        return v.strip()

    def completion_percentage(self) -> float:
        """Calculate completion percentage.
        
        Returns:
            Percentage of closed issues (0-100)
        """
        total = self.open_issues + self.closed_issues
        if total == 0:
            return 0.0
        return (self.closed_issues / total) * 100


# ============================================================================
# Label State
# ============================================================================


class LabelState(BaseState):
    """Local state for GitHub labels with sync tracking.
    
    Stores label data locally and tracks synchronization with GitHub.
    Supports color validation and description.
    
    Example:
        {
            "local_id": 1,
            "github_id": 123,
            "status": "synced",
            "name": "priority:high",
            "color": "d73a4a",
            "description": "High priority item",
            "sync": {
                "created_at": "2025-12-01T10:00:00Z",
                "synced_at": "2025-12-01T10:05:00Z"
            }
        }
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "local_id": 1,
                "github_id": 123,
                "status": "synced",
                "name": "bug",
                "color": "d73a4a"
            }
        }
    )

    # Label content
    name: str = Field(
        description="Label name",
        min_length=1
    )
    color: str = Field(
        description="Label color (hex without #)",
        pattern=r"^[0-9a-fA-F]{6}$"
    )
    description: Optional[str] = Field(
        default=None,
        description="Label description"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate name is not empty."""
        if not v or not v.strip():
            raise ValueError("name cannot be empty")
        return v.strip()

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: str) -> str:
        """Validate color is valid hex."""
        if not v:
            raise ValueError("color cannot be empty")
        # Remove # if present
        v = v.lstrip("#")
        if len(v) != 6:
            raise ValueError("color must be 6-character hex (without #)")
        try:
            int(v, 16)
        except ValueError:
            raise ValueError("color must be valid hex")
        return v.lower()


# ============================================================================
# State Collections
# ============================================================================


class IssueStateCollection(BaseModel):
    """Collection of issue states for a repository.
    
    Structure (in meta.json):
        {
            "org": ["default"],  # References to org groups
            "local": [...]       # Local issues
        }
    """

    model_config = ConfigDict(extra="ignore")

    org: List[str] = Field(
        default_factory=list,
        description="References to organization-wide issue groups"
    )
    local: List[IssueState] = Field(
        default_factory=list,
        description="Local issues with state tracking"
    )

    def get_next_local_id(self) -> int:
        """Get next available local ID.
        
        Returns:
            Next local_id to use
        """
        if not self.local:
            return 1
        return max(issue.local_id for issue in self.local) + 1

    def get_by_local_id(self, local_id: int) -> Optional[IssueState]:
        """Get issue by local ID.
        
        Args:
            local_id: Local ID to search for
            
        Returns:
            IssueState if found, None otherwise
        """
        for issue in self.local:
            if issue.local_id == local_id:
                return issue
        return None

    def get_by_github_id(self, github_id: int) -> Optional[IssueState]:
        """Get issue by GitHub ID.
        
        Args:
            github_id: GitHub ID to search for
            
        Returns:
            IssueState if found, None otherwise
        """
        for issue in self.local:
            if issue.github_id == github_id:
                return issue
        return None

    def filter_by_status(self, status: StateStatus) -> List[IssueState]:
        """Filter issues by status.
        
        Args:
            status: Status to filter by
            
        Returns:
            List of issues with matching status
        """
        return [issue for issue in self.local if issue.status == status]

    def get_pending_sync(self) -> List[IssueState]:
        """Get all issues that need synchronization.
        
        Returns:
            List of issues with pending sync status
        """
        return [issue for issue in self.local if issue.status.is_pending_sync()]


class MilestoneStateCollection(BaseModel):
    """Collection of milestone states for a repository.
    
    Structure (in meta.json):
        {
            "org": ["default"],  # References to org groups
            "local": [...]       # Local milestones
        }
    """

    model_config = ConfigDict(extra="ignore")

    org: List[str] = Field(
        default_factory=list,
        description="References to organization-wide milestone groups"
    )
    local: List[MilestoneState] = Field(
        default_factory=list,
        description="Local milestones with state tracking"
    )

    def get_next_local_id(self) -> int:
        """Get next available local ID."""
        if not self.local:
            return 1
        return max(ms.local_id for ms in self.local) + 1

    def get_by_local_id(self, local_id: int) -> Optional[MilestoneState]:
        """Get milestone by local ID."""
        for milestone in self.local:
            if milestone.local_id == local_id:
                return milestone
        return None

    def get_by_github_id(self, github_id: int) -> Optional[MilestoneState]:
        """Get milestone by GitHub ID."""
        for milestone in self.local:
            if milestone.github_id == github_id:
                return milestone
        return None

    def filter_by_status(self, status: StateStatus) -> List[MilestoneState]:
        """Filter milestones by status."""
        return [ms for ms in self.local if ms.status == status]

    def get_pending_sync(self) -> List[MilestoneState]:
        """Get all milestones that need synchronization."""
        return [ms for ms in self.local if ms.status.is_pending_sync()]


class LabelStateCollection(BaseModel):
    """Collection of label states for a repository.
    
    Structure (in meta.json):
        {
            "org": ["common", "general"],  # References to org groups
            "local": [...]                  # Local labels
        }
    """

    model_config = ConfigDict(extra="ignore")

    org: List[str] = Field(
        default_factory=list,
        description="References to organization-wide label groups"
    )
    local: List[LabelState] = Field(
        default_factory=list,
        description="Local labels with state tracking"
    )

    def get_next_local_id(self) -> int:
        """Get next available local ID."""
        if not self.local:
            return 1
        return max(label.local_id for label in self.local) + 1

    def get_by_local_id(self, local_id: int) -> Optional[LabelState]:
        """Get label by local ID."""
        for label in self.local:
            if label.local_id == local_id:
                return label
        return None

    def get_by_github_id(self, github_id: int) -> Optional[LabelState]:
        """Get label by GitHub ID."""
        for label in self.local:
            if label.github_id == github_id:
                return label
        return None

    def get_by_name(self, name: str) -> Optional[LabelState]:
        """Get label by name."""
        for label in self.local:
            if label.name == name:
                return label
        return None

    def filter_by_status(self, status: StateStatus) -> List[LabelState]:
        """Filter labels by status."""
        return [label for label in self.local if label.status == status]

    def get_pending_sync(self) -> List[LabelState]:
        """Get all labels that need synchronization."""
        return [label for label in self.local if label.status.is_pending_sync()]


# ============================================================================
# Conflict Resolution
# ============================================================================


class ConflictResolution(str, Enum):
    """Strategy for resolving sync conflicts.
    
    Strategies:
        - local: Keep local version, overwrite GitHub
        - remote: Keep GitHub version, overwrite local
        - merge: Attempt automatic merge (fails if not possible)
        - manual: Require manual resolution
    """

    LOCAL = "local"
    REMOTE = "remote"
    MERGE = "merge"
    MANUAL = "manual"


class SyncConflict(BaseModel):
    """Represents a synchronization conflict.
    
    Occurs when both local and GitHub versions have been modified
    since last sync.
    """

    model_config = ConfigDict(extra="ignore")

    entity_type: str = Field(
        description="Type of entity (issue/milestone/label)"
    )
    local_id: int = Field(
        description="Local ID of conflicting entity"
    )
    github_id: Optional[int] = Field(
        default=None,
        description="GitHub ID of conflicting entity"
    )
    field: Optional[str] = Field(
        default=None,
        description="Specific field with conflict (or None for entire entity)"
    )
    local_value: Any = Field(
        description="Local value"
    )
    remote_value: Any = Field(
        description="GitHub value"
    )
    local_updated_at: str = Field(
        description="Local modification timestamp"
    )
    remote_updated_at: str = Field(
        description="GitHub modification timestamp"
    )
    resolution: Optional[ConflictResolution] = Field(
        default=None,
        description="Resolution strategy applied"
    )

    def is_resolved(self) -> bool:
        """Check if conflict has been resolved."""
        return self.resolution is not None


# ============================================================================
# Sync Result
# ============================================================================


class SyncResult(BaseModel):
    """Result of a synchronization operation.
    
    Provides detailed information about what was synced, conflicts
    encountered, and any errors.
    """

    model_config = ConfigDict(extra="ignore")

    success: bool = Field(
        description="Whether sync completed successfully"
    )
    entity_type: str = Field(
        description="Type of entities synced (issues/milestones/labels)"
    )
    
    # Sync statistics
    created: int = Field(
        default=0,
        description="Number of entities created on GitHub",
        ge=0
    )
    updated: int = Field(
        default=0,
        description="Number of entities updated on GitHub",
        ge=0
    )
    deleted: int = Field(
        default=0,
        description="Number of entities deleted from GitHub",
        ge=0
    )
    synced: int = Field(
        default=0,
        description="Number of entities marked as synced",
        ge=0
    )
    
    # Conflicts and errors
    conflicts: List[SyncConflict] = Field(
        default_factory=list,
        description="Conflicts encountered during sync"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Errors encountered during sync"
    )
    
    synced_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 timestamp of sync operation"
    )

    def has_conflicts(self) -> bool:
        """Check if sync encountered conflicts."""
        return len(self.conflicts) > 0

    def has_errors(self) -> bool:
        """Check if sync encountered errors."""
        return len(self.errors) > 0

    def total_operations(self) -> int:
        """Get total number of sync operations performed."""
        return self.created + self.updated + self.deleted + self.synced


# ============================================================================
# Simplified models for org/local structure (without state tracking)
# ============================================================================


class LocalMilestoneModel(BaseModel):
    """Simplified milestone model for org/local structure."""
    
    model_config = ConfigDict(extra="ignore")
    
    id: int = Field(..., description="Local milestone ID")
    title: str = Field(..., description="Milestone title")
    description: Optional[str] = Field(None, description="Milestone description")
    due_on: Optional[str] = Field(None, description="Due date (ISO 8601)")
    state: str = Field(default="open", description="State (open/closed)")
    open_issues: int = Field(default=0, description="Number of open issues")
    closed_issues: int = Field(default=0, description="Number of closed issues")
    github_id: Optional[int] = Field(None, description="GitHub milestone number")
    modified: bool = Field(default=False, description="Whether milestone has local modifications")


class LocalLabelModel(BaseModel):
    """Simplified label model for org/local structure."""
    
    model_config = ConfigDict(extra="ignore")
    
    id: int = Field(..., description="Local label ID")
    name: str = Field(..., description="Label name")
    color: str = Field(..., description="Label color (hex: RRGGBB)")
    description: Optional[str] = Field(None, description="Label description")
    github_id: Optional[int] = Field(None, description="GitHub label ID")
    modified: bool = Field(default=False, description="Whether label has local modifications")


class MilestoneCollection(BaseModel):
    """Milestones collection with org-wide and local milestones (simplified for push/pull)."""
    
    model_config = ConfigDict(extra="ignore")
    
    org: List[str] = Field(
        default_factory=list,
        description="References to organization-wide milestone groups"
    )
    local: List[LocalMilestoneModel] = Field(
        default_factory=list,
        description="Local repository-specific milestones"
    )


class LabelCollection(BaseModel):
    """Labels collection with org-wide and local labels (simplified for push/pull)."""
    
    model_config = ConfigDict(extra="ignore")
    
    org: List[str] = Field(
        default_factory=list,
        description="References to organization-wide label groups"
    )
    local: List[LocalLabelModel] = Field(
        default_factory=list,
        description="Local repository-specific labels"
    )
