"""Submodule management service.

Provides business logic for git submodule operations including update,
commit, status, and sync workflows. Uses GitClient for all git interactions.
"""

from pathlib import Path
from typing import List

from cmrlab.services.git_client import GitClient
from cmrlab.types.service_models import (
    SubmoduleInfo,
    SubmoduleUpdateResult,
    SubmoduleCommitResult,
    SubmoduleSyncResult,
)


class SubmoduleService:
    """Service layer for git submodule operations."""
    
    def __init__(self, git_client: GitClient):
        """Initialize SubmoduleService.
        
        Args:
            git_client: GitClient instance for git operations
        """
        self.git_client = git_client
    
    def list_submodules(self, repo_path: Path) -> List[Path]:
        """List all submodules in repository.
        
        Args:
            repo_path: Path to repository root
            
        Returns:
            List of submodule paths relative to repository root
        """
        result = self.git_client.run_git_command(
            [
                "-C", str(repo_path),
                "config", "--file", ".gitmodules",
                "--get-regexp", "path"
            ]
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            return []
        
        paths: List[Path] = []
        for line in result.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                paths.append(Path(parts[1]))
        
        return paths
    
    def update_submodule(self, repo_path: Path, submodule_path: Path) -> SubmoduleUpdateResult:
        """Update a submodule (fetch, checkout main, pull).
        
        Args:
            repo_path: Path to repository root
            submodule_path: Relative path to submodule
            
        Returns:
            SubmoduleUpdateResult with status
        """
        sub_path = repo_path / submodule_path
        
        # Fetch
        fetch_result = self.git_client.run_git_command(["fetch"], cwd=sub_path)
        if fetch_result.returncode != 0:
            return SubmoduleUpdateResult(
                path=submodule_path,
                status=f"Error: {fetch_result.stderr.strip() or 'fetch failed'}",
                success=False
            )
        
        # Checkout main
        checkout_result = self.git_client.run_git_command(["checkout", "main"], cwd=sub_path)
        if checkout_result.returncode != 0:
            return SubmoduleUpdateResult(
                path=submodule_path,
                status=f"Error: {checkout_result.stderr.strip() or 'checkout failed'}",
                success=False
            )
        
        # Pull
        pull_result = self.git_client.run_git_command(["pull", "origin", "main"], cwd=sub_path)
        if pull_result.returncode != 0:
            return SubmoduleUpdateResult(
                path=submodule_path,
                status=f"Error: {pull_result.stderr.strip() or 'pull failed'}",
                success=False
            )
        
        return SubmoduleUpdateResult(
            path=submodule_path,
            status="Updated",
            success=True
        )
    
    def commit_submodule(
        self,
        repo_path: Path,
        submodule_path: Path,
        message: str,
        push: bool = False
    ) -> SubmoduleCommitResult:
        """Commit changes in a submodule.
        
        Args:
            repo_path: Path to repository root
            submodule_path: Relative path to submodule
            message: Commit message
            push: Whether to push after committing
            
        Returns:
            SubmoduleCommitResult with status
        """
        sub_path = repo_path / submodule_path
        
        # Check if there are changes
        status_result = self.git_client.run_git_command(["status", "--porcelain"], cwd=sub_path)
        if status_result.returncode != 0:
            return SubmoduleCommitResult(
                path=submodule_path,
                status=f"Error: {status_result.stderr.strip() or 'status check failed'}",
                success=False,
                pushed=False
            )
        
        if not status_result.stdout.strip():
            return SubmoduleCommitResult(
                path=submodule_path,
                status="Clean",
                success=True,
                pushed=False
            )
        
        # Ensure on main branch
        checkout_result = self.git_client.run_git_command(["checkout", "main"], cwd=sub_path)
        if checkout_result.returncode != 0:
            return SubmoduleCommitResult(
                path=submodule_path,
                status=f"Error: {checkout_result.stderr.strip() or 'checkout failed'}",
                success=False,
                pushed=False
            )
        
        # Stage changes
        add_result = self.git_client.run_git_command(["add", "."], cwd=sub_path)
        if add_result.returncode != 0:
            return SubmoduleCommitResult(
                path=submodule_path,
                status=f"Error: {add_result.stderr.strip() or 'add failed'}",
                success=False,
                pushed=False
            )
        
        # Commit
        commit_result = self.git_client.run_git_command(["commit", "-m", message], cwd=sub_path)
        if commit_result.returncode != 0:
            # Check if it's just "nothing to commit"
            if "nothing to commit" in commit_result.stderr.lower() or "nothing to commit" in commit_result.stdout.lower():
                return SubmoduleCommitResult(
                    path=submodule_path,
                    status="Clean",
                    success=True,
                    pushed=False
                )
            return SubmoduleCommitResult(
                path=submodule_path,
                status=f"Error: {commit_result.stderr.strip() or 'commit failed'}",
                success=False,
                pushed=False
            )
        
        # Push if requested
        if push:
            push_result = self.git_client.run_git_command(["push", "origin", "main"], cwd=sub_path)
            if push_result.returncode != 0:
                return SubmoduleCommitResult(
                    path=submodule_path,
                    status=f"Error: {push_result.stderr.strip() or 'push failed'}",
                    success=False,
                    pushed=False
                )
            return SubmoduleCommitResult(
                path=submodule_path,
                status="Committed & pushed",
                success=True,
                pushed=True
            )
        
        return SubmoduleCommitResult(
            path=submodule_path,
            status="Committed",
            success=True,
            pushed=False
        )
    
    def get_submodule_status(self, repo_path: Path, submodule_path: Path) -> SubmoduleInfo:
        """Get status information for a submodule.
        
        Args:
            repo_path: Path to repository root
            submodule_path: Relative path to submodule
            
        Returns:
            SubmoduleInfo with current state
        """
        sub_path = repo_path / submodule_path
        
        # Get branch
        branch_result = self.git_client.run_git_command(["branch", "--show-current"], cwd=sub_path)
        if branch_result.returncode != 0:
            return SubmoduleInfo(
                path=submodule_path,
                branch="?",
                commit="?",
                dirty=False,
                ahead=0,
                behind=0,
                error=branch_result.stderr.strip() or "branch check failed"
            )
        
        # Get commit
        commit_result = self.git_client.run_git_command(["rev-parse", "--short", "HEAD"], cwd=sub_path)
        commit_hash = commit_result.stdout.strip() if commit_result.returncode == 0 else "?"
        
        # Check if dirty
        dirty_result = self.git_client.run_git_command(["status", "--porcelain"], cwd=sub_path)
        is_dirty = bool(dirty_result.stdout.strip()) if dirty_result.returncode == 0 else False
        
        # Get ahead/behind
        ahead = behind = 0
        ab_result = self.git_client.run_git_command(
            ["rev-list", "--left-right", "--count", "origin/main...HEAD"],
            cwd=sub_path
        )
        if ab_result.returncode == 0 and ab_result.stdout.strip():
            parts = ab_result.stdout.strip().split()
            if len(parts) == 2:
                behind_str, ahead_str = parts
                ahead = int(ahead_str) if ahead_str.isdigit() else 0
                behind = int(behind_str) if behind_str.isdigit() else 0
        
        return SubmoduleInfo(
            path=submodule_path,
            branch=branch_result.stdout.strip() or "?",
            commit=commit_hash,
            dirty=is_dirty,
            ahead=ahead,
            behind=behind,
            error=""
        )
    
    def sync_submodule(
        self,
        repo_path: Path,
        submodule_path: Path,
        message: str
    ) -> SubmoduleSyncResult:
        """Sync a submodule (update + commit + push).
        
        Args:
            repo_path: Path to repository root
            submodule_path: Relative path to submodule
            message: Commit message
            
        Returns:
            SubmoduleSyncResult with combined status
        """
        # Update
        update_result = self.update_submodule(repo_path, submodule_path)
        
        # Commit and push
        commit_result = self.commit_submodule(repo_path, submodule_path, message, push=True)
        
        success = update_result.success and commit_result.success
        
        return SubmoduleSyncResult(
            path=submodule_path,
            update_status=update_result.status,
            commit_status=commit_result.status,
            success=success
        )
