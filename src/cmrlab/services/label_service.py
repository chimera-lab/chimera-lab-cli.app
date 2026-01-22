"""Label management service.

This service encapsulates all label-related business logic:
- Load/save label collections from .chimera-lab/labels.json
- Plan new labels locally
- Create labels on GitHub
- Sync labels from GitHub
- Update labels (locally and push to GitHub)
- Delete labels
- Get label status summary

Used by repo_labels.py commands to keep command functions thin.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from cmrlab.services.git_client import GitClient
from cmrlab.core.state_persistence import StatePersistence
from cmrlab.types.state import LabelState, LabelStateCollection, StateStatus
from cmrlab.services.metadata_service import MetadataService
from cmrlab.utils.console import console


class LabelService:
    """Service for managing GitHub labels with local state tracking."""
    
    def __init__(
        self, 
        repo_path: Optional[Path] = None,
        git_client: Optional[GitClient] = None,
        state_persistence: Optional[StatePersistence] = None
    ):
        """Initialize LabelService with dependencies.
        
        Args:
            repo_path: Repository path (used to create other dependencies if not provided)
            git_client: Git client for gh CLI commands (created if not provided)
            state_persistence: State persistence layer (created if not provided)
        """
        self.repo_path = repo_path
        self.git_client = git_client or GitClient()
        
        if state_persistence:
            self.state_persistence = state_persistence
        elif repo_path:
            self.state_persistence = StatePersistence(repo_path)
            self.labels_file = repo_path / ".chimera-lab" / "labels.json"
        else:
            self.state_persistence = None
            self.labels_file = None
    
    def load_labels(self, repo_path: Optional[Path] = None) -> LabelStateCollection:
        """Load labels from meta.json.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            LabelStateCollection with all labels
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        return metadata_service.get_labels()
    
    def save_labels(self, collection: LabelStateCollection, repo_path: Optional[Path] = None) -> None:
        """Save labels to meta.json.
        
        Args:
            collection: LabelStateCollection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        metadata_service.save_labels(collection)
    
    def plan_label(
        self,
        name: str,
        color: str,
        description: Optional[str] = None
    ) -> LabelState:
        """Plan a new label locally (status: planned).
        
        Args:
            name: Label name
            color: Label color (hex: RRGGBB or #RRGGBB)
            description: Optional label description
            
        Returns:
            Newly created LabelState
            
        Raises:
            ValueError: If label name already exists or color is invalid
        """
        collection = self.load_labels()
        
        # Normalize color (remove # if present)
        color = color.lstrip("#")
        
        # Validate color format (6 hex digits)
        if len(color) != 6 or not all(c in "0123456789abcdefABCDEF" for c in color):
            raise ValueError(f"Invalid color format: {color}. Expected 6 hex digits (RRGGBB)")
        
        # Check for duplicates
        for label in collection.labels:
            if label.name.lower() == name.lower():
                raise ValueError(f"Label '{name}' already exists (local_id: {label.local_id})")
        
        # Create new label state
        label = LabelState(
            local_id=collection.get_next_local_id(),
            github_id=None,
            status=StateStatus.PLANNED,
            name=name,
            color=color.lower(),
            description=description,
        )
        
        collection.labels.append(label)
        self.save_labels(collection)
        
        console.print(f"[green]:check_mark:[/green] Planned label #{label.local_id}: {label.name}")
        console.print(f"  Color: #{label.color}")
        if label.description:
            console.print(f"  Description: {label.description}")
        
        return label
    
    def create_labels_on_github(
        self,
        owner: str,
        repo_name: str
    ) -> int:
        """Create planned labels on GitHub (status: planned → created).
        
        Args:
            owner: GitHub repository owner
            repo_name: GitHub repository name
            
        Returns:
            Number of labels created
        """
        collection = self.load_labels()
        
        # Filter labels with status=planned
        planned_labels = [l for l in collection.labels if l.status == StateStatus.PLANNED]
        
        if not planned_labels:
            console.print("[yellow]No planned labels to create[/yellow]")
            return 0
        
        # Create labels on GitHub
        created_count = 0
        for label in planned_labels:
            try:
                # Use gh CLI to create label
                args = ["api", f"repos/{owner}/{repo_name}/labels", "-X", "POST",
                       "-f", f"name={label.name}",
                       "-f", f"color={label.color}"]
                
                if label.description:
                    args.extend(["-f", f"description={label.description}"])
                
                result = self.git_client.run_gh_command(args, cwd=self.repo_path)
                
                if not result.success:
                    raise Exception(f"gh api failed: {result.stderr}")
                
                gh_label = json.loads(result.stdout)
                
                # Update label with GitHub ID
                label.github_id = gh_label["id"]
                label.mark_created(github_id=label.github_id)
                
                console.print(f"[green]:check_mark:[/green] Created label #{label.local_id}: {label.name} (GitHub ID: {label.github_id})")
                created_count += 1
                
            except Exception as e:
                console.print(f"[bold red]:cross_mark:[/bold red] Failed to create label '{label.name}': {e}")
        
        # Save updated collection
        if created_count > 0:
            self.save_labels(collection)
        
        return created_count
    
    def sync_labels_from_github(
        self,
        owner: str,
        repo_name: str
    ) -> tuple[int, int]:
        """Sync labels from GitHub to local state.
        
        Args:
            owner: GitHub repository owner
            repo_name: GitHub repository name
            
        Returns:
            Tuple of (synced_count, conflict_count)
        """
        collection = self.load_labels()
        
        # Fetch labels from GitHub using gh CLI
        args = ["api", f"repos/{owner}/{repo_name}/labels", "-F", "per_page=100"]
        result = self.git_client.run_gh_command(args, cwd=self.repo_path)
        
        if not result.success:
            raise Exception(f"gh api failed: {result.stderr}")
        
        gh_labels = json.loads(result.stdout)
        
        # Build mapping of github_id -> label
        local_by_github_id: Dict[int, LabelState] = {}
        for label in collection.labels:
            if label.github_id:
                local_by_github_id[label.github_id] = label
        
        # Sync labels
        synced_count = 0
        conflict_count = 0
        
        for gh_label in gh_labels:
            gh_id = gh_label["id"]
            
            if gh_id in local_by_github_id:
                # Update existing label
                label = local_by_github_id[gh_id]
                
                # Detect conflicts
                if label.status == StateStatus.UPDATED:
                    if (label.name != gh_label["name"] or
                        label.color != gh_label["color"].lower()):
                        label.mark_conflict()
                        conflict_count += 1
                        console.print(f"[yellow]:warning:[/yellow] Conflict detected for label #{label.local_id}: {label.name}")
                        continue
                
                # Update from GitHub
                label.name = gh_label["name"]
                label.color = gh_label["color"].lower()
                label.description = gh_label.get("description")
                label.sync.synced_at = datetime.now(timezone.utc).isoformat()
                label.mark_synced()
                synced_count += 1
            else:
                # New label from GitHub (not tracked locally)
                new_label = LabelState(
                    local_id=collection.get_next_local_id(),
                    github_id=gh_id,
                    status=StateStatus.SYNCED,
                    name=gh_label["name"],
                    color=gh_label["color"].lower(),
                    description=gh_label.get("description"),
                )
                new_label.mark_synced()
                collection.labels.append(new_label)
                synced_count += 1
        
        # Save updated collection
        self.save_labels(collection)
        
        return synced_count, conflict_count
    
    def update_label(
        self,
        local_id: int,
        name: Optional[str] = None,
        color: Optional[str] = None,
        description: Optional[str] = None
    ) -> LabelState:
        """Update a label locally (status: synced/created → updated).
        
        Args:
            local_id: Local label ID
            name: New name (optional)
            color: New color (optional)
            description: New description (optional, use empty string to clear)
            
        Returns:
            Updated LabelState
            
        Raises:
            ValueError: If label not found or color invalid
        """
        collection = self.load_labels()
        
        # Find label
        label = collection.get_by_local_id(local_id)
        if not label:
            raise ValueError(f"Label with local_id {local_id} not found")
        
        # Update fields
        if name:
            label.name = name
        if color:
            # Normalize and validate color
            color = color.lstrip("#")
            if len(color) != 6 or not all(c in "0123456789abcdefABCDEF" for c in color):
                raise ValueError(f"Invalid color format: {color}. Expected 6 hex digits (RRGGBB)")
            label.color = color.lower()
        if description is not None:
            label.description = description if description else None
        
        # Mark as updated
        label.mark_updated()
        
        # Save updated collection
        self.save_labels(collection)
        
        return label
    
    def push_label_to_github(
        self,
        local_id: int,
        owner: str,
        repo_name: str
    ) -> None:
        """Push local label changes to GitHub.
        
        Args:
            local_id: Local label ID
            owner: GitHub repository owner
            repo_name: GitHub repository name
            
        Raises:
            ValueError: If label not found or no github_id
        """
        collection = self.load_labels()
        
        # Find label
        label = collection.get_by_local_id(local_id)
        if not label:
            raise ValueError(f"Label with local_id {local_id} not found")
        
        if not label.github_id:
            raise ValueError("Cannot push: label not created on GitHub yet")
        
        # PATCH to GitHub using gh CLI
        args = ["api", f"repos/{owner}/{repo_name}/labels/{label.name}", "-X", "PATCH",
               "-f", f"new_name={label.name}",
               "-f", f"color={label.color}"]
        
        if label.description:
            args.extend(["-f", f"description={label.description}"])
        
        result = self.git_client.run_gh_command(args, cwd=self.repo_path)
        
        if not result.success:
            raise Exception(f"gh api failed: {result.stderr}")
        
        label.mark_synced()
        self.save_labels(collection)
        
        console.print(f"[green]:check_mark:[/green] Pushed label #{label.local_id} to GitHub")
    
    def delete_label(
        self,
        local_id: int,
        delete_from_github: bool = False,
        owner: Optional[str] = None,
        repo_name: Optional[str] = None
    ) -> None:
        """Delete a label from local state and optionally from GitHub.
        
        Args:
            local_id: Local label ID
            delete_from_github: If True, also delete from GitHub
            owner: GitHub repository owner (required if delete_from_github=True)
            repo_name: GitHub repository name (required if delete_from_github=True)
            
        Raises:
            ValueError: If label not found or missing GitHub params
        """
        collection = self.load_labels()
        
        # Find label
        label = collection.get_by_local_id(local_id)
        if not label:
            raise ValueError(f"Label with local_id {local_id} not found")
        
        # Delete from GitHub if requested
        if delete_from_github:
            if not owner or not repo_name:
                raise ValueError("owner and repo_name required for GitHub deletion")
            
            if not label.github_id:
                console.print(f"[yellow]:warning:[/yellow] Label #{local_id} not on GitHub, skipping remote delete")
            else:
                # DELETE from GitHub using gh CLI
                args = ["api", f"repos/{owner}/{repo_name}/labels/{label.name}", "-X", "DELETE"]
                result = self.git_client.run_gh_command(args, cwd=self.repo_path)
                
                if not result.success:
                    raise Exception(f"gh api failed: {result.stderr}")
                
                console.print(f"[green]:check_mark:[/green] Deleted label from GitHub: {label.name}")
        
        # Remove from collection
        collection.labels = [l for l in collection.labels if l.local_id != local_id]
        self.save_labels(collection)
        
        console.print(f"[green]:check_mark:[/green] Deleted label #{local_id} from local state")
    
    def get_label_status_summary(self) -> Dict[str, int]:
        """Get summary of labels by status.
        
        Returns:
            Dictionary mapping status names to counts
        """
        collection = self.load_labels()
        
        summary: Dict[str, int] = {
            "total": len(collection.labels),
            "planned": 0,
            "created": 0,
            "synced": 0,
            "updated": 0,
            "conflict": 0,
            "closed": 0
        }
        
        for label in collection.labels:
            status_key = label.status.value.lower()
            if status_key in summary:
                summary[status_key] += 1
        
        return summary

    # ============================================================================
    # New format methods (org/local structure)
    # ============================================================================

    def load_labels_new_format(self, repo_path: Optional[Path] = None):
        """Load labels from meta.json using new consolidated format.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            LabelCollection with org and local sections
        """
        
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        return metadata_service.get_labels()

    def save_labels_new_format(self, collection, repo_path: Optional[Path] = None) -> None:
        """Save labels to meta.json using new consolidated format.
        
        Args:
            collection: Label collection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        metadata_service.save_labels(collection)

    def get_next_local_id(self, collection) -> int:
        """Get the next available local ID.
        
        Args:
            collection: Current label collection
            
        Returns:
            Next available local ID
        """
        if not collection.local:
            return 1
        return max(label.id for label in collection.local) + 1
