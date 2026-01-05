"""Git operations client with subprocess abstraction.

Provides a testable interface for git and gh CLI interactions.
All git operations should go through this client to enable mocking in tests.
"""

import re
import subprocess
from typing import Optional, List, Dict, Any, Tuple
from pathlib import Path

from cmrlab.types.service_models import GitCommandResult


class GitClient:
    """Abstraction for git and GitHub CLI operations.
    
    Encapsulates subprocess calls to git and gh CLI, making them
    testable through dependency injection. All timeouts and error
    handling are centralized here.
    """
    
    def __init__(self, default_timeout: int = 30):
        """Initialize GitClient.
        
        Args:
            default_timeout: Default timeout in seconds for git commands
        """
        self.default_timeout = default_timeout
    
    def run_git_command(
        self,
        args: List[str],
        cwd: Optional[Path] = None,
        timeout: Optional[int] = None,
        check: bool = False
    ) -> GitCommandResult:
        """Run a git command and return structured result.
        
        Args:
            args: Command arguments (e.g., ["status", "--short"])
            cwd: Working directory for command
            timeout: Timeout in seconds (uses default if None)
            check: Whether to raise exception on non-zero exit
            
        Returns:
            GitCommandResult with command output and status
        """
        timeout_val = timeout or self.default_timeout
        full_command = ["git"] + args
        command_str = " ".join(full_command)
        
        try:
            result = subprocess.run(
                full_command,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout_val
            )
            
            if check and result.returncode != 0:
                raise subprocess.CalledProcessError(
                    result.returncode,
                    command_str,
                    result.stdout,
                    result.stderr
                )
            
            return GitCommandResult(
                command=command_str,
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                timeout=False
            )
            
        except subprocess.TimeoutExpired:
            return GitCommandResult(
                command=command_str,
                returncode=-1,
                stdout="",
                stderr=f"Command timed out after {timeout_val}s",
                timeout=True
            )
        except FileNotFoundError:
            return GitCommandResult(
                command=command_str,
                returncode=-1,
                stdout="",
                stderr="git command not found",
                timeout=False
            )
    
    def run_gh_command(
        self,
        args: List[str],
        cwd: Optional[Path] = None,
        timeout: Optional[int] = None,
        check: bool = False
    ) -> GitCommandResult:
        """Run a GitHub CLI command and return structured result.
        
        Args:
            args: Command arguments (e.g., ["repo", "view", "--json", "name"])
            cwd: Working directory for command
            timeout: Timeout in seconds (uses default if None)
            check: Whether to raise exception on non-zero exit
            
        Returns:
            GitCommandResult with command output and status
        """
        timeout_val = timeout or self.default_timeout
        full_command = ["gh"] + args
        command_str = " ".join(full_command)
        
        try:
            result = subprocess.run(
                full_command,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout_val
            )
            
            if check and result.returncode != 0:
                raise subprocess.CalledProcessError(
                    result.returncode,
                    command_str,
                    result.stdout,
                    result.stderr
                )
            
            return GitCommandResult(
                command=command_str,
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                timeout=False
            )
            
        except subprocess.TimeoutExpired:
            return GitCommandResult(
                command=command_str,
                returncode=-1,
                stdout="",
                stderr=f"Command timed out after {timeout_val}s",
                timeout=True
            )
        except FileNotFoundError:
            return GitCommandResult(
                command=command_str,
                returncode=-1,
                stdout="",
                stderr="gh command not found",
                timeout=False
            )
    
    def get_config(self, key: str, repo_path: Path, local: bool = True) -> Optional[str]:
        """Get git config value.
        
        Args:
            key: Config key (e.g., "template.name")
            repo_path: Repository path
            local: Whether to use --local flag
            
        Returns:
            Config value or None if not found
        """
        args = ["config"]
        if local:
            args.append("--local")
        args.extend(["--get", key])
        
        result = self.run_git_command(args, cwd=repo_path, timeout=5)
        
        if result.success and result.stdout.strip():
            return result.stdout.strip()
        return None
    
    def set_config(self, key: str, value: str, repo_path: Path, local: bool = True) -> bool:
        """Set git config value.
        
        Args:
            key: Config key (e.g., "template.name")
            value: Value to set
            repo_path: Repository path
            local: Whether to use --local flag
            
        Returns:
            True if successful, False otherwise
        """
        args = ["config"]
        if local:
            args.append("--local")
        args.extend([key, value])
        
        result = self.run_git_command(args, cwd=repo_path, timeout=5)
        return result.success
    
    def is_git_repository(self, path: Path) -> bool:
        """Check if path is a git repository.
        
        Args:
            path: Path to check
            
        Returns:
            True if path is a git repository
        """
        result = self.run_git_command(
            ["rev-parse", "--git-dir"],
            cwd=path,
            timeout=5
        )
        return result.success
    
    def get_remote_url(self, repo_path: Path, remote: str = "origin") -> Optional[str]:
        """Get remote URL for a repository.
        
        Args:
            repo_path: Repository path
            remote: Remote name (default: "origin")
            
        Returns:
            Remote URL or None if not found
        """
        result = self.run_git_command(
            ["remote", "get-url", remote],
            cwd=repo_path,
            timeout=5
        )
        
        if result.success and result.stdout.strip():
            return result.stdout.strip()
        return None
    
    def extract_owner_repo(self, remote_url: str) -> Optional[Tuple[str, str]]:
        """Extract owner and repository name from a Git remote URL.
        
        Supports both HTTPS and SSH formats:
        - https://github.com/owner/repo.git
        - git@github.com:owner/repo.git
        
        Args:
            remote_url: Git remote URL
            
        Returns:
            Tuple of (owner, repo) or None if parsing fails
        """
        if not remote_url:
            return None
        
        # For SSH format: git@github.com:owner/repo.git
        ssh_match = re.search(r":([^/]+)/([^/.]+)", remote_url)
        if ssh_match:
            owner, repo = ssh_match.groups()
            return (owner, repo)
        
        # For HTTPS format: https://github.com/owner/repo.git
        # Skip domain (github.com) and match owner/repo
        https_match = re.search(r"github\.com/([^/]+)/([^/.]+)", remote_url)
        if https_match:
            owner, repo = https_match.groups()
            return (owner, repo)
        
        return None
    
    def get_repo_info(self, repo_path: Path) -> Optional[Dict[str, Any]]:
        """Get comprehensive repository information.
        
        Extracts owner, repository name, and remote URL from a git repository.
        Used by services to construct GitHub API URLs.
        
        Args:
            repo_path: Path to git repository
            
        Returns:
            Dict with keys: 'owner', 'repo', 'remote_url', or None if not a git repo
        """
        # Check if it's a git repository
        if not self.is_git_repository(repo_path):
            return None
        
        # Get remote URL
        remote_url = self.get_remote_url(repo_path)
        if not remote_url:
            return None
        
        # Extract owner and repo
        parsed = self.extract_owner_repo(remote_url)
        if not parsed:
            return None
        
        owner, repo = parsed
        
        return {
            "owner": owner,
            "repo": repo,
            "remote_url": remote_url
        }
    
    def get_repo_name_with_owner(self, repo_path: Path) -> Optional[str]:
        """Get repository name with owner from GitHub CLI.
        
        Args:
            repo_path: Repository path
            
        Returns:
            Name with owner (e.g., "chimera-lab/cli.app") or None
        """
        result = self.run_gh_command(
            ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
            cwd=repo_path,
            timeout=5
        )
        
        if result.success and result.stdout.strip():
            return result.stdout.strip()
        return None
    
    def get_template_repository_name(self, repo_path: Path) -> Optional[str]:
        """Get template repository name from GitHub API.
        
        Args:
            repo_path: Repository path
            
        Returns:
            Template repository name or None
        """
        result = self.run_gh_command(
            ["repo", "view", "--json", "templateRepository", "--jq", ".templateRepository.name"],
            cwd=repo_path,
            timeout=5
        )
        
        if result.success and result.stdout.strip() and result.stdout.strip() != "null":
            return result.stdout.strip()
        return None
    
    def check_github_repo_exists(
        self,
        repo_url: str,
        timeout: Optional[int] = None
    ) -> bool:
        """Check if a GitHub repository exists.
        
        Args:
            repo_url: GitHub repository URL (https or ssh)
            timeout: Timeout in seconds
            
        Returns:
            True if repository exists and is accessible, False otherwise
        """
        # Extract owner/repo from URL
        import re
        # Support both https://github.com/owner/repo and git@github.com:owner/repo.git
        match = re.search(r'github\.com[:/]([^/]+)/([^/\s]+?)(?:\.git)?/?$', repo_url)
        if not match:
            # Try a more flexible regex for HTTPS URLs (allows dots in repo name)
            match = re.search(r'github\.com/([^/]+)/([^/\s]+)', repo_url)
        
        if not match:
            return False
        
        owner, repo = match.groups()
        
        # Use gh api to check if repo exists
        result = self.run_gh_command(
            ["api", f"repos/{owner}/{repo}", "--method", "GET"],
            timeout=timeout or 10
        )
        
        return result.success
    
    def add_submodule(
        self,
        repo_path: Path,
        submodule_url: str,
        submodule_path: str
    ) -> GitCommandResult:
        """Add a git submodule.
        
        Args:
            repo_path: Repository path
            submodule_url: URL of submodule repository
            submodule_path: Path where submodule should be added
            
        Returns:
            GitCommandResult with operation status
        """
        return self.run_git_command(
            ["submodule", "add", submodule_url, submodule_path],
            cwd=repo_path,
            timeout=30
        )
    
    def update_submodule(
        self,
        repo_path: Path,
        submodule_path: Optional[str] = None,
        remote: bool = True,
        recursive: bool = True
    ) -> GitCommandResult:
        """Update git submodules to latest commits.
        
        Args:
            repo_path: Repository path
            submodule_path: Specific submodule path to update (if None, updates all)
            remote: Whether to fetch latest from remote
            recursive: Whether to update submodules recursively
            
        Returns:
            GitCommandResult with operation status
        """
        args = ["submodule", "update"]
        
        if remote:
            args.append("--remote")
        
        if recursive:
            args.append("--recursive")
            
        if submodule_path:
            args.append(submodule_path)
        
        return self.run_git_command(
            args,
            cwd=repo_path,
            timeout=60  # Longer timeout for submodule updates
        )
    
    def commit(
        self,
        repo_path: Path,
        message: str,
        add_all: bool = False
    ) -> GitCommandResult:
        """Create a git commit.
        
        Args:
            repo_path: Repository path
            message: Commit message
            add_all: Whether to add all changes before committing
            
        Returns:
            GitCommandResult with operation status
        """
        if add_all:
            add_result = self.run_git_command(
                ["add", "."],
                cwd=repo_path,
                timeout=10
            )
            if not add_result.success:
                return add_result
        
        return self.run_git_command(
            ["commit", "-m", message],
            cwd=repo_path,
            timeout=10
        )
    
    def push(
        self,
        repo_path: Path,
        remote: str = "origin",
        branch: str = "main",
        set_upstream: bool = False
    ) -> GitCommandResult:
        """Push commits to remote.
        
        Args:
            repo_path: Repository path
            remote: Remote name
            branch: Branch name
            set_upstream: Whether to set upstream tracking
            
        Returns:
            GitCommandResult with operation status
        """
        args = ["push"]
        if set_upstream:
            args.extend(["-u", remote, branch])
        else:
            args.extend([remote, branch])
        
        return self.run_git_command(
            args,
            cwd=repo_path,
            timeout=30
        )
