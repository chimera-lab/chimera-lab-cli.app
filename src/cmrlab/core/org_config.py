"""Organization-level configuration helpers.

Provides a typed wrapper around `.chimera-lab/config/org.json` to ensure
creation, validation, and updates with sensible defaults.

This module provides backward compatibility with the original org_config
implementation while delegating to the new config architecture.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from cmrlab.core.path_resolver import PathResolver, Walker
from cmrlab.utils.console import console, print_error

# Import new config models
from cmrlab.types.config import (
    OrgConfig,
    OrgDefaults,
    RepoInitDefaults,
    DocsDefaults,
    get_org_config_path,
)

# Re-export for backward compatibility
__all__ = [
    "OrgConfig",
    "OrgDefaults",
    "RepoInitDefaults",
    "DocsFixDefaults",
    "get_config_path",
    "load_org_config",
    "save_org_config",
    "ensure_org_config",
]

# Alias for backward compatibility
DocsFixDefaults = DocsDefaults



CONFIG_FILENAME = "org.json"
CONFIG_DIR = Path(".chimera-lab") / "config"


def _derive_org_name(org_root: Path) -> str:
    """Derive org name from folder (strip `.org` suffix when present)."""
    name = org_root.name
    return name[:-4] if name.endswith(".org") else name


def _resolve_org_root(explicit_root: Optional[Path] = None) -> Path:
    """Resolve organization root using Walker or explicit path."""
    if explicit_root:
        return explicit_root

    org_path = Walker.get_org_path()
    if not org_path:
        print_error(
            "Unable to locate organization path. "
            "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
        )
    return Path(org_path)


def get_config_path(org_root: Optional[Path] = None) -> Path:
    """Return the org.json path for the given org root (or detected root).
    
    Backward compatibility wrapper for get_org_config_path.
    """
    root = _resolve_org_root(org_root)
    return get_org_config_path(root)


def _default_config(
    org_root: Path,
    org_name: Optional[str] = None,
    github_org: Optional[str] = None,
    slogan: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_url: Optional[str] = None,
) -> OrgConfig:
    """Build a default OrgConfig object."""
    derived_name = org_name or _derive_org_name(org_root)
    gh_org = github_org or derived_name
    return OrgConfig(
        org_name=derived_name,
        github_org=gh_org,
        slogan=slogan,
        contact_email=contact_email,
        contact_url=contact_url,
        defaults=OrgDefaults(
            repo_init=RepoInitDefaults(),
            docs=DocsDefaults(),
        ),
    )


def load_org_config(create: bool = True, org_root: Optional[Path] = None) -> OrgConfig:
    """Load org.json, optionally creating it with defaults if missing.

    Args:
        create: Create file with defaults when missing.
        org_root: Optional organization root override.
    """
    root = _resolve_org_root(org_root)
    config_path = get_org_config_path(root)

    if not config_path.exists():
        if not create:
            print_error(f"Org config not found at {config_path}")
        config = _default_config(root)
        save_org_config(config, root)
        console.print(f"[green]:check_mark:[/green] Created {config_path.relative_to(root)}")
        return config

    try:
        raw = config_path.read_text()
        config = OrgConfig.model_validate_json(raw)
    except Exception as exc:  # noqa: BLE001
        print_error(f"Invalid org config JSON: {exc}")
        raise

    # Fill missing critical fields from path-derived defaults
    updated = False
    derived_name = _derive_org_name(root)

    if not config.org_name:
        config.org_name = derived_name
        updated = True

    if not config.github_org:
        config.github_org = config.org_name
        updated = True

    if updated:
        save_org_config(config, org_root=root)

    return config


def save_org_config(config: OrgConfig, org_root: Optional[Path] = None) -> None:
    """Persist org.json to disk, updating timestamp."""
    root = _resolve_org_root(org_root)
    config_path = get_org_config_path(root)
    
    # Ensure directory exists
    config_path.parent.mkdir(parents=True, exist_ok=True)

    # Touch to update timestamp (using new BaseConfig method)
    config.touch()
    
    # Save to JSON
    config_path.write_text(config.model_dump_json(indent=2, by_alias=True))
    console.print(f"[green]:check_mark:[/green] Saved {config_path.relative_to(root)}")


def ensure_org_config(
    org_name: Optional[str] = None,
    github_org: Optional[str] = None,
    template_root: Optional[str] = None,
    org_root: Optional[Path] = None,
    slogan: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_url: Optional[str] = None,
) -> OrgConfig:
    """Load org config, creating it if missing, and apply optional updates."""
    config = load_org_config(create=True, org_root=org_root)

    updated = False

    def _set_opt(field: str, value: Optional[str]) -> bool:
        if value is None:
            return False
        setattr(config, field, value)
        return True

    if org_name and config.org_name != org_name:
        config.org_name = org_name
        updated = True

    if github_org and config.github_org != github_org:
        config.github_org = github_org
        updated = True

    # If org_name was not supplied but is empty, derive from path
    if not config.org_name:
        config.org_name = _derive_org_name(_resolve_org_root(org_root))
        updated = True

    # If github_org still empty, mirror org_name
    if not config.github_org:
        config.github_org = config.org_name
        updated = True

    if template_root and config.template_root != template_root:
        config.template_root = template_root
        updated = True

    updated |= _set_opt("slogan", slogan)
    updated |= _set_opt("contact_email", contact_email)
    updated |= _set_opt("contact_url", contact_url)

    if updated:
        save_org_config(config, org_root=org_root)

    return config
