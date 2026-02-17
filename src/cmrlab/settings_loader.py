"""Settings loader for consolidated settings.json.

Provides functions to load the unified settings.json format with support for:
- label_groups: Organization-wide label group definitions
- milestone_groups: Organization-wide milestone group definitions
- issue_groups: Organization-wide issue template definitions
- repo_config: Repository references to org groups and repo-specific items
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from cmrlab.types.config import (
    HierarchicalRepoConfig,
    RepoOrgReferences,
    RepoSpecificItems,
)
from cmrlab.utils.console import load_json_file, save_json_file


def _has_org_definitions(chimera_lab_dir: Path) -> bool:
    """Check if meta.json exists with org-level group definitions.
    
    Checks for .chimera-lab/meta.json with a 'groups' section containing
    labels, milestones, or issues definitions.
    
    Args:
        chimera_lab_dir: Path to .chimera-lab directory
        
    Returns:
        True if meta.json has org definitions, False otherwise
    """
    meta_file = chimera_lab_dir / "meta.json"
    if not meta_file.exists():
        return False
    
    try:
        data = load_json_file(meta_file, raise_on_error=True)
        groups = data.get("groups", {})
        # Check if any group type has definitions
        return bool(
            groups.get("labels") or 
            groups.get("milestones") or 
            groups.get("issues")
        )
    except Exception:
        return False


class SettingsMetadata(BaseModel):
    """Metadata section of consolidated settings.json."""
    
    model_config = ConfigDict(extra="ignore")
    
    version: int = Field(default=2)
    updated_at: Optional[str] = None
    repo_name: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    overrides: Dict[str, Any] = Field(default_factory=dict)


class ConsolidatedSettings(BaseModel):
    """Unified settings.json schema (repo-level references only).
    
    Consolidates:
    - metadata: Version, timestamps, repo info
    - repo_config: Repository configuration (org refs + repo-specific items)
    - custom_variables: Custom variables for templates
    - skip_files: Files to skip in operations

    Note:
        Issue/label/milestone **definitions** live in org-level meta.json
        (e.g., .chimera-lab/meta.json:groups). Repo settings only reference
        group names instead of duplicating data.
    """
    
    model_config = ConfigDict(extra="ignore")
    
    metadata: Optional[SettingsMetadata] = Field(default_factory=SettingsMetadata)
    repo_config: Dict[str, Dict[str, Any]] = Field(
        default_factory=lambda: {
            "labels": {"org": [], "repo": []},
            "milestones": {"org": [], "repo": []},
            "issues": {"org": [], "repo": []},
        }
    )
    custom_variables: Dict[str, Any] = Field(default_factory=dict)
    skip_files: List[str] = Field(default_factory=list)
    
    @classmethod
    def from_file(cls, path: Path) -> "ConsolidatedSettings":
        """Load consolidated settings from file.
        
        Args:
            path: Path to settings.json
            
        Returns:
            ConsolidatedSettings instance
            
        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        if not path.exists():
            raise FileNotFoundError(f"Settings file not found: {path}")
        
        data = load_json_file(path, raise_on_error=True)
        return cls.model_validate(data)
    
    def to_file(self, path: Path) -> None:
        """Save consolidated settings to file.
        
        Args:
            path: Path to save settings.json
        """
        data = self.model_dump(mode="json", exclude_none=True)
        save_json_file(path, data, trailing_newline=True, create_parents=True)


class SettingsLoader:
    """Unified loader for settings using consolidated format only."""
    
    # Settings file path
    SETTINGS_FILE = Path(".chimera-lab") / "settings.json"

    @staticmethod
    def resolve_org_root(start_path: Path) -> Path:
        """Resolve organization root.

        Priority:
        1) CHIMERA_LAB_CLI_ORG_PATH env var (if exists)
        2) Farthest ancestor containing .chimera-lab with org definitions
        3) Starting repo path (fallback)
        """
        env_path = os.getenv("CHIMERA_LAB_CLI_ORG_PATH")
        if env_path:
            p = Path(env_path).expanduser().resolve()
            if p.exists():
                return p

        current = Path(start_path).resolve()
        found: Optional[Path] = None
        for parent in [current] + list(current.parents):
            chimera_lab_dir = parent / ".chimera-lab"
            if not chimera_lab_dir.exists():
                continue
            if _has_org_definitions(chimera_lab_dir):
                found = parent
        return found or current
    
    @staticmethod
    def load_settings(repo_path: Path, org_path: Optional[Path] = None) -> ConsolidatedSettings:
        """Load settings from consolidated format only.
        
        Args:
            repo_path: Repository path
            org_path: Optional organization path override
            
        Returns:
            ConsolidatedSettings with loaded data
            
        Raises:
            FileNotFoundError: If settings.json does not exist
            ValueError: If settings.json format is invalid
        """
        settings_file = repo_path / SettingsLoader.SETTINGS_FILE
        
        if not settings_file.exists():
            raise FileNotFoundError(f"Settings file not found: {settings_file}")
        
        return ConsolidatedSettings.from_file(settings_file)
    

    
    @staticmethod
    def to_hierarchical_repo_config(
        settings: ConsolidatedSettings,
    ) -> HierarchicalRepoConfig:
        """Convert ConsolidatedSettings repo_config to HierarchicalRepoConfig.
        
        Args:
            settings: ConsolidatedSettings instance
            
        Returns:
            HierarchicalRepoConfig instance
        """
        repo_config_dict = settings.repo_config or {
            "labels": {"org": [], "repo": []},
            "milestones": {"org": [], "repo": []},
            "issues": {"org": [], "repo": []},
        }
        
        org = RepoOrgReferences(
            labels=repo_config_dict.get("labels", {}).get("org", []),
            milestones=repo_config_dict.get("milestones", {}).get("org", []),
            issues=repo_config_dict.get("issues", {}).get("org", []),
        )
        
        repo = RepoSpecificItems(
            labels=repo_config_dict.get("labels", {}).get("repo", []),
            milestones=repo_config_dict.get("milestones", {}).get("repo", []),
            issues=repo_config_dict.get("issues", {}).get("repo", []),
        )
        
        return HierarchicalRepoConfig(org=org, repo=repo)
