"""Generic state collection persistence with type safety.

This module provides a centralized persistence layer for Pydantic state collections,
eliminating duplicate load/save patterns across issue, label, and milestone services.

REFACTORING (2026): This module replaces duplicate patterns in:
- services/issue_service.py:42-70 (load/save issues)
- services/label_service.py:47-62 (wrapper functions) 
- services/milestone_service.py:47-62 (wrapper functions)
- commands/repo.py:265-290 (legacy wrapper functions)

Impact: ~80 lines of duplicate persistence logic eliminated.
Benefits: Type-safe operations, atomic writes, consistent error handling,
generic TypeVar approach for any Pydantic model.

Per REFACTORING_ANALYSIS.md Area 2: State Collection Persistence Pattern
"""

from typing import Type, TypeVar, Optional
from pathlib import Path
from json import loads, JSONDecodeError
from pydantic import BaseModel, ValidationError

from cmrlab.utils.console import ensure_chimera_lab_dir
from cmrlab.exceptions import ConfigError
from cmrlab.utils.console import console

T = TypeVar('T', bound=BaseModel)

class StatePersistence:
    """Generic persistence layer for Pydantic state collections.
    
    Replaces duplicate load/save patterns in:
    - services/issue_service.py:42-70 (load_issues/save_issues)
    - services/label_service.py via commands/repo.py (load_label_collection/save_label_collection)
    - services/milestone_service.py via commands/repo.py (load_milestone_collection/save_milestone_collection)
    
    Features:
    - Type-safe loading with Pydantic validation
    - Atomic writes to prevent corruption
    - Consistent error handling
    - UTF-8 encoding by default
    - Graceful handling of missing files
    """
    
    def __init__(self, repo_path: Path):
        """Initialize persistence layer for a repository.
        
        Args:
            repo_path: Path to repository root containing .chimera-lab directory
        """
        self.repo_path = repo_path.resolve()
        self.chimera_dir = self.repo_path / ".chimera-lab"
    
    def load(
        self, 
        filename: str, 
        model_class: Type[T], 
        strict: bool = False,
        create_if_missing: bool = True
    ) -> T:
        """Load state collection from JSON file with type safety.
        
        Args:
            filename: JSON filename (e.g., 'issues.json', 'labels.json')
            model_class: Pydantic model class to validate against
            strict: If True, raise ConfigError on missing/invalid file
            create_if_missing: If True, create empty collection for missing files
            
        Returns:
            Loaded and validated state collection
            
        Raises:
            ConfigError: If strict=True and file missing or invalid
        """
        file_path = self.chimera_dir / filename
        
        # Handle missing file
        if not file_path.exists():
            if strict:
                raise ConfigError(
                    f"State file not found: {filename}",
                    hint=f"Initialize with 'cmr repo init' or create {filename} manually"
                )
            
            if create_if_missing:
                console.print(f"[dim]Creating empty {filename}[/dim]")
                return model_class()
            
            raise ConfigError(f"State file not found: {filename}")
        
        # Load and validate file
        try:
            content = file_path.read_text(encoding="utf-8")
            data = loads(content)
            return model_class.model_validate(data)
            
        except (JSONDecodeError, UnicodeDecodeError) as e:
            if strict:
                raise ConfigError(
                    f"Invalid JSON in {filename}: {e}",
                    hint="Check file format or delete to regenerate"
                )
            
            # Log warning but create empty collection
            console.print(f"[yellow]Warning:[/yellow] Invalid {filename}, creating empty collection")
            console.print(f"[dim]Error details: {e}[/dim]")
            return model_class()
            
        except ValidationError as e:
            if strict:
                raise ConfigError(
                    f"Invalid data structure in {filename}: {e}",
                    hint="File format may be outdated, consider regenerating"
                )
            
            # Log validation errors but continue
            console.print(f"[yellow]Warning:[/yellow] Data validation failed for {filename}")
            console.print(f"[dim]Validation errors: {e}[/dim]")
            return model_class()
    
    def save(self, filename: str, collection: BaseModel) -> None:
        """Save state collection to JSON file with atomic write.
        
        Args:
            filename: JSON filename to save to
            collection: Pydantic model instance to persist
            
        Raises:
            ConfigError: If unable to create directory or write file
        """
        try:
            # Ensure .chimera-lab directory exists
            ensure_chimera_lab_dir(self.repo_path)
            
            file_path = self.chimera_dir / filename
            temp_path = file_path.with_suffix('.tmp')
            
            # Update timestamps if collection supports it
            if hasattr(collection, 'touch'):
                collection.touch()
            
            # Atomic write: write to temp file then rename
            temp_path.write_text(
                collection.model_dump_json(indent=2, exclude_none=False),
                encoding="utf-8"
            )
            
            # Atomic replacement
            temp_path.replace(file_path)
            
            console.print(f"[dim]Saved {filename}[/dim]")
            
        except OSError as e:
            raise ConfigError(
                f"Failed to save {filename}: {e}",
                hint="Check file permissions and disk space"
            )
    
    def exists(self, filename: str) -> bool:
        """Check if state file exists.
        
        Args:
            filename: JSON filename to check
            
        Returns:
            True if file exists and is readable
        """
        file_path = self.chimera_dir / filename
        return file_path.exists() and file_path.is_file()
    
    def backup(self, filename: str) -> Optional[Path]:
        """Create backup of state file.
        
        Args:
            filename: JSON filename to backup
            
        Returns:
            Path to backup file or None if source doesn't exist
        """
        file_path = self.chimera_dir / filename
        
        if not file_path.exists():
            return None
        
        backup_path = file_path.with_suffix('.bak')
        backup_path.write_bytes(file_path.read_bytes())
        
        console.print(f"[dim]Backed up {filename} to {backup_path.name}[/dim]")
        return backup_path
    
    def get_file_path(self, filename: str) -> Path:
        """Get full path to state file.
        
        Args:
            filename: JSON filename
            
        Returns:
            Full path to file (may not exist)
        """
        return self.chimera_dir / filename
