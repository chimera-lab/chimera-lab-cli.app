"""GitHub operations service with abstract interface for multiple backends.

This module provides an abstract base class for GitHub operations (issues, labels, milestones)
and a factory function to select the appropriate backend implementation.

Backends:
    - GitHubCLIBackend: Uses 'gh' CLI (preferred, requires gh auth login)
    - GitHubAPIBackend: Uses REST API with token (legacy fallback)

Usage:
    from cmrlab.services.github_operations_service import get_github_backend
    
    backend = get_github_backend(repo_path)
    issue = backend.create_issue(title="Bug", body="Description", labels=["bug"])
    labels = backend.list_labels()
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from pathlib import Path
import os
import shutil
import subprocess
from cmrlab.utils.console import console


class GitHubOperationsService(ABC):
    """Abstract base class for GitHub operations.
    
    Defines the interface that all backend implementations must follow.
    This allows easy switching between gh CLI and REST API implementations.
    """
    
    def __init__(self, repo_path: Path):
        """Initialize service with repository path.
        
        Args:
            repo_path: Path to the git repository
        """
        self.repo_path = repo_path
    
    # ============================================================================
    # Issues
    # ============================================================================
    
    @abstractmethod
    def create_issue(
        self,
        title: str,
        body: str = "",
        labels: Optional[List[str]] = None,
        milestone: Optional[int] = None,
        assignees: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create a new issue.
        
        Args:
            title: Issue title
            body: Issue description
            labels: List of label names
            milestone: Milestone number
            assignees: List of usernames to assign
            
        Returns:
            GitHub issue data (must include: number, title, state, url, updated_at)
        """
    
    @abstractmethod
    def list_issues(
        self,
        state: str = "all",
        labels: Optional[List[str]] = None,
        milestone: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List issues matching criteria.
        
        Args:
            state: Issue state ("open", "closed", "all")
            labels: Filter by labels
            milestone: Filter by milestone
            
        Returns:
            List of issue data dictionaries
        """
    
    @abstractmethod
    def update_issue(
        self,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
        labels: Optional[List[str]] = None,
        milestone: Optional[int] = None
    ) -> Dict[str, Any]:
        """Update an existing issue.
        
        Args:
            issue_number: Issue number
            title: New title
            body: New body
            state: New state ("open" or "closed")
            labels: New labels list
            milestone: New milestone number
            
        Returns:
            Updated issue data
        """
    
    # ============================================================================
    # Labels
    # ============================================================================
    
    @abstractmethod
    def create_label(
        self,
        name: str,
        color: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """Create a new label.
        
        Args:
            name: Label name
            color: Color hex code (without #)
            description: Label description
            
        Returns:
            GitHub label data (must include: name, color, description, id)
        """
    
    @abstractmethod
    def list_labels(self) -> List[Dict[str, Any]]:
        """List all repository labels.
        
        Returns:
            List of label data dictionaries
        """
    
    @abstractmethod
    def update_label(
        self,
        name: str,
        new_name: Optional[str] = None,
        color: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update an existing label.
        
        Args:
            name: Current label name
            new_name: New label name
            color: New color hex code
            description: New description
            
        Returns:
            Updated label data
        """
    
    @abstractmethod
    def delete_label(self, name: str) -> None:
        """Delete a label.
        
        Args:
            name: Label name to delete
        """
    
    # ============================================================================
    # Milestones
    # ============================================================================
    
    @abstractmethod
    def create_milestone(
        self,
        title: str,
        state: str = "open",
        description: str = "",
        due_on: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new milestone.
        
        Args:
            title: Milestone title
            state: Milestone state ("open" or "closed")
            description: Milestone description
            due_on: Due date (ISO 8601 format)
            
        Returns:
            GitHub milestone data (must include: number, title, state, description)
        """
    
    @abstractmethod
    def list_milestones(
        self,
        state: str = "open"
    ) -> List[Dict[str, Any]]:
        """List milestones.
        
        Args:
            state: Milestone state ("open", "closed", "all")
            
        Returns:
            List of milestone data dictionaries
        """
    
    @abstractmethod
    def update_milestone(
        self,
        milestone_number: int,
        title: Optional[str] = None,
        state: Optional[str] = None,
        description: Optional[str] = None,
        due_on: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update an existing milestone.
        
        Args:
            milestone_number: Milestone number
            title: New title
            state: New state ("open" or "closed")
            description: New description
            due_on: New due date
            
        Returns:
            Updated milestone data
        """
    
    # ============================================================================
    # Repository Info
    # ============================================================================
    
    @abstractmethod
    def get_repo_info(self) -> Dict[str, str]:
        """Get repository owner and name.
        
        Returns:
            Dict with keys: owner, repo
        """


def get_github_backend(repo_path: Path) -> GitHubOperationsService:
    """Get appropriate GitHub backend based on availability.
    
    Selection precedence:
        1. Environment override: CHIMERA_LAB_GITHUB_BACKEND=api|cli
        2. gh CLI (if available and authenticated) - PREFERRED
        3. API with CHIMERA_LAB_CLI_GITHUB_API env var (fallback)
        4. Raise error if no backend available
    
    Args:
        repo_path: Path to the git repository
        
    Returns:
        GitHubOperationsService implementation (CLI or API backend)
        
    Raises:
        RuntimeError: If no backend is available
        
    Examples:
        >>> backend = get_github_backend(Path.cwd())
        Using GitHub CLI backend
        >>> labels = backend.list_labels()
    """
    from cmrlab.services.backends.github_cli_backend import GitHubCLIBackend
    from cmrlab.services.backends.github_api_backend import GitHubAPIBackend
    
    # Check for environment override
    override = os.getenv("CHIMERA_LAB_GITHUB_BACKEND", "").lower()
    if override == "api":
        console.print("[dim]Using GitHub API backend (override)[/dim]")
        return GitHubAPIBackend(repo_path)
    elif override == "cli":
        console.print("[dim]Using GitHub CLI backend (override)[/dim]")
        return GitHubCLIBackend(repo_path)
    
    # Try gh CLI first (preferred method)
    if shutil.which("gh"):
        try:
            # Verify gh is authenticated
            result = subprocess.run(
                ["gh", "auth", "status"],
                capture_output=True,
                text=True,
                check=False,
                cwd=repo_path
            )
            
            if result.returncode == 0:
                console.print("[dim]Using GitHub CLI backend[/dim]")
                return GitHubCLIBackend(repo_path)
            else:
                console.print("[yellow]gh CLI found but not authenticated[/yellow]")
                console.print("[yellow]Hint: Run 'gh auth login' to authenticate[/yellow]")
        
        except Exception as e:
            console.print(f"[yellow]gh CLI check failed: {e}[/yellow]")
    
    # Fallback to API backend
    if os.getenv("CHIMERA_LAB_CLI_GITHUB_API"):
        console.print("[dim]Using GitHub API backend (fallback)[/dim]")
        console.print("[yellow]Consider using gh CLI: gh auth login[/yellow]")
        return GitHubAPIBackend(repo_path)
    
    # No backend available
    raise RuntimeError(
        "No GitHub backend available. Choose one:\n"
        "  1. [Preferred] Install and authenticate gh CLI:\n"
        "       gh auth login\n"
        "  2. [Legacy] Set environment variable:\n"
        "       export CHIMERA_LAB_CLI_GITHUB_API=your_token"
    )
