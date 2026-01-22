"""Milestone management service.

This service encapsulates all milestone-related business logic:
- Load/save milestone collections from .chimera-lab/milestones.json
- Plan new milestones locally
- Create milestones on GitHub
- Sync milestones from GitHub
- Update milestones (locally and push to GitHub)
- Close milestones
- Get milestone status summary

Used by repo_milestones.py commands to keep command functions thin.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from cmrlab.services.git_client import GitClient
from cmrlab.core.state_persistence import StatePersistence
from cmrlab.types.state import MilestoneState, MilestoneStateCollection, StateStatus
from cmrlab.services.metadata_service import MetadataService
from cmrlab.utils.console import console


class MilestoneService:
    """Service for managing GitHub milestones with local state tracking."""
    
    def __init__(
        self, 
        repo_path: Optional[Path] = None,
        git_client: Optional[GitClient] = None,
        state_persistence: Optional[StatePersistence] = None
    ):
        """Initialize MilestoneService with dependencies.
        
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
            self.milestones_file = repo_path / ".chimera-lab" / "milestones.json"
        else:
            self.state_persistence = None
            self.milestones_file = None
    
    def load_milestones(self, repo_path: Optional[Path] = None) -> MilestoneStateCollection:
        """Load milestones from meta.json.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            MilestoneStateCollection with all milestones
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        return metadata_service.get_milestones()
    
    def save_milestones(self, collection: MilestoneStateCollection, repo_path: Optional[Path] = None) -> None:
        """Save milestones to meta.json.
        
        Args:
            collection: MilestoneStateCollection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        metadata_service.save_milestones(collection)
    
    def plan_milestone(
        self,
        title: str,
        description: Optional[str] = None,
        due_on: Optional[str] = None
    ) -> MilestoneState:
        """Plan a new milestone locally (status: planned).
        
        Args:
            title: Milestone title
            description: Optional milestone description
            due_on: Optional due date (ISO 8601 format)
            
        Returns:
            Newly created MilestoneState
            
        Raises:
            ValueError: If due_on format is invalid
        """
        collection = self.load_milestones()
        
        # Validate and format due_on
        if due_on:
            if not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                raise ValueError("Due date must be in format YYYY-MM-DD or ISO 8601")
            
            # Add time if not present
            if 'T' in due_on:
                if not (due_on.endswith('Z') or '+' in due_on or due_on.count('-') > 2):
                    due_on = due_on + 'Z'
            else:
                due_on = due_on + 'T23:59:59Z'
        
        # Create new milestone state
        milestone = MilestoneState(
            local_id=collection.get_next_local_id(),
            github_id=None,
            status=StateStatus.PLANNED,
            title=title,
            description=description,
            due_on=due_on,
            state="open",
            open_issues=0,
            closed_issues=0
        )
        
        collection.milestones.append(milestone)
        self.save_milestones(collection)
        
        console.print(f"[green]:check_mark:[/green] Planned milestone #{milestone.local_id}: {milestone.title}")
        if milestone.due_on:
            console.print(f"  Due: {milestone.due_on}")
        
        return milestone
    
    def create_milestones_on_github(
        self,
        owner: str,
        repo_name: str,
        local_ids: Optional[List[int]] = None
    ) -> int:
        """Create planned milestones on GitHub (status: planned → created).
        
        Args:
            owner: GitHub repository owner
            repo_name: GitHub repository name
            local_ids: Optional list of specific local IDs to create (default: all planned)
            
        Returns:
            Number of milestones created
        """
        collection = self.load_milestones()
        
        # Filter milestones to create
        if local_ids:
            milestones_to_create = [collection.get_by_local_id(i) for i in local_ids]
            milestones_to_create = [m for m in milestones_to_create if m]
        else:
            milestones_to_create = collection.filter_by_status(StateStatus.PLANNED)
        
        if not milestones_to_create:
            console.print("[yellow]No milestones to create[/yellow]")
            return 0
        
        # Create milestones on GitHub
        created_count = 0
        
        for milestone in milestones_to_create:
            try:
                # Use gh CLI to create milestone
                args = ["api", f"repos/{owner}/{repo_name}/milestones", "-X", "POST",
                       "-f", f"title={milestone.title}"]
                
                if milestone.description:
                    args.extend(["-f", f"description={milestone.description}"])
                if milestone.due_on:
                    args.extend(["-f", f"due_on={milestone.due_on}"])
                if milestone.state and milestone.state != "open":
                    args.extend(["-f", f"state={milestone.state}"])
                
                result = self.git_client.run_gh_command(args, cwd=self.repo_path)
                
                if not result.success:
                    raise Exception(f"gh api failed: {result.stderr}")
                
                data = json.loads(result.stdout)
                
                # Update milestone with GitHub data
                github_id = data["number"]
                github_updated_at = data.get("updated_at", "")
                
                milestone.github_id = github_id
                milestone.mark_created(github_id=github_id, github_updated_at=github_updated_at)
                
                console.print(f"[green]:check_mark:[/green] Created #{github_id}: {milestone.title}")
                created_count += 1
                
            except Exception as e:
                console.print(f"[bold red]:cross_mark:[/bold red] Failed to create '{milestone.title}': {e}")
        
        # Save updated collection
        if created_count > 0:
            self.save_milestones(collection)
        
        return created_count
    
    def sync_milestones_from_github(
        self,
        owner: str,
        repo_name: str
    ) -> tuple[int, int, int]:
        """Sync milestones from GitHub to local state.
        
        Args:
            owner: GitHub repository owner
            repo_name: GitHub repository name
            
        Returns:
            Tuple of (synced_count, new_count, conflict_count)
        """
        collection = self.load_milestones()
        
        # Fetch milestones from GitHub (all states) using gh CLI
        args = ["api", f"repos/{owner}/{repo_name}/milestones", "-F", "state=all", "-F", "per_page=100"]
        result = self.git_client.run_gh_command(args, cwd=self.repo_path)
        
        if not result.success:
            raise Exception(f"gh api failed: {result.stderr}")
        
        github_milestones = json.loads(result.stdout)
        
        synced_count = 0
        new_count = 0
        conflict_count = 0
        
        for gh_ms in github_milestones:
            github_id = gh_ms["number"]
            existing = collection.get_by_github_id(github_id)
            
            if existing:
                # Update existing milestone
                if existing.status == StateStatus.SYNCED or existing.status == StateStatus.CREATED:
                    existing.title = gh_ms["title"]
                    existing.description = gh_ms.get("description")
                    existing.due_on = gh_ms.get("due_on")
                    existing.state = gh_ms["state"]
                    existing.open_issues = gh_ms.get("open_issues", 0)
                    existing.closed_issues = gh_ms.get("closed_issues", 0)
                    existing.sync.github_updated_at = gh_ms["updated_at"]
                    existing.sync.synced_at = datetime.now(timezone.utc).isoformat()
                    existing.mark_synced(github_updated_at=gh_ms["updated_at"])
                    synced_count += 1
                elif existing.status == StateStatus.UPDATED:
                    # Detect conflict
                    existing.mark_conflict()
                    conflict_count += 1
                    console.print(f"[yellow]:warning:[/yellow] Conflict detected for milestone #{existing.local_id}: {existing.title}")
            else:
                # New milestone from GitHub (not tracked locally)
                new_milestone = MilestoneState(
                    local_id=collection.get_next_local_id(),
                    github_id=github_id,
                    status=StateStatus.SYNCED,
                    title=gh_ms["title"],
                    description=gh_ms.get("description"),
                    due_on=gh_ms.get("due_on"),
                    state=gh_ms["state"],
                    open_issues=gh_ms.get("open_issues", 0),
                    closed_issues=gh_ms.get("closed_issues", 0)
                )
                new_milestone.sync.github_updated_at = gh_ms["updated_at"]
                new_milestone.sync.synced_at = datetime.now(timezone.utc).isoformat()
                collection.milestones.append(new_milestone)
                new_count += 1
        
        # Save updated collection
        self.save_milestones(collection)
        
        return synced_count, new_count, conflict_count
    
    def update_milestone(
        self,
        local_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        due_on: Optional[str] = None,
        state: Optional[str] = None
    ) -> MilestoneState:
        """Update a milestone locally (status: synced/created → updated).
        
        Args:
            local_id: Local milestone ID
            title: New title (optional)
            description: New description (optional)
            due_on: New due date (optional)
            state: New state (open/closed) (optional)
            
        Returns:
            Updated MilestoneState
            
        Raises:
            ValueError: If milestone not found or due_on format invalid
        """
        collection = self.load_milestones()
        
        # Find milestone
        milestone = collection.get_by_local_id(local_id)
        if not milestone:
            raise ValueError(f"Milestone with local_id {local_id} not found")
        
        # Update fields
        if title:
            milestone.title = title
        if description is not None:
            milestone.description = description if description else None
        if due_on is not None:
            # Validate and format due_on
            if due_on:
                if not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                    raise ValueError("Due date must be in format YYYY-MM-DD or ISO 8601")
                if 'T' in due_on and not (due_on.endswith('Z') or '+' in due_on or due_on.count('-') > 2):
                    due_on = due_on + 'Z'
                elif 'T' not in due_on:
                    due_on = due_on + 'T23:59:59Z'
            milestone.due_on = due_on
        if state:
            if state not in ("open", "closed"):
                raise ValueError("State must be 'open' or 'closed'")
            milestone.state = state
        
        # Mark as updated
        milestone.mark_updated()
        
        # Save updated collection
        self.save_milestones(collection)
        
        return milestone
    
    def push_milestone_to_github(
        self,
        local_id: int,
        owner: str,
        repo_name: str
    ) -> None:
        """Push local milestone changes to GitHub.
        
        Args:
            local_id: Local milestone ID
            owner: GitHub repository owner
            repo_name: GitHub repository name
            
        Raises:
            ValueError: If milestone not found or no github_id
        """
        collection = self.load_milestones()
        
        # Find milestone
        milestone = collection.get_by_local_id(local_id)
        if not milestone:
            raise ValueError(f"Milestone with local_id {local_id} not found")
        
        if not milestone.github_id:
            raise ValueError("Cannot push: milestone not created on GitHub yet")
        
        # PATCH to GitHub using gh CLI
        args = ["api", f"repos/{owner}/{repo_name}/milestones/{milestone.github_id}", "-X", "PATCH",
               "-f", f"title={milestone.title}",
               "-f", f"description={milestone.description or ''}",
               "-f", f"state={milestone.state}"]
        
        if milestone.due_on:
            args.extend(["-f", f"due_on={milestone.due_on}"])
        
        result = self.git_client.run_gh_command(args, cwd=self.repo_path)
        
        if not result.success:
            raise Exception(f"gh api failed: {result.stderr}")
        
        data = json.loads(result.stdout)
        
        milestone.mark_synced(github_updated_at=data["updated_at"])
        self.save_milestones(collection)
        
        console.print(f"[green]:check_mark:[/green] Pushed milestone #{milestone.local_id} to GitHub")
    
    def close_milestone(
        self,
        local_id: int,
        push_to_github: bool = False,
        owner: Optional[str] = None,
        repo_name: Optional[str] = None
    ) -> MilestoneState:
        """Close a milestone locally and optionally on GitHub.
        
        Args:
            local_id: Local milestone ID
            push_to_github: If True, also close on GitHub
            owner: GitHub repository owner (required if push_to_github=True)
            repo_name: GitHub repository name (required if push_to_github=True)
            
        Returns:
            Updated MilestoneState
            
        Raises:
            ValueError: If milestone not found or missing GitHub params
        """
        collection = self.load_milestones()
        
        # Find milestone
        milestone = collection.get_by_local_id(local_id)
        if not milestone:
            raise ValueError(f"Milestone with local_id {local_id} not found")
        
        # Close locally
        milestone.state = "closed"
        milestone.mark_updated()
        
        # Push to GitHub if requested
        if push_to_github:
            if not owner or not repo_name:
                raise ValueError("owner and repo_name required for GitHub push")
            
            if not milestone.github_id:
                console.print(f"[yellow]:warning:[/yellow] Milestone #{local_id} not on GitHub, skipping remote close")
            else:
                self.push_milestone_to_github(local_id, owner, repo_name)
                console.print(f"[green]:check_mark:[/green] Closed milestone on GitHub: {milestone.title}")
        
        self.save_milestones(collection)
        console.print(f"[green]:check_mark:[/green] Closed milestone #{local_id} locally")
        
        return milestone
    
    def get_milestone_status_summary(self) -> Dict[str, int]:
        """Get summary of milestones by status.
        
        Returns:
            Dictionary mapping status names to counts
        """
        collection = self.load_milestones()
        
        summary: Dict[str, int] = {
            "total": len(collection.milestones),
            "planned": 0,
            "created": 0,
            "synced": 0,
            "updated": 0,
            "conflict": 0,
            "closed": 0
        }
        
        for milestone in collection.milestones:
            status_key = milestone.status.value.lower()
            if status_key in summary:
                summary[status_key] += 1
        
        return summary

    # ============================================================================
    # New format methods (org/local structure)
    # ============================================================================

    def load_milestones_new_format(self, repo_path: Optional[Path] = None):
        """Load milestones from meta.json using new consolidated format.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            MilestoneCollection with org and local sections
        """
        
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        return metadata_service.get_milestones()

    def save_milestones_new_format(self, collection, repo_path: Optional[Path] = None) -> None:
        """Save milestones to meta.json using new consolidated format.
        
        Args:
            collection: Milestone collection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        metadata_service.save_milestones(collection)

    def get_next_local_id(self, collection) -> int:
        """Get the next available local ID.
        
        Args:
            collection: Current milestone collection
            
        Returns:
            Next available local ID
        """
        if not collection.local:
            return 1
        return max(ms.id for ms in collection.local) + 1
