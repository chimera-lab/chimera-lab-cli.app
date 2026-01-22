"""Chimera Lab CLI - Repository management tool.

This package provides a command-line interface for managing chimera-lab
organizations, repositories, documentation, templates, and automation rules.

Key modules:
- commands: CLI command implementations (docs, repo, org, etc.)
- core: Core functionality (PathResolver, TemplateSystem, file filtering)
- validators: Documentation and metadata validation
- utils: Shared utilities and helpers
- types: Pydantic models for data validation
"""

__version__ = "0.4.0"

# Export main CLI class for programmatic use
from cmrlab.cli import ChimeraLab

__all__ = ["ChimeraLab", "__version__"]
