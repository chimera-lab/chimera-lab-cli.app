"""Configuration management service.

Provides business logic for loading, saving, and validating organization
and repository configurations. Uses typed Pydantic models.
"""

import json
from pathlib import Path
from typing import Optional

from cmrlab.types.config import (
    OrgConfig,
    RepoConfig,
    EffectiveConfig,
    get_org_config_path,
    get_repo_config_path,
)


class ConfigLoadError(Exception):
    """Error loading configuration file."""


class ConfigSaveError(Exception):
    """Error saving configuration file."""


class ConfigValidationError(Exception):
    """Error validating configuration."""


class ConfigService:
    """Service layer for configuration management."""
    
    def find_org_root(self, start_path: Optional[Path] = None) -> Optional[Path]:
        """Find organization root by looking for .chimera-lab/ directory.
        
        Searches upward from start path (or current directory).
        Organization is identified by having .chimera-lab/settings.json or meta.json.
        
        Args:
            start_path: Starting path for search (defaults to cwd)
            
        Returns:
            Organization root path or None if not found
        """
        current = start_path or Path.cwd()
        
        for parent in [current] + list(current.parents):
            chimera_lab_dir = parent / ".chimera-lab"
            if chimera_lab_dir.exists() and chimera_lab_dir.is_dir():
                # Check if it has settings.json or meta.json (org level)
                settings_file = chimera_lab_dir / "settings.json"
                meta_file = chimera_lab_dir / "meta.json"
                if settings_file.exists() or meta_file.exists():
                    return parent
        
        return None
    
    def find_repo_root(self, start_path: Optional[Path] = None) -> Optional[Path]:
        """Find repository root by looking for .git/ directory.
        
        Args:
            start_path: Starting path for search (defaults to cwd)
            
        Returns:
            Repository root path or None if not found
        """
        current = start_path or Path.cwd()
        
        for parent in [current] + list(current.parents):
            git_dir = parent / ".git"
            if git_dir.exists():
                return parent
        
        return None
    
    def load_org_config(self, org_root: Path) -> OrgConfig:
        """Load organization configuration.
        
        Args:
            org_root: Organization root path
            
        Returns:
            OrgConfig instance
            
        Raises:
            ConfigLoadError: If config cannot be loaded
        """
        config_path = get_org_config_path(org_root)
        
        if not config_path.exists():
            raise ConfigLoadError(f"Organization config not found at {config_path}")
        
        try:
            data = json.loads(config_path.read_text())
            return OrgConfig.model_validate(data)
        except json.JSONDecodeError as e:
            raise ConfigLoadError(f"Invalid JSON in {config_path}: {e}")
        except Exception as e:
            raise ConfigLoadError(f"Error loading org config from {config_path}: {e}")
    
    def save_org_config(self, org_root: Path, config: OrgConfig) -> Path:
        """Save organization configuration.
        
        Args:
            org_root: Organization root path
            config: OrgConfig instance
            
        Returns:
            Path to saved config file
            
        Raises:
            ConfigSaveError: If config cannot be saved
        """
        config_path = get_org_config_path(org_root)
        
        try:
            # Create directory if needed
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Update timestamp
            config.touch()
            
            # Save JSON with pretty formatting
            data = config.model_dump(mode="json", exclude_none=True)
            config_path.write_text(json.dumps(data, indent=2) + "\n")
            
            return config_path
        except Exception as e:
            raise ConfigSaveError(f"Error saving org config to {config_path}: {e}")
    
    def load_repo_config(self, repo_root: Path) -> RepoConfig:
        """Load repository configuration.
        
        Args:
            repo_root: Repository root path
            
        Returns:
            RepoConfig instance
            
        Raises:
            ConfigLoadError: If config cannot be loaded
        """
        config_path = get_repo_config_path(repo_root)
        
        if not config_path.exists():
            raise ConfigLoadError(f"Repository config not found at {config_path}")
        
        try:
            data = json.loads(config_path.read_text())
            return RepoConfig.model_validate(data)
        except json.JSONDecodeError as e:
            raise ConfigLoadError(f"Invalid JSON in {config_path}: {e}")
        except Exception as e:
            raise ConfigLoadError(f"Error loading repo config from {config_path}: {e}")
    
    def save_repo_config(self, repo_root: Path, config: RepoConfig) -> Path:
        """Save repository configuration.
        
        Args:
            repo_root: Repository root path
            config: RepoConfig instance
            
        Returns:
            Path to saved config file
            
        Raises:
            ConfigSaveError: If config cannot be saved
        """
        config_path = get_repo_config_path(repo_root)
        
        try:
            # Create directory if needed
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Update timestamp
            config.touch()
            
            # Save JSON with pretty formatting
            data = config.model_dump(mode="json", exclude_none=True)
            config_path.write_text(json.dumps(data, indent=2) + "\n")
            
            return config_path
        except Exception as e:
            raise ConfigSaveError(f"Error saving repo config to {config_path}: {e}")
    
    def validate_org_config(self, config: OrgConfig) -> None:
        """Validate organization configuration.
        
        Args:
            config: OrgConfig instance to validate
            
        Raises:
            ConfigValidationError: If validation fails
        """
        # Pydantic already validates on model creation, but we can add
        # additional business logic validation here if needed
        if not config.org_name:
            raise ConfigValidationError("Organization name is required")
        
        if not config.github_org:
            raise ConfigValidationError("GitHub organization is required")
    
    def validate_repo_config(self, config: RepoConfig) -> None:
        """Validate repository configuration.
        
        Args:
            config: RepoConfig instance to validate
            
        Raises:
            ConfigValidationError: If validation fails
        """
        # Pydantic already validates on model creation, but we can add
        # additional business logic validation here if needed
        if not config.repo_name:
            raise ConfigValidationError("Repository name is required")
    
    def get_effective_config(
        self,
        org_root: Optional[Path] = None,
        repo_root: Optional[Path] = None
    ) -> EffectiveConfig:
        """Get effective configuration by merging org and repo configs.
        
        Args:
            org_root: Organization root path (auto-detected if None)
            repo_root: Repository root path (auto-detected if None)
            
        Returns:
            EffectiveConfig with merged settings
            
        Raises:
            ConfigLoadError: If configs cannot be loaded
        """
        if org_root is None:
            org_root = self.find_org_root()
        
        if repo_root is None:
            repo_root = self.find_repo_root()
        
        # Load org config
        org_config = None
        if org_root:
            try:
                org_config = self.load_org_config(org_root)
            except ConfigLoadError:
                pass
        
        # Load repo config
        repo_config = None
        if repo_root:
            try:
                repo_config = self.load_repo_config(repo_root)
            except ConfigLoadError:
                pass
        
        # Create effective config
        return EffectiveConfig.from_configs(org_config, repo_config)
