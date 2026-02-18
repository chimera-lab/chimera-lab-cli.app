"""Pydantic models for settings.json structure.

This module defines the settings.json structure with repository-specific
configuration and custom variables.
"""

from __future__ import annotations
from datetime import datetime
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator


class TemplateUpdateConfig(BaseModel):
    """Configuration for template update behavior.

    Controls how `cmr repo template update` handles file deletions.
    """
    model_config = ConfigDict(extra="forbid")

    interactive_delete: bool = Field(
        default=False,
        description="Ask for confirmation before each file deletion"
    )
    never_delete: List[str] = Field(
        default_factory=list,
        description="Files/patterns to never delete during template update"
    )
    always_delete: List[str] = Field(
        default_factory=list,
        description="Files/patterns to always delete without confirmation"
    )
    auto_push: bool = Field(
        default=True,
        description="Automatically push after template submodule update"
    )


class PatternsConfig(BaseModel):
    """File pattern configuration for discovery operations.

    All patterns support glob syntax (*, **, etc.).
    """
    model_config = ConfigDict(extra="forbid")

    doc_patterns: List[str] = Field(
        default_factory=lambda: [
            "*.md",
            "docs/*.md",
            "CHANGELOG.md",
            "README.md",
            "LICENSE",
            "CODE_OF_CONDUCT.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
        ],
        description="Documentation file patterns"
    )
    github_patterns: List[str] = Field(
        default_factory=lambda: [".github/**/*"],
        description="GitHub-specific file patterns"
    )
    agent_patterns: List[str] = Field(
        default_factory=lambda: ["**/*.agent.md"],
        description="AI agent document patterns"
    )
    prompt_patterns: List[str] = Field(
        default_factory=lambda: ["**/*.prompt.md"],
        description="Prompt template patterns"
    )
    knowledge_patterns: List[str] = Field(
        default_factory=lambda: ["**/*.knowledge.md"],
        description="Knowledge base document patterns"
    )
    skill_patterns: List[str] = Field(
        default_factory=lambda: [".github/skills/*/*.md", ".chimera-lab/skills/*/*.md"],
        description="Agent skill document patterns"
    )
    docs_default_pattern: str = Field(
        default="**/*.md",
        description="Default pattern for docs commands"
    )


class SettingsModel(BaseModel):
    """Repository settings.json structure.

    Contains CLI-used fields, repository metadata, and legacy compatibility fields.
    Extra fields are forbidden to catch typos.

    CLI-used fields:
    - skip_files: template operations, file synchronization
    - custom_variables: template variable substitution
    - patterns: file discovery in commands (docs, agents, prompts, knowledge)
    - template_update: template update behavior (delete prompts, never_delete list)
    - validation: validation rules and settings

    Metadata fields (optional):
    - version: schema version (semver format: MAJOR.MINOR.PATCH, e.g., "1.0.0")
    - updated_at: last update timestamp
    - repo_name: repository display name
    - github_repo: GitHub repository identifier (owner/repo)
    - tags: repository tags for categorization
    - overrides: configuration overrides
    - template: template name used
    - description: repository description

    Legacy fields (backward compatibility):
    - labels: repository labels (legacy format)
    - milestones: repository milestones (legacy format)

    Organization-level fields (for org settings.json):
    - metadata: organization metadata block
    - config: organization configuration block
    - variables: organization variables block

    Structure:
        {
            "skip_files": ["file1.md", "dir/"],
            "custom_variables": {
                "version": "1.0.0",
                "author": "John Doe"
            },
            "patterns": {
                "doc_patterns": ["*.md", "docs/*.md"],
                "agent_patterns": ["**/*.agent.md"]
            },
            "version": "1.0.0",
            "tags": ["python", "cli"]
        }
    """
    model_config = ConfigDict(extra="forbid")

    # CLI-used fields
    skip_files: List[str] = Field(
        default_factory=list,
        description="Files/directories to skip in operations"
    )
    custom_variables: Dict[str, Any] = Field(
        default_factory=dict,
        description="Custom template variables"
    )
    patterns: PatternsConfig = Field(
        default_factory=PatternsConfig,
        description="File pattern configuration"
    )

    # Repository metadata (optional)
    # version follows semver format (MAJOR.MINOR.PATCH)
    version: Optional[str] = Field(
        default=None,
        description="Config schema version (semver format: MAJOR.MINOR.PATCH)",
        pattern=r"^\d+\.\d+\.\d+$"
    )

    updated_at: Optional[str] = Field(
        default=None,
        description="Last update timestamp (ISO format)"
    )
    repo_name: Optional[str] = Field(
        default=None,
        description="Repository display name"
    )
    github_repo: Optional[str] = Field(
        default=None,
        description="GitHub repository identifier (owner/repo)"
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Repository tags for categorization"
    )
    overrides: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Configuration overrides"
    )
    template: Optional[str] = Field(
        default=None,
        description="Template name used for this repository"
    )
    description: Optional[str] = Field(
        default=None,
        description="Repository description"
    )

    # Template update configuration (optional)
    template_update: Optional[TemplateUpdateConfig] = Field(
        default=None,
        description="Template update behavior configuration"
    )

    # Validation configuration (optional)
    validation: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation rules and settings"
    )

    # Legacy fields (for backward compatibility)
    labels: Optional[List[Any]] = Field(
        default=None,
        description="Repository labels (legacy format)"
    )
    milestones: Optional[List[Any]] = Field(
        default=None,
        description="Repository milestones (legacy format)"
    )

    # Organization config fields (optional, for org-level settings.json)
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Organization metadata (org-level only)"
    )
    config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Organization configuration (org-level only)"
    )
    variables: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Organization variables (org-level only)"
    )

    @classmethod
    def load_and_clean(cls, data: Dict[str, Any]) -> tuple[SettingsModel, List[str]]:
        """Load settings and detect extra fields.

        Args:
            data: Raw settings.json data

        Returns:
            Tuple of (validated_model, list_of_extra_keys)

        Example:
            >>> settings, extras = SettingsModel.load_and_clean(raw_data)
            >>> if extras:
            ...     print(f"Extra fields: {extras}")
        """
        # Get valid field names
        valid_fields = set(cls.model_fields.keys())

        # Detect extra keys
        extra_keys = [key for key in data.keys() if key not in valid_fields]

        # Filter data to valid fields only
        clean_data = {k: v for k, v in data.items() if k in valid_fields}

        # Validate and return
        model = cls.model_validate(clean_data)
        return model, extra_keys

    @classmethod
    def create_default(cls) -> "SettingsModel":
        """Create default settings instance."""
        return cls()  # Uses Field defaults

    def add_variable(self, key: str, value: Any) -> None:
        """Add custom variable.

        Args:
            key: Variable name
            value: Variable value
        """
        self.custom_variables[key] = value

    def add_skip_file(self, path: str) -> None:
        """Add file to skip list.

        Args:
            path: File or directory path
        """
        if path not in self.skip_files:
            self.skip_files.append(path)

    def to_dict_smart(self) -> Dict[str, Any]:
        """Export to dict with smart filtering (removes empty defaults).

        Returns:
            Dictionary with only non-empty fields

        Example:
            >>> settings = SettingsModel(custom_variables={"version": "1.0"})
            >>> data = settings.to_dict_smart()
            >>> # Only includes custom_variables (skip_files is empty)
        """
        dump = self.model_dump(mode="json")
        return {k: v for k, v in dump.items() if v}
