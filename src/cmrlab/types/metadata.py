"""Pydantic models for meta.json structure.

This module defines the consolidated metadata structure where issues, labels,
and milestones are stored within meta.json instead of separate files.
"""

from __future__ import annotations
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, ConfigDict

from cmrlab.types.state import IssueStateCollection, LabelStateCollection, MilestoneStateCollection


class GroupCollection(BaseModel):
    """Collection with org references and repo items.
    
    Structure:
        {
            "org": ["group1", "group2"],  // References to org groups
            "repo": [{...}, {...}]          // Local repository items
        }
    """
    model_config = ConfigDict(extra="ignore")
    
    org: List[str] = Field(
        default_factory=list,
        description="Organization group references"
    )
    repo: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Repository-specific items"
    )


class OrgLevelIssue(BaseModel):
    """Org-level issue format (simple dict in groups)."""
    model_config = ConfigDict(extra="ignore")
    
    title: str
    milestone: Optional[str] = None
    estimate_hours: Optional[int] = None
    body: Optional[str] = None
    labels: List[str] = Field(default_factory=list)
    assignees: List[str] = Field(default_factory=list)
    state: str = "open"


class OrgLevelMilestone(BaseModel):
    """Org-level milestone format (simple dict in groups)."""
    model_config = ConfigDict(extra="ignore")
    
    title: str
    description: Optional[str] = None
    due_on: Optional[str] = None
    state: str = "open"


class OrgLevelLabel(BaseModel):
    """Org-level label format (simple dict in groups)."""
    model_config = ConfigDict(extra="ignore")
    
    name: str
    color: str
    description: Optional[str] = None


class GroupsMetadata(BaseModel):
    """Organization groups section in meta.json.
    
    Structure:
        {
            "issues": {"default": [...]},
            "labels": {"common": [...], "general": [...]},
            "milestones": {"default": [...]}
        }
    """
    model_config = ConfigDict(extra="allow")
    
    issues: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Issue groups by name"
    )
    labels: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Label groups by name"
    )
    milestones: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Milestone groups by name"
    )


class RepoMetadata(BaseModel):
    """Repository metadata section in meta.json."""
    model_config = ConfigDict(extra="ignore")
    
    name: str = Field(default="", description="Repository name")
    template: Optional[str] = Field(default=None, description="Template name")
    type: str = Field(default="", description="Repository type")
    
    # Repository groups (org references + local items)
    issues: GroupCollection = Field(
        default_factory=GroupCollection,
        description="Issues: org group references + repo-specific issues"
    )
    labels: GroupCollection = Field(
        default_factory=GroupCollection,
        description="Labels: org group references + repo-specific labels"
    )
    milestones: GroupCollection = Field(
        default_factory=GroupCollection,
        description="Milestones: org group references + repo-specific milestones"
    )


class OrgMetadata(BaseModel):
    """Organization metadata section in meta.json."""
    model_config = ConfigDict(extra="ignore")
    
    name: str = Field(default="", description="Organization name")


class ValidationMetadata(BaseModel):
    """Validation settings section in meta.json."""
    model_config = ConfigDict(extra="ignore")
    
    headers: Dict[str, Any] = Field(default_factory=dict)
    links: Dict[str, Any] = Field(default_factory=dict)
    toc: Dict[str, Any] = Field(default_factory=dict)
    markdown: Dict[str, Any] = Field(default_factory=dict)
    template_files: Dict[str, Any] = Field(default_factory=dict)
    submodules: Dict[str, Any] = Field(default_factory=dict)


class ConsolidatedMetadata(BaseModel):
    """Complete meta.json structure with simplified organization.
    
    New structure (v0.4.0+):
    {
        "repo": {
            "name": "...",
            "template": "..." or null,
            "type": "...",
            "issues": {"org": [...], "repo": [...]},
            "labels": {"org": [...], "repo": [...]},
            "milestones": {"org": [...], "repo": [...]}
        },
        "org": {"name": "..."},
        "validation": {...}
    }
    
    Note: groups moved to repo section. Removed duplicate template fields.
    """
    model_config = ConfigDict(extra="allow")
    
    # Core metadata sections
    repo: RepoMetadata = Field(default_factory=RepoMetadata)
    org: OrgMetadata = Field(default_factory=OrgMetadata)
    
    # Configuration sections
    validation: ValidationMetadata = Field(default_factory=ValidationMetadata)
    
    def to_dict_smart(self, include_empty_collections: bool = False) -> Dict[str, Any]:
        """Export to dict with smart filtering (removes empty defaults).
        
        Args:
            include_empty_collections: If False, removes empty lists/dicts
            
        Returns:
            Filtered dictionary suitable for JSON export
            
        Example:
            >>> meta = ConsolidatedMetadata(
            ...     repo={"name": "my.repo", "template": "app.template"},
            ...     org={"name": "chimera-lab"}
            ... )
            >>> data = meta.to_dict_smart()
            >>> # Only includes repo, org, and collections with data
        """
        full_dump = self.model_dump(exclude_none=True, mode="json")
        
        if include_empty_collections:
            return full_dump
        
        def filter_empty(d):
            """Remove empty collections but keep org/local structure."""
            if isinstance(d, dict):
                result = {}
                for k, v in d.items():
                    if isinstance(v, dict):
                        filtered = filter_empty(v)
                        # Keep org/local structure for issues/labels/milestones
                        if k in ['org', 'local']:
                            result[k] = filtered if filtered else (v if 'org' in d else {})
                        elif filtered:
                            result[k] = filtered
                    elif isinstance(v, list):
                        # Keep org lists (group references) even if empty
                        # Remove local lists if empty
                        if k == 'org':
                            result[k] = v
                        elif v:  # Non-empty
                            result[k] = v
                    elif v or v == 0 or v is False:  # Keep non-empty/zero/false
                        result[k] = v
                return result
            return d
        
        return filter_empty(full_dump)
    
    def get_issues(self) -> IssueStateCollection:
        """Get issues collection from repo section.
        
        Returns:
            IssueStateCollection with org references and local issues with state tracking
        """
        from cmrlab.types.state import IssueState
        
        local_issues = []
        for item in self.repo.issues.repo:
            if isinstance(item, dict):
                local_issues.append(IssueState.model_validate(item))
            else:
                local_issues.append(item)
        
        return IssueStateCollection(
            org=self.repo.issues.org,
            local=local_issues
        )
    
    def update_issues(self, issues: IssueStateCollection) -> None:
        """Update issues in repo section.
        
        Args:
            issues: IssueStateCollection to save
        """
        # Convert IssueStateCollection to GroupCollection
        self.repo.issues.org = issues.org
        self.repo.issues.repo = [issue.model_dump() for issue in issues.local]
    
    def get_labels(self) -> LabelStateCollection:
        """Get labels collection from repo section.
        
        Returns:
            LabelStateCollection with org references and local labels
        """
        return LabelStateCollection(
            org=self.repo.labels.org,
            local=self.repo.labels.repo
        )
    
    def update_labels(self, labels: LabelStateCollection) -> None:
        """Update labels in repo section.
        
        Args:
            labels: LabelStateCollection to save (uses org/local structure)
        
        Note:
            Maps LabelStateCollection.local -> GroupCollection.repo
            (local items go into repo-specific section in meta.json)
            Converts LabelState objects to dicts for serialization
        """
        self.repo.labels.org = labels.org
        self.repo.labels.repo = [label.model_dump() for label in labels.local]  # Convert to dicts
    
    def get_milestones(self) -> MilestoneStateCollection:
        """Get milestones collection from repo section.
        
        Returns:
            MilestoneStateCollection with org references and local milestones
        """
        return MilestoneStateCollection(
            org=self.repo.milestones.org,
            local=self.repo.milestones.repo
        )
    
    def update_milestones(self, milestones: MilestoneStateCollection) -> None:
        """Update milestones in repo section.
        
        Args:
            milestones: MilestoneStateCollection to save (uses org/local structure)
        
        Note:
            Maps MilestoneStateCollection.local -> GroupCollection.repo
            (local items go into repo-specific section in meta.json)
            Converts MilestoneState objects to dicts for serialization
        """
        self.repo.milestones.org = milestones.org
        self.repo.milestones.repo = [milestone.model_dump() for milestone in milestones.local]  # Convert to dicts
