"""Pattern loading utilities for chimera-lab CLI.

This module provides functions to load configurable file patterns from settings.json
with fallback to hardcoded defaults.
"""

from pathlib import Path
from typing import List, Dict, Any
import json


# Default patterns - fallbacks when not configured in settings.json
DEFAULT_PATTERNS = {
    "doc_patterns": [
        "*.md",
        "docs/*.md",
        "CHANGELOG.md",
        "README.md",
        "LICENSE",
        "CODE_OF_CONDUCT.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
    ],
    "github_patterns": [
        ".github/**/*",
    ],
    "agent_patterns": [
        "**/*.agent.md"
    ],
    "prompt_patterns": [
        "**/*.prompt.md"
    ],
    "knowledge_patterns": [
        "**/*.knowledge.md"
    ],
    "skill_patterns": [
        ".github/skills/*/*.md",
        ".chimera-lab/skills/*/*.md"
    ],
    "docs_default_pattern": "**/*.md"
}


def load_patterns_from_settings(repo_path: Path) -> Dict[str, Any]:
    """Load patterns configuration from .chimera-lab/settings.json.

    Args:
        repo_path: Path to repository root

    Returns:
        Dict with patterns configuration, using defaults for missing keys
    """
    from cmrlab.services.settings_service import SettingsService

    try:
        # Use strict settings loading with patterns support
        return SettingsService.get_patterns_config(repo_path)
    except Exception:
        # Fallback to defaults on any error
        return DEFAULT_PATTERNS


def get_doc_patterns(repo_path: Path, include_github: bool = False) -> List[str]:
    """Get documentation file patterns for docs commands.

    Args:
        repo_path: Path to repository root
        include_github: Include .github patterns in results

    Returns:
        List of glob patterns for documentation files
    """
    patterns_config = load_patterns_from_settings(repo_path)
    doc_patterns = patterns_config["doc_patterns"].copy()

    if include_github:
        doc_patterns.extend(patterns_config["github_patterns"])

    return doc_patterns


def get_agent_patterns(repo_path: Path) -> List[str]:
    """Get agent file patterns for agents commands.

    Args:
        repo_path: Path to repository root

    Returns:
        List of glob patterns for agent files
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["agent_patterns"]


def get_prompt_patterns(repo_path: Path) -> List[str]:
    """Get prompt file patterns for prompts commands.

    Args:
        repo_path: Path to repository root

    Returns:
        List of glob patterns for prompt files
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["prompt_patterns"]


def get_knowledge_patterns(repo_path: Path) -> List[str]:
    """Get knowledge file patterns for knowledge commands.

    Args:
        repo_path: Path to repository root

    Returns:
        List of glob patterns for knowledge files
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["knowledge_patterns"]


def get_skill_patterns(repo_path: Path) -> List[str]:
    """Get skill file patterns for skill commands.

    Args:
        repo_path: Path to repository root

    Returns:
        List of glob patterns for skill files
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["skill_patterns"]


def get_docs_default_pattern(repo_path: Path) -> str:
    """Get default pattern for docs commands.

    Args:
        repo_path: Path to repository root

    Returns:
        Default glob pattern for docs commands
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["docs_default_pattern"]


def get_all_template_patterns(repo_path: Path, include_github: bool = True) -> List[str]:
    """Get all template file patterns (docs, agents, prompts, knowledge, skills, github).

    This is used for template validation and new file detection to ensure
    all template-managed files are properly tracked.

    Args:
        repo_path: Path to repository root
        include_github: Whether to include .github patterns (default True)

    Returns:
        List of glob patterns for all template-managed files
    """
    patterns = []
    patterns.extend(get_doc_patterns(repo_path, include_github=include_github))
    patterns.extend(get_agent_patterns(repo_path))
    patterns.extend(get_prompt_patterns(repo_path))
    patterns.extend(get_knowledge_patterns(repo_path))
    patterns.extend(get_skill_patterns(repo_path))
    return patterns


def get_patterns_for_context(repo_path: Path, context: str, **kwargs) -> List[str]:
    """Get patterns for a specific context with optional parameters.

    Args:
        repo_path: Path to repository root
        context: Pattern context ('doc', 'agent', 'prompt', 'knowledge')
        **kwargs: Additional parameters (e.g., include_github for doc context)

    Returns:
        List of glob patterns for the specified context
    """
    if context == "doc":
        include_github = kwargs.get("include_github", False)
        return get_doc_patterns(repo_path, include_github)
    elif context == "agent":
        return get_agent_patterns(repo_path)
    elif context == "prompt":
        return get_prompt_patterns(repo_path)
    elif context == "knowledge":
        return get_knowledge_patterns(repo_path)
    else:
        raise ValueError(f"Unknown pattern context: {context}")


def create_default_settings_with_patterns(repo_path: Path) -> None:
    """Create default settings.json with all pattern configurations.

    This is useful for repo init or when user wants to customize patterns.

    Args:
        repo_path: Path to repository root
    """
    chimera_lab_dir = repo_path / ".chimera-lab"
    chimera_lab_dir.mkdir(exist_ok=True)

    settings_file = chimera_lab_dir / "settings.json"

    # Load existing settings if they exist
    from cmrlab.services.settings_service import SettingsService
    existing_settings = SettingsService.load_settings_raw(repo_path)

    # Create settings data with defaults, preserving existing values
    settings_data = {
        "skip_files": existing_settings.get("skip_files", []),
        "custom_variables": existing_settings.get("custom_variables", {}),
        "patterns": DEFAULT_PATTERNS.copy()
    }

    # Preserve any existing custom patterns
    if "patterns" in existing_settings:
        settings_data["patterns"].update(existing_settings["patterns"])

    # Create validated settings and save
    from cmrlab.types.settings import SettingsModel
    settings = SettingsModel.model_validate(settings_data)
    SettingsService.save_settings(repo_path, settings)


def get_header_validation_config(repo_path: Path) -> "HeaderValidationConfig":
    """Load header validation config with 3-level cascade.

    Configuration cascade:
    1. template/.chimera-lab/settings.json (base defaults)
    2. org/.chimera-lab/settings.json (organization overrides)
    3. repo/.chimera-lab/settings.json (repository overrides)

    Later configs override earlier ones (dict merge for lists/objects).

    Args:
        repo_path: Path to repository root

    Returns:
        Merged HeaderValidationConfig

    Example:
        >>> config = get_header_validation_config(Path("/path/to/repo"))
        >>> config.enforce_typed_headers
        True
        >>> config.ignored_files
        ['README.md', 'CHANGELOG.md']
    """
    from cmrlab.types.config import HeaderValidationConfig
    from cmrlab.services.settings_service import SettingsService
    from cmrlab.core.path_resolver import PathResolver

    configs_to_merge = []

    # 1. Load template config (if template submodule exists)
    try:
        template_path = repo_path / "repository.template"
        if template_path.exists() and template_path.is_dir():
            template_settings = SettingsService.load_settings_raw(template_path)
            if "validation" in template_settings and "headers" in template_settings["validation"]:
                configs_to_merge.append(template_settings["validation"]["headers"])
    except Exception:
        pass  # Template config optional

    # 2. Load org config (if in organization)
    try:
        org_path = PathResolver.get_org_path()
        if org_path:
            org_settings = SettingsService.load_settings_raw(org_path)
            if "validation" in org_settings and "headers" in org_settings["validation"]:
                configs_to_merge.append(org_settings["validation"]["headers"])
    except Exception:
        pass  # Org config optional

    # 3. Load repo config
    try:
        repo_settings = SettingsService.load_settings_raw(repo_path)
        if "validation" in repo_settings and "headers" in repo_settings["validation"]:
            configs_to_merge.append(repo_settings["validation"]["headers"])
    except Exception:
        pass  # Repo config optional

    # Merge configs (later overrides earlier)
    merged_config = {}
    for config in configs_to_merge:
        for key, value in config.items():
            if isinstance(value, list) and key in merged_config:
                # Merge lists (extend)
                merged_config[key] = merged_config[key] + value
            else:
                # Override scalar values
                merged_config[key] = value

    # Create validated config (uses defaults if fields missing)
    return HeaderValidationConfig.model_validate(merged_config)
