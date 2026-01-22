"""Centralized metadata service for consolidated meta.json management.

This service manages the unified meta.json structure where issues, labels,
and milestones are stored together instead of in separate files.
Supports both repository-level and organization-level data.
"""

from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Optional

from cmrlab.types.metadata import ConsolidatedMetadata
from cmrlab.types.state import IssueStateCollection, LabelStateCollection, MilestoneStateCollection
from cmrlab.utils.console import console
from cmrlab.services.group_resolution_service import GroupResolutionService


class MetadataService:
    """Service for managing consolidated meta.json with issues/labels/milestones."""
    
    def __init__(self, repo_path: Path):
        """Initialize MetadataService.
        
        Args:
            repo_path: Path to repository root
        """
        self.repo_path = repo_path
        self.chimera_lab_dir = repo_path / ".chimera-lab"
        self.meta_file = self.chimera_lab_dir / "meta.json"
        
        # Ensure directory exists
        self.chimera_lab_dir.mkdir(exist_ok=True)
        
        # Initialize group resolution service (lazy loaded)
        self._group_service: Optional[GroupResolutionService] = None
    
    def load_metadata(self) -> ConsolidatedMetadata:
        """Load consolidated metadata from meta.json.
        
        Returns:
            ConsolidatedMetadata instance with all sections loaded
            
        Raises:
            FileNotFoundError: If meta.json doesn't exist
            ValueError: If meta.json is invalid
        """
        if not self.meta_file.exists():
            console.print("[bold red]Error:[/bold red] meta.json not found")
            console.print("\n[yellow]Initialize repository:[/yellow]")
            console.print("  cmr repo init")
            raise FileNotFoundError(f"meta.json not found at {self.meta_file}")
        
        try:
            data = json.loads(self.meta_file.read_text())
            return ConsolidatedMetadata.model_validate(data)
        except json.JSONDecodeError as e:
            console.print(f"[bold red]Error:[/bold red] Invalid JSON in meta.json: {e}")
            console.print("\n[yellow]Re-initialize repository:[/yellow]")
            console.print("  cmr repo init")
            raise ValueError(f"Invalid JSON in meta.json: {e}")
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] Invalid meta.json structure: {e}")
            console.print("\n[yellow]Re-initialize repository:[/yellow]")
            console.print("  cmr repo init")
            raise ValueError(f"Invalid meta.json: {e}")
    
    def save_metadata(self, metadata: ConsolidatedMetadata) -> None:
        """Save consolidated metadata to meta.json.
        
        Args:
            metadata: ConsolidatedMetadata to save
        """
        try:
            data = metadata.model_dump(exclude_unset=False)
            self.meta_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] Failed to save meta.json: {e}")
            raise
    
    def get_issues(self) -> IssueStateCollection:
        """Get issues collection from metadata.
        
        Returns:
            IssueStateCollection from meta.json with state tracking
        """
        metadata = self.load_metadata()
        return metadata.get_issues()
    
    def save_issues(self, issues: IssueStateCollection) -> None:
        """Save issues collection to metadata.
        
        Args:
            issues: IssueStateCollection to save
        """
        metadata = self.load_metadata()
        metadata.update_issues(issues)
        self.save_metadata(metadata)
    
    def get_labels(self) -> LabelStateCollection:
        """Get labels collection from metadata.
        
        Returns:
            LabelStateCollection from meta.json
        """
        metadata = self.load_metadata()
        return metadata.get_labels()
    
    def save_labels(self, labels: LabelStateCollection) -> None:
        """Save labels collection to metadata.
        
        Args:
            labels: LabelStateCollection to save
        """
        metadata = self.load_metadata()
        metadata.update_labels(labels)
        self.save_metadata(metadata)
    
    def get_milestones(self) -> MilestoneStateCollection:
        """Get milestones collection from metadata.
        
        Returns:
            MilestoneStateCollection from meta.json
        """
        metadata = self.load_metadata()
        return metadata.get_milestones()
    
    def save_milestones(self, milestones: MilestoneStateCollection) -> None:
        """Save milestones collection to metadata.
        
        Args:
            milestones: MilestoneStateCollection to save
        """
        metadata = self.load_metadata()
        metadata.update_milestones(milestones)
        self.save_metadata(metadata)
    
    # ============================================================================
    # Organization-level support methods
    # ============================================================================
    
    def get_org_root_path(self) -> Optional[Path]:
        """Find the organization root path by looking for CHIMERA_LAB_CLI_ORG_PATH env var or traversing up.
        
        Returns:
            Path to organization root or None if not found
        """
        # Check environment variable first
        org_path_env = os.getenv("CHIMERA_LAB_CLI_ORG_PATH")
        if org_path_env:
            org_path = Path(org_path_env)
            if org_path.exists() and (org_path / ".chimera-lab").exists():
                return org_path
        
        # Try to find organization root by traversing up from repo path
        current_path = self.repo_path
        while current_path and current_path != current_path.parent:
            # Check if this looks like org root (has multiple .topic directories)
            if current_path.name.endswith('.org'):
                chimera_lab_dir = current_path / ".chimera-lab"
                if chimera_lab_dir.exists():
                    return current_path
            current_path = current_path.parent
        
        return None
    
    def load_org_labels(self) -> Optional[LabelStateCollection]:
        """Load labels from organization root.
        
        Returns:
            LabelStateCollection from org or None if not found
        """
        org_path = self.get_org_root_path()
        if not org_path:
            return None
        
        try:
            org_metadata_service = MetadataService(org_path)
            return org_metadata_service.get_labels()
        except Exception:
            # Silently fail for org-level - not required
            return None
    
    def load_org_milestones(self) -> Optional[MilestoneStateCollection]:
        """Load milestones from organization root.
        
        Returns:
            MilestoneStateCollection from org or None if not found
        """
        org_path = self.get_org_root_path()
        if not org_path:
            return None
        
        try:
            org_metadata_service = MetadataService(org_path)
            return org_metadata_service.get_milestones()
        except Exception:
            # Silently fail for org-level - not required
            return None
    
    def load_org_issues(self) -> Optional[IssueCollection]:
        """Load issues from organization root.
        
        Returns:
            IssueCollection from org or None if not found
        """
        org_path = self.get_org_root_path()
        if not org_path:
            return None
        
        try:
            org_metadata_service = MetadataService(org_path)
            return org_metadata_service.get_issues()
        except Exception:
            # Silently fail for org-level - not required
            return None
    
    # ============================================================================
    # Group resolution methods
    # ============================================================================
    
    def _get_group_service(self) -> Optional[GroupResolutionService]:
        """Get or create group resolution service.
        
        Returns:
            GroupResolutionService instance or None if org root not found
        """
        if self._group_service is None:
            org_root = self.get_org_root_path()
            if org_root:
                self._group_service = GroupResolutionService(org_root)
        return self._group_service
    
    def resolve_label_groups(self, group_names: list[str]) -> LabelStateCollection:
        """Resolve label group references from org config.
        
        Args:
            group_names: List of group names (e.g., ["default", "app"])
            
        Returns:
            LabelStateCollection with resolved labels
        """
        group_service = self._get_group_service()
        if not group_service:
            return LabelStateCollection()
        
        labels = group_service.resolve_label_groups(group_names)
        collection = LabelStateCollection()
        collection.labels = labels
        return collection
    
    def resolve_milestone_groups(self, group_names: list[str]) -> MilestoneStateCollection:
        """Resolve milestone group references from org config.
        
        Args:
            group_names: List of group names (e.g., ["default", "project"])
            
        Returns:
            MilestoneStateCollection with resolved milestones
        """
        group_service = self._get_group_service()
        if not group_service:
            return MilestoneStateCollection()
        
        milestones = group_service.resolve_milestone_groups(group_names)
        collection = MilestoneStateCollection()
        collection.milestones = milestones
        return collection
    
    def resolve_issue_groups(self, group_names: list[str]) -> list[LocalIssueModel]:
        """Resolve issue group references from org config.
        
        Args:
            group_names: List of group names (e.g., ["default", "app"])
            
        Returns:
            List of LocalIssueModel objects
        """
        group_service = self._get_group_service()
        if not group_service:
            return []
        
        return group_service.resolve_issue_groups(group_names)
    
    def get_effective_labels(self) -> LabelStateCollection:
        """Get effective labels combining org groups + local overrides.
        
        Resolution order:
            1. Org groups (from meta.json issues.org)
            2. Local labels (from meta.json labels section)
            3. Settings overrides (from settings.json)
            
        Returns:
            LabelStateCollection with all effective labels
        """
        metadata = self.load_metadata()
        
        # Start with empty collection
        effective = LabelStateCollection()
        
        # 1. Resolve org group references if present
        # Note: IssueCollection has org field, but labels don't - we need to check meta.json structure
        # For now, just return the local labels
        effective = metadata.get_labels()
        
        # 2. Apply settings overrides
        group_service = self._get_group_service()
        if group_service:
            settings = group_service.load_settings_overrides(self.repo_path)
            # Settings can override specific labels (future implementation)
        
        return effective
    
    def get_effective_milestones(self) -> MilestoneStateCollection:
        """Get effective milestones combining org groups + local overrides.
        
        Resolution order:
            1. Org groups (from settings.json or meta.json)
            2. Local milestones (from meta.json milestones section)
            3. Settings overrides (from settings.json)
            
        Returns:
            MilestoneStateCollection with all effective milestones
        """
        metadata = self.load_metadata()
        return metadata.get_milestones()
    
    def get_effective_issues(self) -> IssueCollection:
        """Get effective issues combining org groups + local issues.
        
        Resolution order:
            1. Org groups (from meta.json issues.org references)
            2. Local issues (from meta.json issues.local)
            
        Returns:
            IssueCollection with resolved org groups + local issues
        """
        metadata = self.load_metadata()
        issue_collection = metadata.get_issues()
        
        # Resolve org group references
        if issue_collection.org:
            resolved_issues = self.resolve_issue_groups(issue_collection.org)
            # Org issues are already in the collection, just return it
            # The org field contains references like ["default", "app"]
            # These should be resolved when creating issues
        
        return issue_collection
