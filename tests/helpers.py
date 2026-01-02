"""Helper utilities for creating test organizations and repositories.

Provides utilities for quickly setting up test environments with realistic
chimera-lab structures for integration and functional testing.
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any


def create_test_org(
    org_root: Path,
    org_name: str = "test-org",
    github_org: Optional[str] = None,
    create_config: bool = True,
    **config_kwargs
) -> Path:
    """Create a test organization structure.
    
    Creates a complete chimera-lab organization with:
    - .chimera-lab/config/org.json (if create_config=True)
    - .chimera-lab/agents/, docs/, knowledge/, prompts/ directories
    
    Args:
        org_root: Path where to create the organization
        org_name: Name of the organization
        github_org: GitHub organization name (defaults to org_name)
        create_config: Whether to create org.json with defaults
        **config_kwargs: Additional fields for org.json (e.g., slogan, template_root)
    
    Returns:
        Path to the created organization root
    """
    org_root.mkdir(parents=True, exist_ok=True)
    
    # Create .chimera-lab directories
    chimera_dir = org_root / ".chimera-lab"
    chimera_dir.mkdir(exist_ok=True)
    
    for subdir in ["config", "agents", "docs", "knowledge", "prompts"]:
        (chimera_dir / subdir).mkdir(exist_ok=True)
    
    # Create org.json if requested
    if create_config:
        config_data = {
            "org_name": org_name,
            "github_org": github_org or org_name,
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-01T00:00:00Z",
        }
        config_data.update(config_kwargs)
        
        config_file = chimera_dir / "config" / "org.json"
        config_file.write_text(json.dumps(config_data, indent=2) + "\n")
    
    return org_root


def create_test_repo(
    repo_root: Path,
    repo_name: str = "test.topic",
    description: str = "Test repository",
    create_config: bool = True,
    create_git: bool = True,
    create_meta: bool = True,
    **config_kwargs
) -> Path:
    """Create a test repository structure.
    
    Creates a complete chimera-lab repository with:
    - .git/ directory (if create_git=True)
    - .chimera-lab/config/repo.json (if create_config=True)
    - .chimera-lab/meta.json (if create_meta=True)
    - README.md
    
    Args:
        repo_root: Path where to create the repository
        repo_name: Name of the repository
        description: Repository description
        create_config: Whether to create repo.json
        create_git: Whether to create .git directory marker
        create_meta: Whether to create meta.json
        **config_kwargs: Additional fields for repo.json
    
    Returns:
        Path to the created repository root
    """
    repo_root.mkdir(parents=True, exist_ok=True)
    
    # Create .git if requested
    if create_git:
        git_dir = repo_root / ".git"
        git_dir.mkdir(exist_ok=True)
    
    # Create .chimera-lab directories
    chimera_dir = repo_root / ".chimera-lab"
    chimera_dir.mkdir(exist_ok=True)
    
    config_dir = chimera_dir / "config"
    config_dir.mkdir(exist_ok=True)
    
    # Create repo.json if requested
    if create_config:
        config_data = {
            "repo_name": repo_name,
            "description": description,
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-01T00:00:00Z",
        }
        config_data.update(config_kwargs)
        
        config_file = config_dir / "repo.json"
        config_file.write_text(json.dumps(config_data, indent=2) + "\n")
    
    # Create meta.json if requested
    if create_meta:
        meta_data = {
            "title": f"Test - {repo_name}",
            "description": description,
            "authors": ["test-author"],
        }
        
        meta_file = chimera_dir / "meta.json"
        meta_file.write_text(json.dumps(meta_data, indent=2) + "\n")
    
    # Create README
    readme = repo_root / "README.md"
    readme.write_text(f"# {repo_name}\n\n{description}\n")
    
    return repo_root


def create_test_org_with_repos(
    org_root: Path,
    org_name: str = "test-org",
    repos: Optional[Dict[str, Dict[str, Any]]] = None,
    **org_config_kwargs
) -> Path:
    """Create a test organization with multiple repositories.
    
    Creates an organization and multiple repositories within it.
    
    Args:
        org_root: Path where to create the organization
        org_name: Name of the organization
        repos: Dict of repo_name -> config_dict for multiple repositories
        **org_config_kwargs: Additional fields for org.json
    
    Returns:
        Path to the created organization root
        
    Example:
        >>> org_path = create_test_org_with_repos(
        ...     tmp_path,
        ...     org_name="my-org",
        ...     repos={
        ...         "repo1.topic": {"description": "First topic"},
        ...         "repo2.project": {"description": "First project"},
        ...     }
        ... )
    """
    # Create organization
    create_test_org(org_root, org_name, **org_config_kwargs)
    
    # Create repositories if provided
    if repos:
        for repo_name, repo_config in repos.items():
            repo_path = org_root / repo_name
            create_test_repo(
                repo_path,
                repo_name=repo_name,
                **repo_config
            )
    
    return org_root


def create_test_file(
    parent_dir: Path,
    filename: str,
    content: str = "",
    create_parents: bool = True
) -> Path:
    """Create a test file with content.
    
    Args:
        parent_dir: Parent directory for the file
        filename: Name of the file
        content: Content to write to the file
        create_parents: Whether to create parent directories
    
    Returns:
        Path to the created file
    """
    if create_parents:
        parent_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = parent_dir / filename
    file_path.write_text(content)
    
    return file_path


def assert_org_structure(org_root: Path) -> bool:
    """Assert that a directory has a valid chimera-lab org structure.
    
    Checks for:
    - .chimera-lab/ directory
    - .chimera-lab/config/ directory
    
    Args:
        org_root: Path to check
    
    Returns:
        True if valid, raises AssertionError otherwise
    """
    assert org_root.exists(), f"Organization root {org_root} does not exist"
    
    chimera_dir = org_root / ".chimera-lab"
    assert chimera_dir.exists(), f".chimera-lab directory missing at {org_root}"
    
    config_dir = chimera_dir / "config"
    assert config_dir.exists(), f".chimera-lab/config directory missing at {org_root}"
    
    return True


def assert_repo_structure(repo_root: Path, require_git: bool = True) -> bool:
    """Assert that a directory has a valid chimera-lab repo structure.
    
    Checks for:
    - .chimera-lab/ directory
    - .chimera-lab/config/ directory
    - .git/ directory (if require_git=True)
    
    Args:
        repo_root: Path to check
        require_git: Whether to require .git directory
    
    Returns:
        True if valid, raises AssertionError otherwise
    """
    assert repo_root.exists(), f"Repository root {repo_root} does not exist"
    
    chimera_dir = repo_root / ".chimera-lab"
    assert chimera_dir.exists(), f".chimera-lab directory missing at {repo_root}"
    
    config_dir = chimera_dir / "config"
    assert config_dir.exists(), f".chimera-lab/config directory missing at {repo_root}"
    
    if require_git:
        git_dir = repo_root / ".git"
        assert git_dir.exists(), f".git directory missing at {repo_root}"
    
    return True
