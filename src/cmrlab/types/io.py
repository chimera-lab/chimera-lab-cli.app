"""Typed JSON I/O helpers for configuration files.

Provides type-safe loading and saving of configuration files with automatic
Pydantic validation. Wraps the generic JSON utilities from utils/console
with domain-specific logic.
"""

from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from cmrlab.exceptions import ConfigError
from cmrlab.types.config import (
    OrgConfig,
    RepoConfig,
    HierarchicalRepoConfig,
    OrgWideLabels,
    OrgWideMilestones,
    OrgWideIssues,
    get_org_config_path,
    get_repo_config_path,
    get_repo_hierarchical_config_path,
    get_org_labels_path,
    get_org_milestones_path,
    get_org_issues_path,
)
from cmrlab.utils.console import load_json_file, save_json_file


def load_org_config_json(org_root: Path) -> OrgConfig:
    """Load and validate organization configuration.
    
    Args:
        org_root: Organization root path
        
    Returns:
        Validated OrgConfig instance
        
    Raises:
        ConfigError: If config file not found or validation fails
    """
    config_path = get_org_config_path(org_root)
    
    try:
        data = load_json_file(config_path, raise_on_error=True)
        return OrgConfig.model_validate(data)
    except FileNotFoundError as e:
        raise ConfigError(
            f"Organization config not found: {config_path}",
            hint="Run 'cmr org init' to create organization configuration"
        ) from e
    except ValidationError as e:
        raise ConfigError(
            f"Invalid organization config: {e}",
            hint="Check the organization config file for syntax errors"
        ) from e


def save_org_config_json(org_root: Path, config: OrgConfig) -> None:
    """Save organization configuration with validation.
    
    Args:
        org_root: Organization root path
        config: OrgConfig instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    config_path = get_org_config_path(org_root)
    
    try:
        data = config.model_dump(exclude_none=True)
        save_json_file(config_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save organization config: {e}",
            hint="Check file permissions and disk space"
        ) from e


def load_repo_config_json(repo_root: Path) -> Optional[RepoConfig]:
    """Load and validate repository configuration.
    
    Args:
        repo_root: Repository root path
        
    Returns:
        Validated RepoConfig instance or None if file doesn't exist
        
    Raises:
        ConfigError: If validation fails
    """
    config_path = get_repo_config_path(repo_root)
    
    if not config_path.exists():
        return None
    
    try:
        data = load_json_file(config_path, default={}, raise_on_error=False)
        if not data:
            return None
        return RepoConfig.model_validate(data)
    except ValidationError as e:
        raise ConfigError(
            f"Invalid repository config: {e}",
            hint="Check the repository config file for syntax errors"
        ) from e


def save_repo_config_json(repo_root: Path, config: RepoConfig) -> None:
    """Save repository configuration with validation.
    
    Args:
        repo_root: Repository root path
        config: RepoConfig instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    config_path = get_repo_config_path(repo_root)
    
    try:
        data = config.model_dump(exclude_none=True)
        save_json_file(config_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save repository config: {e}",
            hint="Check file permissions and disk space"
        ) from e


def load_hierarchical_repo_config_json(repo_root: Path) -> Optional[HierarchicalRepoConfig]:
    """Load and validate hierarchical repository configuration.
    
    Args:
        repo_root: Repository root path
        
    Returns:
        Validated HierarchicalRepoConfig instance or None if file doesn't exist
        
    Raises:
        ConfigError: If validation fails
    """
    config_path = get_repo_hierarchical_config_path(repo_root)
    
    if not config_path.exists():
        return None
    
    try:
        data = load_json_file(config_path, default={}, raise_on_error=False)
        if not data:
            return None
        return HierarchicalRepoConfig.model_validate(data)
    except ValidationError as e:
        raise ConfigError(
            f"Invalid hierarchical config: {e}",
            hint="Check the hierarchical config file for syntax errors"
        ) from e


def save_hierarchical_repo_config_json(repo_root: Path, config: HierarchicalRepoConfig) -> None:
    """Save hierarchical repository configuration with validation.
    
    Args:
        repo_root: Repository root path
        config: HierarchicalRepoConfig instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    config_path = get_repo_hierarchical_config_path(repo_root)
    
    try:
        data = config.model_dump(exclude_none=True)
        save_json_file(config_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save hierarchical config: {e}",
            hint="Check file permissions and disk space"
        ) from e


def load_org_labels_json(org_root: Path) -> Optional[OrgWideLabels]:
    """Load and validate organization-wide labels.
    
    Args:
        org_root: Organization root path
        
    Returns:
        Validated OrgWideLabels instance or None if file doesn't exist
        
    Raises:
        ConfigError: If validation fails
    """
    labels_path = get_org_labels_path(org_root)
    
    if not labels_path.exists():
        return None
    
    try:
        data = load_json_file(labels_path, default={}, raise_on_error=False)
        if not data:
            return None
        return OrgWideLabels.model_validate(data)
    except ValidationError as e:
        raise ConfigError(
            f"Invalid org labels config: {e}",
            hint="Check the org labels file for syntax errors"
        ) from e


def save_org_labels_json(org_root: Path, labels: OrgWideLabels) -> None:
    """Save organization-wide labels with validation.
    
    Args:
        org_root: Organization root path
        labels: OrgWideLabels instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    labels_path = get_org_labels_path(org_root)
    
    try:
        data = labels.model_dump(exclude_none=True)
        save_json_file(labels_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save org labels: {e}",
            hint="Check file permissions and disk space"
        ) from e


def load_org_milestones_json(org_root: Path) -> Optional[OrgWideMilestones]:
    """Load and validate organization-wide milestones.
    
    Args:
        org_root: Organization root path
        
    Returns:
        Validated OrgWideMilestones instance or None if file doesn't exist
        
    Raises:
        ConfigError: If validation fails
    """
    milestones_path = get_org_milestones_path(org_root)
    
    if not milestones_path.exists():
        return None
    
    try:
        data = load_json_file(milestones_path, default={}, raise_on_error=False)
        if not data:
            return None
        return OrgWideMilestones.model_validate(data)
    except ValidationError as e:
        raise ConfigError(
            f"Invalid org milestones config: {e}",
            hint="Check the org milestones file for syntax errors"
        ) from e


def save_org_milestones_json(org_root: Path, milestones: OrgWideMilestones) -> None:
    """Save organization-wide milestones with validation.
    
    Args:
        org_root: Organization root path
        milestones: OrgWideMilestones instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    milestones_path = get_org_milestones_path(org_root)
    
    try:
        data = milestones.model_dump(exclude_none=True)
        save_json_file(milestones_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save org milestones: {e}",
            hint="Check file permissions and disk space"
        ) from e


def load_org_issues_json(org_root: Path) -> Optional[OrgWideIssues]:
    """Load and validate organization-wide issues.
    
    Args:
        org_root: Organization root path
        
    Returns:
        Validated OrgWideIssues instance or None if file doesn't exist
        
    Raises:
        ConfigError: If validation fails
    """
    issues_path = get_org_issues_path(org_root)
    
    if not issues_path.exists():
        return None
    
    try:
        data = load_json_file(issues_path, default={}, raise_on_error=False)
        if not data:
            return None
        return OrgWideIssues.model_validate(data)
    except ValidationError as e:
        raise ConfigError(
            f"Invalid org issues config: {e}",
            hint="Check the org issues file for syntax errors"
        ) from e


def save_org_issues_json(org_root: Path, issues: OrgWideIssues) -> None:
    """Save organization-wide issues with validation.
    
    Args:
        org_root: Organization root path
        issues: OrgWideIssues instance to save
        
    Raises:
        ConfigError: If save operation fails
    """
    issues_path = get_org_issues_path(org_root)
    
    try:
        data = issues.model_dump(exclude_none=True)
        save_json_file(issues_path, data, trailing_newline=True, create_parents=True)
    except Exception as e:
        raise ConfigError(
            f"Failed to save org issues: {e}",
            hint="Check file permissions and disk space"
        ) from e
