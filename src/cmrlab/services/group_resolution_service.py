"""Service for resolving organization-level group references.

This service resolves references to org-wide groups (like ["default", "app"])
into actual label/milestone/issue data. Provides hierarchical configuration:
    1. Org defaults (from .chimera-lab/meta.json["groups"])
    2. Repo overrides (from meta.json)
    3. Settings overrides (from settings.json)
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from cmrlab.types.state import LabelState, MilestoneState
from cmrlab.types.issues import LocalIssueModel
from cmrlab.utils.console import console


class GroupResolutionService:
    """Service for resolving group references to actual data."""
    
    def __init__(self, org_root: Optional[Path] = None):
        """Initialize GroupResolutionService.
        
        Args:
            org_root: Organization root path (optional)
        """
        self.org_root = org_root
        self._labels_cache: Optional[Dict[str, List[Dict[str, Any]]]] = None
        self._milestones_cache: Optional[Dict[str, List[Dict[str, Any]]]] = None
        self._issues_cache: Optional[Dict[str, List[Dict[str, Any]]]] = None
    
    def _load_org_labels_groups(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load organization-wide label groups from meta.json or config files.
        
        Returns:
            Dictionary mapping group name to list of label definitions
        """
        if self._labels_cache is not None:
            return self._labels_cache
        
        if not self.org_root:
            return {}
        
        # First try to load from meta.json groups section
        meta_file = self.org_root / ".chimera-lab" / "meta.json"
        if meta_file.exists():
            try:
                data = json.loads(meta_file.read_text())
                groups = data.get("groups", {}).get("labels", {})
                if groups:
                    self._labels_cache = groups
                    return groups
            except Exception:
                pass
        
        # Fallback: try to load from config/labels.json
        config_file = self.org_root / ".chimera-lab" / "config" / "labels.json"
        if config_file.exists():
            try:
                data = json.loads(config_file.read_text())
                # The config file has groups as top-level keys
                self._labels_cache = data
                return data
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Could not load org labels from config/labels.json: {e}")
        
        self._labels_cache = {}
        return {}
    
    def _load_org_milestones_groups(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load organization-wide milestone groups from meta.json or config files.
        
        Returns:
            Dictionary mapping group name to list of milestone definitions
        """
        if self._milestones_cache is not None:
            return self._milestones_cache
        
        if not self.org_root:
            return {}
        
        # First try to load from meta.json groups section
        meta_file = self.org_root / ".chimera-lab" / "meta.json"
        if meta_file.exists():
            try:
                data = json.loads(meta_file.read_text())
                groups = data.get("groups", {}).get("milestones", {})
                if groups:
                    self._milestones_cache = groups
                    return groups
            except Exception:
                pass
        
        # Fallback: try to load from config/milestones.json
        config_file = self.org_root / ".chimera-lab" / "config" / "milestones.json"
        if config_file.exists():
            try:
                data = json.loads(config_file.read_text())
                # The config file has groups as top-level keys
                self._milestones_cache = data
                return data
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Could not load org milestones from config/milestones.json: {e}")
        
        self._milestones_cache = {}
        return {}
    
    def _load_org_issues_groups(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load organization-wide issue groups from meta.json or config files.
        
        Returns:
            Dictionary mapping group name to list of issue definitions
        """
        if self._issues_cache is not None:
            return self._issues_cache
        
        if not self.org_root:
            return {}
        
        # First try to load from meta.json groups section
        meta_file = self.org_root / ".chimera-lab" / "meta.json"
        if meta_file.exists():
            try:
                data = json.loads(meta_file.read_text())
                groups = data.get("groups", {}).get("issues", {})
                if groups:
                    self._issues_cache = groups
                    return groups
            except Exception:
                pass
        
        # Fallback: try to load from config/issues.json
        config_file = self.org_root / ".chimera-lab" / "config" / "issues.json"
        if config_file.exists():
            try:
                data = json.loads(config_file.read_text())
                # The config file has groups as top-level keys
                self._issues_cache = data
                return data
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Could not load org issues from config/issues.json: {e}")
        
        self._issues_cache = {}
        return {}
    
    def resolve_label_groups(self, group_names: List[str]) -> List[LabelState]:
        """Resolve label group references to actual label data.
        
        Args:
            group_names: List of group names to resolve (e.g., ["default", "app"])
            
        Returns:
            List of LabelState objects from resolved groups
        """
        groups = self._load_org_labels_groups()
        resolved_labels = []
        
        local_id = 1  # Start local IDs from 1
        
        for group_name in group_names:
            if group_name not in groups:
                console.print(f"[yellow]Warning:[/yellow] Label group '{group_name}' not found in org config")
                continue
            
            for label_data in groups[group_name]:
                try:
                    # Remove # from color if present
                    color = label_data.get("color", "")
                    if color.startswith("#"):
                        color = color[1:]
                    
                    label = LabelState(
                        local_id=local_id,
                        name=label_data.get("name", ""),
                        color=color,
                        description=label_data.get("description", "")
                    )
                    resolved_labels.append(label)
                    local_id += 1
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Invalid label data in group '{group_name}': {e}")
        
        return resolved_labels
    
    def resolve_milestone_groups(self, group_names: List[str]) -> List[MilestoneState]:
        """Resolve milestone group references to actual milestone data.
        
        Args:
            group_names: List of group names to resolve (e.g., ["default", "project"])
            
        Returns:
            List of MilestoneState objects from resolved groups
        """
        groups = self._load_org_milestones_groups()
        resolved_milestones = []
        
        local_id = 1  # Start local IDs from 1
        
        for group_name in group_names:
            if group_name not in groups:
                console.print(f"[yellow]Warning:[/yellow] Milestone group '{group_name}' not found in org config")
                continue
            
            for milestone_data in groups[group_name]:
                try:
                    milestone = MilestoneState(
                        local_id=local_id,
                        title=milestone_data.get("title", ""),
                        description=milestone_data.get("description"),
                        due_on=milestone_data.get("due_on"),
                        state=milestone_data.get("state", "open")
                    )
                    resolved_milestones.append(milestone)
                    local_id += 1
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Invalid milestone data in group '{group_name}': {e}")
        
        return resolved_milestones
    
    def resolve_issue_groups(self, group_names: List[str]) -> List[LocalIssueModel]:
        """Resolve issue group references to actual issue data.
        
        Args:
            group_names: List of group names to resolve (e.g., ["default", "app"])
            
        Returns:
            List of LocalIssueModel objects from resolved groups
        """
        groups = self._load_org_issues_groups()
        resolved_issues = []
        
        issue_id = 1  # Start IDs from 1
        
        for group_name in group_names:
            if group_name not in groups:
                console.print(f"[yellow]Warning:[/yellow] Issue group '{group_name}' not found in org config")
                continue
            
            for issue_data in groups[group_name]:
                try:
                    issue = LocalIssueModel(
                        id=issue_id,
                        title=issue_data.get("title", ""),
                        milestone=issue_data.get("milestone"),
                        estimate_hours=issue_data.get("estimate_hours"),
                        body=issue_data.get("body"),
                        labels=issue_data.get("labels", []),
                        assignees=issue_data.get("assignees", []),
                        state=issue_data.get("state", "open"),
                        is_created=issue_data.get("is_created", False)
                    )
                    resolved_issues.append(issue)
                    issue_id += 1
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Invalid issue data in group '{group_name}': {e}")
        
        return resolved_issues
    
    def load_settings_overrides(self, repo_path: Path) -> Dict[str, Any]:
        """Load settings.json overrides for repository.
        
        Args:
            repo_path: Path to repository root
            
        Returns:
            Dictionary with settings overrides
        """
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        if not settings_file.exists():
            return {}
        
        try:
            return json.loads(settings_file.read_text())
        except Exception as e:
            console.print(f"[yellow]Warning:[/yellow] Could not load settings.json: {e}")
            return {}
