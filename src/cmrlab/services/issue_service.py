"""Issue management service for GitHub issues with local state tracking.

This service encapsulates business logic for planning, creating, syncing, updating,
and tracking the status of GitHub issues in chimera-lab repositories.
"""

from __future__ import annotations


import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from cmrlab.services.git_client import GitClient
from cmrlab.core.state_persistence import StatePersistence
from cmrlab.types.state import IssueState, IssueStateCollection, StateStatus
from cmrlab.types.issues import IssueCollection, LocalIssueModel
from cmrlab.services.metadata_service import MetadataService
from cmrlab.utils.console import console


class IssueService:
    """Service for managing GitHub issues with local state tracking.
    
    Responsibilities:
    - Load/save issue state collections from .chimera-lab/issues.json
    - Create issues on GitHub (single or batch)
    - Sync local state with GitHub
    - Update issue status and metadata
    - Fetch issue details from GitHub API
    - Query and filter issues by status/label/assignee
    
    Usage:
        service = IssueService(repo_path)
        collection = service.load_issues()
        service.create_issues_on_github(collection, owner, repo)
    """
    
    def __init__(
        self, 
        repo_path: Optional[Path] = None,
        git_client: Optional[GitClient] = None,
        state_persistence: Optional[StatePersistence] = None
    ):
        """Initialize IssueService with dependencies.
        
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
        else:
            self.state_persistence = None

    def load_issues(self, repo_path: Optional[Path] = None) -> IssueStateCollection:
        """Load issues from .chimera-lab/issues.json.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            Loaded IssueStateCollection or empty collection if file doesn't exist
        """
        if repo_path is None:
            if self.state_persistence is None:
                raise ValueError("repo_path required when no state_persistence configured")
            persistence = self.state_persistence
        else:
            persistence = StatePersistence(repo_path)
            
        return persistence.load("issues.json", IssueStateCollection, create_if_missing=True)

    def save_issues(self, collection: IssueStateCollection, repo_path: Optional[Path] = None) -> None:
        """Save issues to .chimera-lab/issues.json.
        
        Args:
            collection: Issue collection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        if repo_path is None:
            if self.state_persistence is None:
                raise ValueError("repo_path required when no state_persistence configured")
            persistence = self.state_persistence
        else:
            persistence = StatePersistence(repo_path)
            
        persistence.save("issues.json", collection)

    def plan_issue(
        self,
        collection: IssueStateCollection,
        title: str,
        body: Optional[str] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
        milestone: Optional[str] = None,
    ) -> IssueState:
        """Create a new issue in planned state.
        
        Args:
            collection: Issue collection to add to
            title: Issue title
            body: Issue description/body
            labels: List of labels to assign
            assignees: List of GitHub usernames to assign
            milestone: Milestone title
            
        Returns:
            Created IssueState with "planned" status
        """
        issue = IssueState(
            local_id=collection.get_next_local_id(),
            title=title,
            body=body,
            milestone=milestone,
            labels=labels or [],
            assignees=assignees or [],
            status=StateStatus.PLANNED,
        )
        collection.issues.append(issue)
        return issue

    def create_issues_on_github(
        self,
        collection: IssueStateCollection,
        owner: str,
        repo: str,
        issues_to_create: Optional[List[IssueState]] = None,
    ) -> int:
        """Create planned issues on GitHub.
        
        Args:
            collection: Issue collection with planned issues
            owner: GitHub organization/user
            repo: GitHub repository name
            issues_to_create: Specific issues to create (default: all planned)
            
        Returns:
            Number of issues created successfully
        """
        if issues_to_create is None:
            issues_to_create = collection.filter_by_status(StateStatus.PLANNED)
        
        if not issues_to_create:
            return 0
        
        created_count = 0
        
        for issue in issues_to_create:
            try:
                # Use gh CLI to create issue
                args = ["issue", "create", "--repo", f"{owner}/{repo}",
                       "--title", issue.title]
                
                if issue.body:
                    args.extend(["--body", issue.body])
                
                for label in issue.labels:
                    args.extend(["--label", label])
                
                for assignee in issue.assignees:
                    args.extend(["--assignee", assignee])
                
                if issue.milestone:
                    args.extend(["--milestone", issue.milestone])
                
                args.extend(["--json", "number,title,url,updatedAt"])
                
                result = self.git_client.run_gh_command(args, cwd=self.repo_path)
                
                if not result.success:
                    raise Exception(f"gh issue create failed: {result.stderr}")
                
                data = json.loads(result.stdout)
                
                github_id = data["number"]
                github_updated_at = data.get("updatedAt", data.get("updated_at", ""))
                
                issue.mark_created(github_id, github_updated_at)
                created_count += 1
                console.print(f"[green]:check_mark:[/green] Created #{github_id}: {issue.title}")
                
            except Exception as exc:
                console.print(f"[red]:cross_mark:[/red] Failed to create '{issue.title}': {exc}")
        
        return created_count

    def sync_issues_from_github(
        self,
        collection: IssueStateCollection,
        owner: str,
        repo: str,
    ) -> int:
        """Sync issue state from GitHub back to local collection.
        
        Args:
            collection: Issue collection to sync
            owner: GitHub organization/user
            repo: GitHub repository name
            
        Returns:
            Number of issues updated
        """
        updated_count = 0
        
        try:
            # Use gh CLI to list issues
            args = ["issue", "list", "--repo", f"{owner}/{repo}",
                   "--state", "all", "--limit", "1000",
                   "--json", "number,title,body,state,labels,assignees,updatedAt"]
            
            result = self.git_client.run_gh_command(args, cwd=self.repo_path)
            
            if not result.success:
                raise Exception(f"gh issue list failed: {result.stderr}")
            
            github_issues = json.loads(result.stdout)
            
            for gh_issue in github_issues:
                github_id = gh_issue["number"]
                issue = collection.get_by_github_id(github_id)
                
                if issue:
                    # Update existing issue (gh CLI returns labels as list of objects with 'name' key)
                    issue.title = gh_issue["title"]
                    issue.body = gh_issue.get("body", "")
                    # Handle both API format [{name: "x"}] and gh CLI format
                    labels = gh_issue.get("labels", [])
                    issue.labels = [label["name"] if isinstance(label, dict) else label for label in labels]
                    assignees = gh_issue.get("assignees", [])
                    issue.assignees = [assignee["login"] if isinstance(assignee, dict) else assignee for assignee in assignees]
                    issue.sync.github_updated_at = gh_issue.get("updatedAt", gh_issue.get("updated_at", ""))
                    issue.sync.synced_at = datetime.now(timezone.utc).isoformat()
                    
                    # Update status based on GitHub state
                    if gh_issue["state"] == "closed":
                        issue.status = StateStatus.CLOSED
                    elif issue.status == StateStatus.PLANNED:
                        issue.status = StateStatus.SYNCED
                    
                    updated_count += 1
                    console.print(f"[cyan]Synced #{github_id}: {issue.title}[/cyan]")
            
            console.print(f"\n[bold green]Synced {updated_count} issues from GitHub[/bold green]")
            
        except Exception as exc:
            console.print(f"[red]:cross_mark:[/red] Failed to sync from GitHub: {exc}")
        
        return updated_count

    def update_issue(
        self,
        collection: IssueStateCollection,
        issue_id: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        status: Optional[StateStatus] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
        milestone: Optional[str] = None,
    ) -> Optional[IssueState]:
        """Update an issue's local state.
        
        Args:
            collection: Issue collection
            issue_id: Local issue ID to update
            title: New title
            body: New body/description
            status: New status (planned/open/in-progress/done/closed)
            labels: New labels list
            assignees: New assignees list
            milestone: New milestone
            
        Returns:
            Updated IssueState or None if not found
        """
        issue = collection.get_by_local_id(issue_id)
        if not issue:
            return None
        
        if title is not None:
            issue.title = title
        if body is not None:
            issue.body = body
        if status is not None:
            issue.status = status
        if labels is not None:
            issue.labels = labels
        if assignees is not None:
            issue.assignees = assignees
        if milestone is not None:
            issue.milestone = milestone
        
        return issue

    def get_issue_status_summary(self, collection: IssueStateCollection) -> Dict[str, int]:
        """Get summary of issues by status.
        
        Args:
            collection: Issue collection
        
        Returns:
            Dict with status counts: {"planned": 5, "created": 3, "closed": 2, ...}
        """
        summary: Dict[str, int] = {}
        for issue in collection.issues:
            status_str = issue.status.value
            summary[status_str] = summary.get(status_str, 0) + 1
        return summary

    # ============================================================================
    # New format methods (org/local structure)
    # ============================================================================

    def load_issues_new_format(self, repo_path: Optional[Path] = None) -> IssueStateCollection:
        """Load issues from meta.json using new consolidated format.
        
        Args:
            repo_path: Path to repository (uses instance repo_path if not provided)
            
        Returns:
            IssueStateCollection with org and local sections with state tracking
        """
        
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        return metadata_service.get_issues()

    def save_issues_new_format(self, collection: IssueStateCollection, repo_path: Optional[Path] = None) -> None:
        """Save issues to meta.json using new consolidated format.
        
        Args:
            collection: IssueStateCollection to save
            repo_path: Path to repository (uses instance repo_path if not provided)
        """
        
        target_path = repo_path or self.repo_path
        if not target_path:
            raise ValueError("repo_path required")
            
        metadata_service = MetadataService(target_path)
        metadata_service.save_issues(collection)

    def add_local_issue(self, collection: IssueCollection, issue: LocalIssueModel) -> IssueCollection:
        """Add a new local issue to the collection.
        
        Args:
            collection: Current issue collection
            issue: Local issue to add
            
        Returns:
            Updated collection with new issue
        """
        # Ensure unique ID
        existing_ids = {local_issue.id for local_issue in collection.local}
        if issue.id in existing_ids:
            # Find next available ID
            max_id = max(existing_ids) if existing_ids else 0
            issue.id = max_id + 1
        
        collection.local.append(issue)
        return collection

    def get_next_local_id(self, collection: IssueCollection) -> int:
        """Get the next available local ID.
        
        Args:
            collection: Current issue collection
            
        Returns:
            Next available local ID
        """
        if not collection.local:
            return 1
        return max(issue.id for issue in collection.local) + 1

    def find_local_issue_by_id(self, collection: IssueCollection, issue_id: int) -> Optional[LocalIssueModel]:
        """Find a local issue by ID.
        
        Args:
            collection: Issue collection
            issue_id: Issue ID to find
            
        Returns:
            Found issue or None
        """
        for issue in collection.local:
            if issue.id == issue_id:
                return issue
        return None
