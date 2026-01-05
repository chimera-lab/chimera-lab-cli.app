"""Pattern loading utilities for chimera-lab CLI.

This module provides functions to load configurable file patterns from settings.json
with fallback to hardcoded defaults.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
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
        ".github/*",
    ],
    "agent_patterns": [
        "*.agents.md"
    ],
    "prompt_patterns": [
        "*.prompts.md"
    ],
    "knowledge_patterns": [
        "*.knowledge.md"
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
    settings_file = repo_path / ".chimera-lab" / "settings.json"
    
    patterns = DEFAULT_PATTERNS.copy()
    
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                settings = json.load(f)
            
            # Merge custom patterns with defaults
            custom_patterns = settings.get("patterns", {})
            for key, value in custom_patterns.items():
                if key in DEFAULT_PATTERNS:
                    # Validate that pattern values are strings or lists
                    if isinstance(value, str):
                        patterns[key] = value
                    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
                        patterns[key] = value
                    else:
                        # Invalid pattern format, keep default
                        continue
                        
        except (json.JSONDecodeError, FileNotFoundError, KeyError):
            # Settings file doesn't exist or is invalid, use defaults
            pass
    
    return patterns


def get_doc_patterns(repo_path: Path, include_github: bool = False) -> List[str]:
    """Get documentation patterns for _collect_template_docs().
    
    Args:
        repo_path: Path to repository root
        include_github: Whether to include .github patterns
        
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


def get_docs_default_pattern(repo_path: Path) -> str:
    """Get default pattern for docs commands.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Default glob pattern for docs commands
    """
    patterns_config = load_patterns_from_settings(repo_path)
    return patterns_config["docs_default_pattern"]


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
    existing_settings = {}
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                existing_settings = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            pass
    
    # Merge with default structure, preserving existing values
    default_settings = {
        "skip_files": existing_settings.get("skip_files", []),
        "custom_variables": existing_settings.get("custom_variables", {}),
        "patterns": DEFAULT_PATTERNS.copy()
    }
    
    # Preserve any existing custom patterns
    if "patterns" in existing_settings:
        default_settings["patterns"].update(existing_settings["patterns"])
    
    with open(settings_file, 'w') as f:
        json.dump(default_settings, f, indent=2)
