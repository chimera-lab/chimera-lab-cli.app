"""Pydantic models for settings.json structure.

This module defines the settings.json structure with repository-specific
configuration and custom variables.
"""

from __future__ import annotations
from typing import Dict, List, Any, Union
from pydantic import BaseModel, Field, ConfigDict, model_validator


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
    docs_default_pattern: str = Field(
        default="**/*.md",
        description="Default pattern for docs commands"
    )


class SettingsModel(BaseModel):
    """Repository settings.json structure.
    
    Only contains fields that are actually used by the CLI.
    Extra fields are forbidden and will be detected/removed.
    
    Used by:
    - skip_files: template operations, file synchronization
    - custom_variables: template variable substitution
    - patterns: file discovery in commands (docs, agents, prompts, knowledge)
    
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
            }
        }
    """
    model_config = ConfigDict(extra="forbid")
    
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
