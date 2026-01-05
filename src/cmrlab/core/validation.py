"""Centralized validation functions for chimera-lab-cli.

This module provides common validation patterns to eliminate duplication
across commands and services, with consistent error messages and behavior.
"""

import os
from pathlib import Path
from typing import Optional

from cmrlab.core.exceptions import ValidationError, PathNotFoundError, GitOperationError


def validate_organization_path(org_path: Optional[str] = None) -> Path:
    """Validate organization path exists and is accessible.
    
    Args:
        org_path: Optional organization path (uses env var if None)
        
    Returns:
        Validated Path object
        
    Raises:
        PathNotFoundError: If organization path not found or invalid
    """
    if not org_path:
        org_path = os.getenv("CHIMERA_LAB_CLI_ORG_PATH")
    
    if not org_path:
        raise PathNotFoundError(
            "Organization path not configured",
            hint="Set CHIMERA_LAB_CLI_ORG_PATH environment variable"
        )
    
    path = Path(org_path).expanduser().resolve()
    
    if not path.exists():
        raise PathNotFoundError(
            f"Organization path does not exist: {path}",
            hint="Ensure the organization directory exists and is accessible"
        )
    
    if not path.is_dir():
        raise PathNotFoundError(
            f"Organization path is not a directory: {path}",
            hint="CHIMERA_LAB_CLI_ORG_PATH must point to a directory"
        )
    
    return path


def validate_repository_path(repo_path: Optional[Path] = None) -> Path:
    """Validate repository path is in a Git repository.
    
    Args:
        repo_path: Optional repository path (uses current directory if None)
        
    Returns:
        Validated repository root Path
        
    Raises:
        GitOperationError: If not in a Git repository
        PathNotFoundError: If path doesn't exist
    """
    if repo_path is None:
        repo_path = Path.cwd()
    
    repo_path = Path(repo_path).expanduser().resolve()
    
    if not repo_path.exists():
        raise PathNotFoundError(
            f"Repository path does not exist: {repo_path}",
            hint="Ensure the repository path exists"
        )
    
    # Walk up to find .git directory
    current = repo_path
    while current != current.parent:
        if (current / ".git").exists():
            return current
        current = current.parent
    
    raise GitOperationError(
        "Not in a Git repository",
        hint="Run from within a Git repository or initialize with 'git init'"
    )


def validate_chimera_lab_structure(repo_path: Path) -> Path:
    """Validate repository has .chimera-lab structure.
    
    Args:
        repo_path: Repository root path
        
    Returns:
        Path to .chimera-lab directory
        
    Raises:
        ValidationError: If .chimera-lab structure missing or invalid
    """
    chimera_dir = repo_path / ".chimera-lab"
    
    if not chimera_dir.exists():
        raise ValidationError(
            "Repository missing .chimera-lab structure",
            hint="Initialize with 'cmr repo init' to create structure"
        )
    
    if not chimera_dir.is_dir():
        raise ValidationError(
            ".chimera-lab is not a directory",
            hint="Remove .chimera-lab file and run 'cmr repo init'"
        )
    
    # Check for required files
    meta_file = chimera_dir / "meta.json"
    if not meta_file.exists():
        raise ValidationError(
            "Missing meta.json in .chimera-lab directory",
            hint="Run 'cmr repo init' to create required files"
        )
    
    return chimera_dir


def validate_github_token() -> str:
    """Validate GitHub API token is available.
    
    Returns:
        GitHub API token
        
    Raises:
        ValidationError: If token not found or invalid
    """
    token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
    
    if not token:
        raise ValidationError(
            "GitHub API token not configured",
            hint="Set CHIMERA_LAB_CLI_GITHUB_API environment variable"
        )
    
    if len(token.strip()) < 20:  # Basic length check
        raise ValidationError(
            "GitHub API token appears invalid (too short)",
            hint="Ensure CHIMERA_LAB_CLI_GITHUB_API contains a valid GitHub token"
        )
    
    return token.strip()


def validate_template_name(template: str) -> str:
    """Validate template name follows conventions.
    
    Args:
        template: Template name to validate
        
    Returns:
        Validated template name
        
    Raises:
        ValidationError: If template name invalid
    """
    if not template:
        raise ValidationError("Template name cannot be empty")
    
    if not template.endswith(".template"):
        raise ValidationError(
            f"Template name must end with '.template': {template}",
            hint="Use format like 'app.template' or 'project.template'"
        )
    
    # Check for valid characters
    base_name = template[:-9]  # Remove .template suffix
    if not base_name or not base_name.replace(".", "").replace("-", "").replace("_", "").isalnum():
        raise ValidationError(
            f"Template name contains invalid characters: {template}",
            hint="Use only alphanumeric characters, dots, hyphens, and underscores"
        )
    
    return template


def validate_file_exists(file_path: Path, description: str = "File") -> Path:
    """Validate file exists and is readable.
    
    Args:
        file_path: Path to file
        description: Description for error messages
        
    Returns:
        Validated file path
        
    Raises:
        PathNotFoundError: If file doesn't exist or isn't readable
    """
    if not file_path.exists():
        raise PathNotFoundError(
            f"{description} not found: {file_path}",
            hint="Ensure the file exists and path is correct"
        )
    
    if not file_path.is_file():
        raise PathNotFoundError(
            f"{description} is not a file: {file_path}",
            hint="Path must point to a regular file"
        )
    
    return file_path
