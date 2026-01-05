"""Centralized GitHub API client with authentication and retry logic.

This module provides a single point for all GitHub API interactions,
eliminating duplicate token/header setup across services and adding
consistent retry behavior with rate limit handling.

REFACTORING (2026): This module replaces duplicate patterns found in:
- services/issue_service.py:127-133 (token + headers setup)
- services/label_service.py:145-151 (token + headers setup) 
- services/milestone_service.py:152-159 (token + headers setup)
- core/helpers.py:42-57 (get_github_headers function)

Impact: ~60 lines of duplicate code eliminated across 4 files.
Benefits: Single authentication point, unified retry logic, rate limiting.

Per REFACTORING_ANALYSIS.md Area 1: GitHub API Client Centralization
"""

import os
from typing import Optional, Dict, Any, List
import requests
from rich.console import Console

from cmrlab.core.retry import retry_with_backoff, RateLimitExceeded, RetryExhausted
from cmrlab.core.exceptions import ConfigError, GitHubAPIError
from cmrlab.exceptions import ConfigError
from cmrlab.utils.console import console

class GitHubClient:
    """Centralized GitHub API client with authentication and retry logic.
    
    Replaces duplicate API handling in:
    - services/issue_service.py:127-133 (token + headers)
    - services/label_service.py:145-151 (token + headers) 
    - services/milestone_service.py:152-159 (token + headers)
    - core/helpers.py:42-57 (get_github_headers function)
    
    Features:
    - Automatic token management from environment
    - Retry logic with exponential backoff
    - Rate limit handling
    - Structured error handling
    - Consistent timeout configuration
    """
    
    def __init__(self, token: Optional[str] = None, timeout: int = 30):
        """Initialize GitHub API client.
        
        Args:
            token: GitHub API token (reads from CHIMERA_LAB_CLI_GITHUB_API if None)
            timeout: Request timeout in seconds
            
        Raises:
            ConfigError: If no token is available
        """
        self.token = token or os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
        if not self.token:
            raise ConfigError(
                "GitHub API token not found",
                hint="Set CHIMERA_LAB_CLI_GITHUB_API environment variable"
            )
        
        self.timeout = timeout
        self.base_url = "https://api.github.com"
    
    @property
    def headers(self) -> Dict[str, str]:
        """Get authenticated headers for GitHub API requests."""
        return {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "chimera-lab-cli",
        }
    
    @retry_with_backoff(
        max_attempts=3,
        retryable_status_codes=(408, 429, 500, 502, 503, 504)
    )
    def request(
        self, 
        method: str, 
        endpoint: str, 
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make authenticated GitHub API request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            endpoint: API endpoint (e.g., 'repos/owner/repo/issues')
            json: JSON payload for POST/PUT requests
            params: Query parameters
            **kwargs: Additional requests arguments
            
        Returns:
            JSON response data
            
        Raises:
            GitHubAPIError: For API errors with context
            RateLimitExceeded: When rate limit cannot be handled
            RetryExhausted: When all retry attempts fail
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        try:
            response = requests.request(
                method=method.upper(),
                url=url,
                headers=self.headers,
                json=json,
                params=params,
                timeout=self.timeout,
                **kwargs
            )
            
            # Handle rate limiting before general error checking
            if response.status_code == 429:
                retry_after = response.headers.get('Retry-After')
                reset_time = response.headers.get('X-RateLimit-Reset')
                
                console.print(
                    f"[yellow]:warning: Rate limit exceeded. "
                    f"Retry after: {retry_after}s[/yellow]"
                )
                
                raise RateLimitExceeded(f"Rate limit exceeded. Reset at: {reset_time}")
            
            # Raise for other HTTP errors
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.JSONDecodeError:
            # Handle non-JSON responses
            raise GitHubAPIError(
                f"Invalid JSON response from {endpoint}",
                status_code=response.status_code if 'response' in locals() else None
            )
        except requests.exceptions.RequestException as e:
            # Handle network/request errors
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    message = error_data.get('message', str(e))
                    
                    raise GitHubAPIError(
                        message,
                        status_code=e.response.status_code,
                        response_data=error_data
                    )
                except Exception:
                    # If we can't parse the error response, use the original exception
                    raise GitHubAPIError(str(e))
            else:
                raise GitHubAPIError(str(e))
    
    # ========================================================================
    # Issue Operations
    # ========================================================================
    
    def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str = "",
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
        milestone: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new issue.
        
        Args:
            owner: Repository owner
            repo: Repository name
            title: Issue title
            body: Issue description
            labels: List of label names
            assignees: List of GitHub usernames
            milestone: Milestone title
            
        Returns:
            Created issue data from GitHub API
        """
        payload = {
            "title": title,
            "body": body,
        }
        
        if labels:
            payload["labels"] = labels
        if assignees:
            payload["assignees"] = assignees
        if milestone:
            payload["milestone"] = milestone
        
        return self.request("POST", f"repos/{owner}/{repo}/issues", json=payload)
    
    def get_issues(
        self,
        owner: str,
        repo: str,
        state: str = "all",
        per_page: int = 100
    ) -> List[Dict[str, Any]]:
        """Get repository issues.
        
        Args:
            owner: Repository owner
            repo: Repository name
            state: Issue state ('open', 'closed', 'all')
            per_page: Issues per page (max 100)
            
        Returns:
            List of issue data from GitHub API
        """
        params = {
            "state": state,
            "per_page": per_page,
        }
        
        return self.request("GET", f"repos/{owner}/{repo}/issues", params=params)
    
    # ========================================================================
    # Label Operations  
    # ========================================================================
    
    def create_label(
        self,
        owner: str,
        repo: str,
        name: str,
        color: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """Create a new label.
        
        Args:
            owner: Repository owner
            repo: Repository name
            name: Label name
            color: Label color (hex without #)
            description: Label description
            
        Returns:
            Created label data from GitHub API
        """
        payload = {
            "name": name,
            "color": color.lstrip("#"),
        }
        
        if description:
            payload["description"] = description
        
        return self.request("POST", f"repos/{owner}/{repo}/labels", json=payload)
    
    def get_labels(
        self,
        owner: str,
        repo: str,
        per_page: int = 100
    ) -> List[Dict[str, Any]]:
        """Get repository labels.
        
        Args:
            owner: Repository owner
            repo: Repository name  
            per_page: Labels per page (max 100)
            
        Returns:
            List of label data from GitHub API
        """
        params = {"per_page": per_page}
        return self.request("GET", f"repos/{owner}/{repo}/labels", params=params)
    
    # ========================================================================
    # Milestone Operations
    # ========================================================================
    
    def create_milestone(
        self,
        owner: str,
        repo: str,
        title: str,
        description: str = "",
        due_on: Optional[str] = None,
        state: str = "open"
    ) -> Dict[str, Any]:
        """Create a new milestone.
        
        Args:
            owner: Repository owner
            repo: Repository name
            title: Milestone title
            description: Milestone description
            due_on: Due date (ISO 8601 format)
            state: Milestone state ('open' or 'closed')
            
        Returns:
            Created milestone data from GitHub API
        """
        payload = {
            "title": title,
            "description": description,
            "state": state,
        }
        
        if due_on:
            payload["due_on"] = due_on
        
        return self.request("POST", f"repos/{owner}/{repo}/milestones", json=payload)
    
    def get_milestones(
        self,
        owner: str,
        repo: str,
        state: str = "all",
        per_page: int = 100
    ) -> List[Dict[str, Any]]:
        """Get repository milestones.
        
        Args:
            owner: Repository owner
            repo: Repository name
            state: Milestone state ('open', 'closed', 'all')
            per_page: Milestones per page (max 100)
            
        Returns:
            List of milestone data from GitHub API
        """
        params = {
            "state": state,
            "per_page": per_page,
        }
        
        return self.request("GET", f"repos/{owner}/{repo}/milestones", params=params)
