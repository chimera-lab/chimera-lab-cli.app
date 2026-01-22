"""GitHub API backend implementation using REST API with token authentication.

This backend uses the traditional GitHub REST API with personal access token.
It's maintained for:
    - Fallback when gh CLI is not available
    - CI/CD environments that prefer explicit tokens

Requirements:
    - CHIMERA_LAB_CLI_GITHUB_API environment variable with valid token
"""

import os
import requests
from typing import List, Dict, Optional, Any
from pathlib import Path
from cmrlab.services.github_operations_service import GitHubOperationsService
from cmrlab.services.git_client import GitClient


class GitHubAPIError(Exception):
    """Exception raised when GitHub API request fails."""


class GitHubAPIBackend(GitHubOperationsService):
    """GitHub API backend using REST API with personal access token.
    
    Used as fallback when gh CLI is not available.
    """
    
    def __init__(self, repo_path: Path):
        """Initialize API backend.
        
        Args:
            repo_path: Path to the git repository
            
        Raises:
            ValueError: If CHIMERA_LAB_CLI_GITHUB_API not set
            GitHubAPIError: If repository info cannot be determined
        """
        super().__init__(repo_path)
        
        self.token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
        if not self.token:
            raise ValueError(
                "CHIMERA_LAB_CLI_GITHUB_API environment variable not set. "
                "Either set this variable or use gh CLI: gh auth login"
            )
        
        self.headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }
        
        self.base_url = "https://api.github.com"
        
        # Get repository info
        repo_info = self.get_repo_info()
        self.owner = repo_info["owner"]
        self.repo = repo_info["repo"]
    
    def _request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Any:
        """Make authenticated GitHub API request.
        
        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint (e.g., "/repos/{owner}/{repo}/issues")
            json_data: JSON payload for request body
            params: Query parameters
            
        Returns:
            Parsed JSON response
            
        Raises:
            GitHubAPIError: If request fails
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=json_data,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            
            # Some DELETE requests return 204 No Content
            if response.status_code == 204:
                return None
            
            return response.json()
        
        except requests.HTTPError as e:
            error_msg = f"GitHub API error: {e}"
            if e.response is not None:
                try:
                    error_data = e.response.json()
                    error_msg = f"GitHub API error: {error_data.get('message', str(e))}"
                except:
                    pass
            raise GitHubAPIError(error_msg)
        
        except requests.RequestException as e:
            raise GitHubAPIError(f"GitHub API request failed: {e}")
    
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
        """Create issue using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/issues"
        
        payload = {
            "title": title,
            "body": body or "",
        }
        
        if labels:
            payload["labels"] = labels
        
        if milestone:
            payload["milestone"] = milestone
        
        if assignees:
            payload["assignees"] = assignees
        
        return self._request("POST", endpoint, json_data=payload)
    
    def list_issues(
        self,
        state: str = "all",
        labels: Optional[List[str]] = None,
        milestone: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List issues using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/issues"
        
        params = {
            "state": state,
            "per_page": 100,
        }
        
        if labels:
            params["labels"] = ",".join(labels)
        
        if milestone:
            params["milestone"] = milestone
        
        # Handle pagination
        all_issues = []
        page = 1
        
        while True:
            params["page"] = page
            issues = self._request("GET", endpoint, params=params)
            
            if not issues:
                break
            
            all_issues.extend(issues)
            
            # If we got less than per_page, we're done
            if len(issues) < 100:
                break
            
            page += 1
        
        return all_issues
    
    def update_issue(
        self,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
        labels: Optional[List[str]] = None,
        milestone: Optional[int] = None
    ) -> Dict[str, Any]:
        """Update issue using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/issues/{issue_number}"
        
        payload = {}
        
        if title is not None:
            payload["title"] = title
        
        if body is not None:
            payload["body"] = body
        
        if state is not None:
            payload["state"] = state
        
        if labels is not None:
            payload["labels"] = labels
        
        if milestone is not None:
            payload["milestone"] = milestone
        
        return self._request("PATCH", endpoint, json_data=payload)
    
    # ============================================================================
    # Labels
    # ============================================================================
    
    def create_label(
        self,
        name: str,
        color: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """Create label using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/labels"
        
        payload = {
            "name": name,
            "color": color,
        }
        
        if description:
            payload["description"] = description
        
        return self._request("POST", endpoint, json_data=payload)
    
    def list_labels(self) -> List[Dict[str, Any]]:
        """List labels using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/labels"
        
        params = {"per_page": 100}
        
        # Handle pagination
        all_labels = []
        page = 1
        
        while True:
            params["page"] = page
            labels = self._request("GET", endpoint, params=params)
            
            if not labels:
                break
            
            all_labels.extend(labels)
            
            if len(labels) < 100:
                break
            
            page += 1
        
        return all_labels
    
    def update_label(
        self,
        name: str,
        new_name: Optional[str] = None,
        color: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update label using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/labels/{name}"
        
        payload = {}
        
        if new_name is not None:
            payload["new_name"] = new_name
        
        if color is not None:
            payload["color"] = color
        
        if description is not None:
            payload["description"] = description
        
        return self._request("PATCH", endpoint, json_data=payload)
    
    def delete_label(self, name: str) -> None:
        """Delete label using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/labels/{name}"
        self._request("DELETE", endpoint)
    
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
        """Create milestone using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/milestones"
        
        payload = {
            "title": title,
            "state": state,
        }
        
        if description:
            payload["description"] = description
        
        if due_on:
            payload["due_on"] = due_on
        
        return self._request("POST", endpoint, json_data=payload)
    
    def list_milestones(
        self,
        state: str = "open"
    ) -> List[Dict[str, Any]]:
        """List milestones using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/milestones"
        
        params = {
            "state": state,
            "per_page": 100,
        }
        
        # Handle pagination
        all_milestones = []
        page = 1
        
        while True:
            params["page"] = page
            milestones = self._request("GET", endpoint, params=params)
            
            if not milestones:
                break
            
            all_milestones.extend(milestones)
            
            if len(milestones) < 100:
                break
            
            page += 1
        
        return all_milestones
    
    def update_milestone(
        self,
        milestone_number: int,
        title: Optional[str] = None,
        state: Optional[str] = None,
        description: Optional[str] = None,
        due_on: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update milestone using REST API."""
        endpoint = f"/repos/{self.owner}/{self.repo}/milestones/{milestone_number}"
        
        payload = {}
        
        if title is not None:
            payload["title"] = title
        
        if state is not None:
            payload["state"] = state
        
        if description is not None:
            payload["description"] = description
        
        if due_on is not None:
            payload["due_on"] = due_on
        
        return self._request("PATCH", endpoint, json_data=payload)
    
    # ============================================================================
    # Repository Info
    # ============================================================================
    
    def get_repo_info(self) -> Dict[str, str]:
        """Get repository owner and name from git remote."""
        git_client = GitClient()
        repo_info = git_client.get_repo_info(self.repo_path)
        
        if not repo_info:
            raise GitHubAPIError(
                f"Could not determine repository info from: {self.repo_path}"
            )
        
        return {
            "owner": repo_info["owner"],
            "repo": repo_info["repo"]
        }
