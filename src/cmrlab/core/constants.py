"""Centralized constants and mappings for chimera-lab CLI.

This module provides single source of truth for repository naming conventions,
template mappings, and other constants used across the CLI to eliminate
duplication and ensure consistency.

REFACTORING (2026): This module replaces duplicate mappings in:
- services/repository_service.py:63-73 (suffix_map dictionary)
- core/path_resolver.py:71-78 (inline template detection logic)

Impact: Centralized naming conventions and template detection.
Benefits: Single source of truth, easy extension for new types,
consistent behavior across discovery and detection.

Per REFACTORING_ANALYSIS.md Area 5: Template/Suffix Mapping Duplication
"""

from typing import Dict, Optional, Tuple, List

# Repository suffix to template mappings
SUFFIX_TO_TEMPLATE: Dict[str, str] = {
    ".topic": "topic.template",
    ".project": "project.template", 
    ".app": "app.template",
    ".package": "package.template",
    ".scaffold": "scaffold.template",
    ".overview": "overview.template",
    ".diy": "diy.template",
}

# Special case for template repositories themselves
TEMPLATE_REPOSITORY_SUFFIX = ".template"
TEMPLATE_REPOSITORY_TYPE = "repository.template"

def get_template_info(repo_name: str) -> Tuple[Optional[str], bool]:
    """Determine template type and template flag from repository name.
    
    Replaces duplicate logic in:
    - services/repository_service.py:63-73 (suffix_map)
    - core/path_resolver.py:71-78 (inline template detection)
    
    Args:
        repo_name: Repository name (e.g., 'my-project.app', 'my.template')
        
    Returns:
        Tuple of (template_name, is_template_repository)
        
    Examples:
        get_template_info('my-app.app') → ('app.template', False)
        get_template_info('repository.template') → ('repository.template', True)
        get_template_info('unknown-repo') → (None, False)
    """
    # Check if it's a template repository
    if repo_name.endswith(TEMPLATE_REPOSITORY_SUFFIX):
        return TEMPLATE_REPOSITORY_TYPE, True
    
    # Check standard suffixes
    for suffix, template in SUFFIX_TO_TEMPLATE.items():
        if repo_name.endswith(suffix):
            return template, False
    
    # No known suffix found
    return None, False

def get_template_for_suffix(repo_name: str) -> Optional[str]:
    """Get template name from repository suffix.
    
    Simplified version of get_template_info() that only returns template name.
    Useful for cases where template flag is not needed.
    
    Args:
        repo_name: Repository name
        
    Returns:
        Template name or None if no matching suffix found
    """
    template_name, _ = get_template_info(repo_name)
    return template_name

def get_all_known_suffixes() -> List[str]:
    """Get list of all known repository suffixes.
    
    Returns:
        List of all supported suffixes including .template
    """
    return list(SUFFIX_TO_TEMPLATE.keys()) + [TEMPLATE_REPOSITORY_SUFFIX]

def is_template_repository(repo_name: str) -> bool:
    """Check if repository name indicates a template repository.
    
    Args:
        repo_name: Repository name
        
    Returns:
        True if this is a template repository
    """
    _, is_template = get_template_info(repo_name)
    return is_template

def get_suffix_for_template(template_name: str) -> Optional[str]:
    """Reverse lookup: get suffix from template name.
    
    Args:
        template_name: Template name (e.g., 'app.template')
        
    Returns:
        Corresponding suffix (e.g., '.app') or None if not found
    """
    if template_name == TEMPLATE_REPOSITORY_TYPE:
        return TEMPLATE_REPOSITORY_SUFFIX
        
    for suffix, template in SUFFIX_TO_TEMPLATE.items():
        if template == template_name:
            return suffix
    
    return None
