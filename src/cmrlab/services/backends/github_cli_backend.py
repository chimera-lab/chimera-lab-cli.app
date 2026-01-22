"""GitHub CLI backend implementation using 'gh' command-line tool.

This backend uses the GitHub CLI (gh) for all GitHub operations. It requires:
    - gh CLI installed (https://cli.github.com/)
    - Authenticated with: gh auth login

Advantages:
    - No need for environment variables or token management
    - Uses official GitHub authentication (OAuth)
    - Automatic token refresh
    - Support for SSO and multiple accounts
"""

import subprocess
import json
from typing import List, Dict, Optional, Any
from pathlib import Path
from cmrlab.services.github_operations_service import GitHubOperationsService


class GitHubCLIError(Exception):
    """Exception raised when gh CLI command fails."""


class GitHubCLINotAuthenticatedError(GitHubCLIError):
    """Exception raised when gh CLI is not authenticated."""


class GitHubCLIBackend(GitHubOperationsService):
    """GitHub operations using gh CLI.
    
    Uses subprocess to call 'gh' commands for all GitHub operations.
    Preferred backend when gh CLI is available and authenticated.
    """
    
    def __init__(self, repo_path: Path):
        """Initialize CLI backend.
        
        Args:
            repo_path: Path to the git repository
            
        Raises:
            GitHubCLINotAuthenticatedError: If gh is not authenticated
        """
        super().__init__(repo_path)
        self._verify_gh_auth()
    
    def _verify_gh_auth(self) -> None:
        """Verify that gh CLI is authenticated.
        
        Raises:
            GitHubCLINotAuthenticatedError: If not authenticated
        """
        result = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            text=True,
            check=False,
            cwd=self.repo_path
        )
        
        if result.returncode != 0:
            raise GitHubCLINotAuthenticatedError(
                "gh CLI is not authenticated. Run: gh auth login"
            )
    
    def _run_gh(self, args: List[str], **kwargs) -> subprocess.CompletedProcess:
        """Execute gh command with error handling.
        
        Args:
            args: Command arguments (without 'gh' prefix)
            **kwargs: Additional subprocess.run arguments
            
        Returns:
            Completed process result
            
        Raises:
            GitHubCLIError: If command fails
        """
        result = subprocess.run(
            ["gh"] + args,
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            check=False,
            **kwargs
        )
        
        if result.returncode != 0:
            error_msg = result.stderr.strip() or result.stdout.strip()
            raise GitHubCLIError(f"gh command failed: {error_msg}")
        
        return result
    
    # ============================================================================
    # Issues
    # ============================================================================
    
    def create_issue(
        self,
        title: str,
        body: str = "",
        labels: Optional[List[str]] = None,
        milestone: Optional[int] = None,
        assignees: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create issue using gh CLI."""
        args = ["issue", "create", "--title", title, "--body", body or ""]
        
        if labels:
            for label in labels:
                args.extend(["--label", label])
        
        if milestone:
            args.extend(["--milestone", str(milestone)])
        
        if assignees:
            for assignee in assignees:
                args.extend(["--assignee", assignee])
        
        # Request JSON output with specific fields
        args.extend(["--json", "number,title,state,url,updatedAt,body,labels,milestone"])
        
        result = self._run_gh(args)
        return json.loads(result.stdout)
    
    def list_issues(
        self,
        state: str = "all",
        labels: Optional[List[str]] = None,
        milestone: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List issues using gh CLI."""
        args = ["issue", "list", "--state", state]
        
        if labels:
            args.extend(["--label", ",".join(labels)])
        
        if milestone:
            args.extend(["--milestone", milestone])
        
        # Request JSON output
        args.extend(["--json", "number,title,body,state,labels,milestone,updatedAt,url"])
        args.extend(["--limit", "1000"])  # Get all issues
        
        result = self._run_gh(args)
        return json.loads(result.stdout)
    
    def update_issue(
        self,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
        labels: Optional[List[str]] = None,
        milestone: Optional[int] = None
    ) -> Dict[str, Any]:
        """Update issue using gh CLI."""
        args = ["issue", "edit", str(issue_number)]
        
        if title:
            args.extend(["--title", title])
        
        if body is not None:
            args.extend(["--body", body])
        
        if labels is not None:
            # Clear existing labels and set new ones
            args.extend(["--remove-label", "*"])
            for label in labels:
                args.extend(["--add-label", label])
        
        if milestone is not None:
            args.extend(["--milestone", str(milestone)])
        
        self._run_gh(args)
        
        # Close/reopen if state changed
        if state == "closed":
            self._run_gh(["issue", "close", str(issue_number)])
        elif state == "open":
            self._run_gh(["issue", "reopen", str(issue_number)])
        
        # Get updated issue data
        result = self._run_gh([
            "issue", "view", str(issue_number),
            "--json", "number,title,body,state,labels,milestone,updatedAt,url"
        ])
        return json.loads(result.stdout)
    
    # ============================================================================
    # Labels
    # ============================================================================
    
    def create_label(
        self,
        name: str,
        color: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """Create label using gh CLI."""
        args = ["label", "create", name, "--color", color]
        
        if description:
            args.extend(["--description", description])
        
        # gh label create doesn't return JSON, so we create then fetch
        self._run_gh(args)
        
        # Get label details
        labels = self.list_labels()
        label = next((l for l in labels if l["name"] == name), None)
        
        if not label:
            raise GitHubCLIError(f"Label '{name}' created but not found in list")
        
        return label
    
    def list_labels(self) -> List[Dict[str, Any]]:
        """List labels using gh CLI."""
        result = self._run_gh([
            "label", "list",
            "--json", "name,color,description,id",
            "--limit", "1000"
        ])
        return json.loads(result.stdout)
    
    def update_label(
        self,
        name: str,
        new_name: Optional[str] = None,
        color: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update label using gh CLI."""
        args = ["label", "edit", name]
        
        if new_name:
            args.extend(["--name", new_name])
        
        if color:
            args.extend(["--color", color])
        
        if description is not None:
            args.extend(["--description", description])
        
        self._run_gh(args)
        
        # Get updated label
        target_name = new_name or name
        labels = self.list_labels()
        label = next((l for l in labels if l["name"] == target_name), None)
        
        if not label:
            raise GitHubCLIError(f"Label '{target_name}' not found after update")
        
        return label
    
    def delete_label(self, name: str) -> None:
        """Delete label using gh CLI."""
        self._run_gh(["label", "delete", name, "--yes"])
    
    # ============================================================================
    # Milestones
    # ============================================================================
    
    def create_milestone(
        self,
        title: str,
        state: str = "open",
        description: str = "",
        due_on: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create milestone using gh api (no native gh milestone command).
        
        Uses gh api to call the REST API endpoint.
        """
        args = ["api", "/repos/{owner}/{repo}/milestones", "-X", "POST"]
        args.extend(["-f", f"title={title}"])
        args.extend(["-f", f"state={state}"])
        
        if description:
            args.extend(["-f", f"description={description}"])
        
        if due_on:
            args.extend(["-f", f"due_on={due_on}"])
        
        result = self._run_gh(args)
        return json.loads(result.stdout)
    
    def list_milestones(
        self,
        state: str = "open"
    ) -> List[Dict[str, Any]]:
        """List milestones using gh api."""
        args = ["api", "/repos/{owner}/{repo}/milestones"]
        args.extend(["--method", "GET"])
        args.extend(["-f", f"state={state}"])
        args.extend(["-f", "per_page=100"])
        
        result = self._run_gh(args)
        return json.loads(result.stdout)
    
    def update_milestone(
        self,
        milestone_number: int,
        title: Optional[str] = None,
        state: Optional[str] = None,
        description: Optional[str] = None,
        due_on: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update milestone using gh api."""
        args = ["api", f"/repos/{{owner}}/{{repo}}/milestones/{milestone_number}"]
        args.extend(["-X", "PATCH"])
        
        if title:
            args.extend(["-f", f"title={title}"])
        
        if state:
            args.extend(["-f", f"state={state}"])
        
        if description is not None:
            args.extend(["-f", f"description={description}"])
        
        if due_on is not None:
            args.extend(["-f", f"due_on={due_on}"])
        
        result = self._run_gh(args)
        return json.loads(result.stdout)
    
    # ============================================================================
    # Repository Info
    # ============================================================================
    
    def get_repo_info(self) -> Dict[str, str]:
        """Get repository owner and name using gh CLI."""
        result = self._run_gh([
            "repo", "view",
            "--json", "owner,name",
            "-q", ".owner.login + \"/\" + .name"
        ])
        
        full_name = result.stdout.strip()
        owner, repo = full_name.split("/", 1)
        
        return {"owner": owner, "repo": repo}
