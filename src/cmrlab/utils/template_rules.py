"""Utilities for template validation rules integration.

Provides functions to add validation rules to template manifests and
repository metadata files.
"""

import json
from pathlib import Path
from typing import Dict, Optional

from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.template_rules import ValidationRules


def add_validation_to_meta(
    repo_path: Path,
    validation_rules: Optional[ValidationRules] = None,
    dry_run: bool = False,
) -> bool:
    """Add or update validation rules section in .chimera-lab/meta.json.
    
    Args:
        repo_path: Path to repository
        validation_rules: ValidationRules to add (None = detect from template)
        dry_run: If True, don't write changes
        
    Returns:
        True if changes were made or would be made, False otherwise
    """
    meta_path = repo_path / ".chimera-lab" / "meta.json"
    
    if not meta_path.exists():
        return False
    
    # Load current meta.json
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception:
        return False
    
    # Get validation rules to add
    if validation_rules is None:
        config = TemplateConfig(repo_path)
        validation_rules = config.validation_rules
    
    # Check if validation section exists and is current
    current_validation = meta.get("validation")
    new_validation = validation_rules.to_dict()
    
    if current_validation == new_validation:
        return False  # No changes needed
    
    # Update meta.json
    meta["validation"] = new_validation
    
    # Write back if not dry-run
    if not dry_run:
        meta_path.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8"
        )
    
    return True


def get_validation_from_meta(repo_path: Path) -> Optional[Dict]:
    """Get validation rules from .chimera-lab/meta.json if present.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        Validation rules dict from meta.json, or None if not present
    """
    meta_path = repo_path / ".chimera-lab" / "meta.json"
    
    if not meta_path.exists():
        return None
    
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return meta.get("validation")
    except Exception:
        return None


def apply_validation_to_all_repos(
    org_path: Path,
    pattern: str = "**",
    dry_run: bool = False,
) -> Dict[str, bool]:
    """Apply validation rules to all repositories in organization.
    
    Args:
        org_path: Organization root path
        pattern: Glob pattern for repository selection
        dry_run: If True, don't write changes
        
    Returns:
        Dictionary mapping repo names to whether changes were made
    """
    from cmrlab.core.path_resolver import PathResolver
    
    path_resolver = PathResolver(org_path)
    repos = path_resolver.discover_repositories()
    
    results = {}
    for repo_name, repo_path in repos.items():
        changed = add_validation_to_meta(repo_path, dry_run=dry_run)
        results[repo_name] = changed
    
    return results
