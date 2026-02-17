"""Settings service for strict loading and validation.

This service provides typed loading of settings.json with detection
and cleanup of extra/unused fields.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from cmrlab.types.settings import SettingsModel
from cmrlab.utils.console import console


class SettingsService:
    """Service for loading and managing repository settings.
    
    Provides:
    - Strict Pydantic validation
    - Detection of extra/unused fields
    - User warnings for configuration cleanup
    - Automatic removal of extra fields (with user consent)
    """
    
    @staticmethod
    def load_settings_raw(repo_path: Path) -> Dict[str, Any]:
        """Load raw settings.json data without validation.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            Raw settings dict (empty dict if not found/invalid)
        """
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        if not settings_file.exists():
            return {}
            
        try:
            return json.loads(settings_file.read_text())
        except (json.JSONDecodeError, Exception):
            return {}
    
    @staticmethod
    def load_settings_strict(
        repo_path: Path,
        warn_extras: bool = True,
        clean_extras: bool = False
    ) -> SettingsModel:
        """Load settings with strict typing and extra field detection.
        
        Args:
            repo_path: Repository root path
            warn_extras: Show warnings for extra fields
            clean_extras: Remove extra fields from file
            
        Returns:
            Validated SettingsModel instance
        """
        raw_data = SettingsService.load_settings_raw(repo_path)
        if not raw_data:
            return SettingsModel()
        
        # Load with extra field detection
        settings, extra_keys = SettingsModel.load_and_clean(raw_data)
        
        if extra_keys and warn_extras:
            settings_file = repo_path / ".chimera-lab" / "settings.json"
            console.print(
                f"[yellow]Warning:[/yellow] Found extra fields in {settings_file}:\n"
                f"  {', '.join(extra_keys)}"
            )
            console.print(
                "[dim]These fields are not used by the CLI and can be removed.[/dim]"
            )
            
            if clean_extras:
                SettingsService._clean_settings_file(repo_path, settings)
                console.print("[green]✓[/green] Removed extra fields from settings.json")
        
        return settings
    
    @staticmethod
    def _clean_settings_file(repo_path: Path, clean_settings: SettingsModel) -> None:
        """Write clean settings.json with only valid fields.
        
        Args:
            repo_path: Repository root path
            clean_settings: Validated settings model
        """
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        clean_data = clean_settings.model_dump(exclude_none=True, exclude_defaults=True)
        
        if clean_data:
            # Only write if there's actual data
            with settings_file.open("w") as f:
                json.dump(clean_data, f, indent=2)
                f.write("\n")
        else:
            # Remove empty settings file
            if settings_file.exists():
                settings_file.unlink()
    
    @staticmethod
    def save_settings(repo_path: Path, settings: SettingsModel) -> None:
        """Save settings.json to repository.
        
        Args:
            repo_path: Repository root path
            settings: SettingsModel instance to save
        """
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Use to_dict_smart() if available, otherwise model_dump
        if hasattr(settings, 'to_dict_smart'):
            data = settings.to_dict_smart()
        else:
            data = settings.model_dump(exclude_none=True, exclude_defaults=True)
        
        with settings_file.open("w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    
    @staticmethod
    def get_custom_variables(repo_path: Path) -> Dict[str, Any]:
        """Get custom variables with strict loading.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            Custom variables dict
        """
        settings = SettingsService.load_settings_strict(repo_path, warn_extras=False)
        return settings.custom_variables
    
    @staticmethod
    def get_skip_files(repo_path: Path) -> List[str]:
        """Get skip files list with strict loading.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            Skip files list
        """
        settings = SettingsService.load_settings_strict(repo_path, warn_extras=False)
        return settings.skip_files
    
    @staticmethod 
    def get_patterns_config(repo_path: Path) -> Dict[str, Any]:
        """Get patterns configuration with strict loading.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            Patterns dict compatible with existing code
        """
        settings = SettingsService.load_settings_strict(repo_path, warn_extras=False)
        return settings.patterns.model_dump()
    
    @staticmethod
    def create_repo_config(
        repo_path: Path,
        repo_name: str,
        github_repo: Optional[str] = None,
        description: Optional[str] = None,
        version: str = "1.0.0",
        force: bool = False
    ) -> SettingsModel:
        """Create repository configuration (settings.json).
        
        Args:
            repo_path: Repository root path
            repo_name: Repository name
            github_repo: GitHub repository identifier (owner/repo)
            description: Repository description
            version: Schema version (semver format)
            force: Overwrite existing config if True
            
        Returns:
            Created SettingsModel instance
            
        Raises:
            FileExistsError: If config exists and force=False
        """
        from datetime import datetime, timezone
        
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        
        if settings_file.exists() and not force:
            raise FileExistsError(f"Configuration already exists at {settings_file}")
        
        settings = SettingsModel(
            version=version,
            updated_at=datetime.now(timezone.utc).isoformat(),
            repo_name=repo_name,
            github_repo=github_repo,
            description=description,
        )
        
        SettingsService.save_settings(repo_path, settings)
        return settings
    
    @staticmethod
    def update_repo_config(
        repo_path: Path,
        **kwargs
    ) -> SettingsModel:
        """Update repository configuration fields.
        
        Args:
            repo_path: Repository root path
            **kwargs: Fields to update (repo_name, github_repo, description, etc.)
            
        Returns:
            Updated SettingsModel instance
        """
        from datetime import datetime, timezone
        
        settings = SettingsService.load_settings_strict(repo_path, warn_extras=False)
        
        # Update provided fields
        for key, value in kwargs.items():
            if hasattr(settings, key):
                setattr(settings, key, value)
        
        # Update timestamp
        settings.updated_at = datetime.now(timezone.utc).isoformat()
        
        SettingsService.save_settings(repo_path, settings)
        return settings
    
    @staticmethod
    def get_repo_identity(repo_path: Path) -> Dict[str, Any]:
        """Get repository identity fields.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            Dict with repo_name, github_repo, description, version, updated_at
        """
        settings = SettingsService.load_settings_strict(repo_path, warn_extras=False)
        return {
            "repo_name": settings.repo_name,
            "github_repo": settings.github_repo,
            "description": settings.description,
            "version": settings.version,
            "updated_at": settings.updated_at,
            "template": settings.template,
            "tags": settings.tags,
        }
    
    @staticmethod
    def config_exists(repo_path: Path) -> bool:
        """Check if repository configuration exists.
        
        Args:
            repo_path: Repository root path
            
        Returns:
            True if settings.json exists
        """
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        return settings_file.exists()
