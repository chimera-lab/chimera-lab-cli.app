"""Centralized metadata operations for chimera-lab repositories.

This module consolidates repository metadata loading, saving, and manipulation
functions to eliminate duplication across services and commands.

REFACTORING (2026): This module replaces duplicate implementations:
- utils/console.py:137 (strict behavior with typer.Exit)
- services/org_service.py:132 (permissive returning None)  
- services/repository_service.py:151 (delegates to console.py)

Impact: 3 duplicate implementations → 1 unified function with strict parameter.
Benefits: Consistent metadata handling, proper error handling modes, 
template extraction centralized.

Per REFACTORING_ANALYSIS.md Area 3: Metadata Loading Duplication
"""

import json
from typing import Optional, Dict, Any
from pathlib import Path

from cmrlab.core.exceptions import ConfigError


def _ensure_chimera_lab_dir(repo_path: Path) -> None:
    """Ensure .chimera-lab directory exists."""
    chimera_dir = repo_path / ".chimera-lab"
    chimera_dir.mkdir(exist_ok=True)

def load_repo_metadata(
    repo_path: Path, 
    strict: bool = False,
    filename: str = "meta.json"
) -> Optional[Dict[str, Any]]:
    """Load repository metadata from .chimera-lab directory.
    
    Replaces duplicate implementations in:
    - utils/console.py:137 - raises typer.Exit(1) on error (strict behavior)
    - services/org_service.py:132 - returns None on error (permissive behavior) 
    - services/repository_service.py:151 - delegates to console.py version
    
    Args:
        repo_path: Path to repository root
        strict: If True, raise ConfigError on missing/invalid file
        filename: Metadata filename (default: meta.json)
        
    Returns:
        Metadata dictionary or None if not found (when strict=False)
        
    Raises:
        ConfigError: When strict=True and file missing or invalid
        
    Examples:
        # Command usage (strict - raise on error):
        metadata = load_repo_metadata(repo_path, strict=True)
        
        # Service usage (permissive - return None on error):
        metadata = load_repo_metadata(repo_path, strict=False)
    """
    meta_file = repo_path / ".chimera-lab" / filename
    
    if not meta_file.exists():
        if strict:
            raise ConfigError(
                f"No .chimera-lab/{filename} found in {repo_path}",
                hint="Initialize with 'cmr repo init' or create manually"
            )
        return None
    
    try:
        content = meta_file.read_text(encoding="utf-8")
        return json.loads(content)
        
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        if strict:
            raise ConfigError(
                f"Invalid JSON in .chimera-lab/{filename}: {e}",
                hint="Check file format or delete to regenerate"
            )
        
        # Log warning for non-strict mode
        console.print(f"[yellow]Warning:[/yellow] Invalid {filename} in {repo_path}")
        console.print(f"[dim]Error: {e}[/dim]")
        return None
    
    except Exception as e:
        if strict:
            raise ConfigError(f"Failed to read .chimera-lab/{filename}: {e}")
        
        console.print(f"[yellow]Warning:[/yellow] Could not read {filename}: {e}")
        return None

def save_repo_metadata(
    repo_path: Path, 
    metadata: Dict[str, Any],
    filename: str = "meta.json"
) -> None:
    """Save repository metadata to .chimera-lab directory.
    
    Args:
        repo_path: Path to repository root
        metadata: Metadata dictionary to save
        filename: Metadata filename (default: meta.json)
        
    Raises:
        ConfigError: If unable to create directory or write file
    """
    try:
        # Ensure .chimera-lab directory exists
        _ensure_chimera_lab_dir(repo_path)
        
        meta_file = repo_path / ".chimera-lab" / filename
        
        # Write with proper formatting
        meta_file.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        
        # Note: console print removed to avoid circular import
        # The calling function should handle user feedback
        
    except OSError as e:
        raise ConfigError(
            f"Failed to save .chimera-lab/{filename}: {e}",
            hint="Check file permissions and disk space"
        )

def get_template_from_metadata(repo_path: Path) -> Optional[str]:
    """Extract template name from repository metadata.
    
    Replaces pattern in utils/console.py:186 (get_template_from_metadata)
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Template name or None if not found
    """
    metadata = load_repo_metadata(repo_path, strict=False)
    if not metadata:
        return None
    
    # Check for template in repo.template first (standard location)
    if "repo" in metadata and "template" in metadata["repo"]:
        return metadata["repo"]["template"]
    
    # Fallback to top-level template field
    return metadata.get("template")

def get_repo_config_from_metadata(repo_path: Path) -> Dict[str, Any]:
    """Get repository configuration from metadata with defaults.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Configuration dictionary with default values
    """
    metadata = load_repo_metadata(repo_path, strict=False) or {}
    
    # Extract configuration with sensible defaults
    return {
        "repo": metadata.get("repo", repo_path.name),
        "org": metadata.get("org", "chimera-lab"),
        "template": metadata.get("template"),
        "version": metadata.get("version", "1.0.0"),
        "is_template": metadata.get("is_template", False),
        "is_planned": metadata.get("is_planned", False),
        "description": metadata.get("description", ""),
        "tags": metadata.get("tags", []),
        "authors": metadata.get("authors", []),
    }

def update_metadata_field(
    repo_path: Path,
    field: str, 
    value: Any,
    create_if_missing: bool = True
) -> None:
    """Update a single field in repository metadata.
    
    Args:
        repo_path: Path to repository root
        field: Field name to update
        value: New field value
        create_if_missing: Create metadata file if it doesn't exist
        
    Raises:
        ConfigError: If metadata file missing and create_if_missing=False
    """
    metadata = load_repo_metadata(repo_path, strict=False)
    
    if metadata is None:
        if not create_if_missing:
            raise ConfigError(f"No metadata file found in {repo_path}")
        
        # Create minimal metadata
        metadata = get_repo_config_from_metadata(repo_path)
    
    # Update field
    metadata[field] = value
    
    # Save back to file
    save_repo_metadata(repo_path, metadata)
    
    console.print(f"[dim]Updated {field} in metadata[/dim]")

def ensure_metadata_structure(repo_path: Path) -> Dict[str, Any]:
    """Ensure metadata file exists with proper structure.
    
    Creates metadata file with defaults if missing, or validates existing structure.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Metadata dictionary with guaranteed structure
    """
    metadata = load_repo_metadata(repo_path, strict=False)
    
    if metadata is None:
        # Create new metadata with defaults
        metadata = {
            "repo": repo_path.name,
            "org": "chimera-lab", 
            "template": None,
            "version": "1.0.0",
            "is_template": repo_path.name.endswith(".template"),
            "is_planned": False,
            "description": "",
            "tags": [],
            "authors": [],
            "created": None,
            "updated": None,
        }
        
        save_repo_metadata(repo_path, metadata)
        console.print("[dim]Created metadata file with defaults[/dim]")
    
    else:
        # Ensure required fields exist
        defaults = {
            "repo": repo_path.name,
            "org": "chimera-lab",
            "version": "1.0.0", 
            "is_template": False,
            "is_planned": False,
            "tags": [],
            "authors": [],
        }
        
        updated = False
        for key, default_value in defaults.items():
            if key not in metadata:
                metadata[key] = default_value
                updated = True
        
        if updated:
            save_repo_metadata(repo_path, metadata)
            console.print("[dim]Updated metadata with missing fields[/dim]")
    
    return metadata
