"""Configuration models for chimera-lab CLI.

Provides typed configuration system with:
- BaseConfig: Common fields for all configs
- OrgConfig: Organization-level defaults and settings
- RepoConfig: Repository-level overrides
- Config cascade: org defaults -> repo overrides -> CLI flags

Architecture:
- Organization config: {org}/.chimera-lab/settings.json
- Repository config: {repo}/.chimera-lab/settings.json (with repo-specific config section)
- Repository data: {repo}/.chimera-lab/meta.json (issues, milestones, labels, metadata)
- Effective config: Merged org + repo with validation
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ============================================================================
# Base Configuration
# ============================================================================


class BaseConfig(BaseModel):
    """Base configuration with common fields for org and repo configs."""

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "version": "1.0.0",
                "updated_at": "2025-12-26T10:00:00Z"
            }
        }
    )

    version: str = Field(
        default="1.0.0",
        description="Config schema version (semver format: MAJOR.MINOR.PATCH)",
        pattern=r"^\d+\.\d+\.\d+$"
    )

    updated_at: Optional[str] = Field(
        default=None,
        description="ISO 8601 timestamp of last update"
    )

    def touch(self) -> None:
        """Update the updated_at timestamp to current UTC time."""
        self.updated_at = datetime.now(timezone.utc).isoformat()


# ============================================================================
# Header Validation Configuration
# ============================================================================


class HeaderValidationConfig(BaseModel):
    """Configuration for typed header validation in markdown documents.
    
    Controls validation of H2 headers against the typed headers registry.
    Supports 3-level inheritance: template → org → repo.
    
    Example:
        {
            "enforce_typed_headers": true,
            "require_emoji_prefix": true,
            "allow_custom_headers": false,
            "custom_headers_patterns": ["^\\\\d+\\\\. .+"],
            "ignored_files": ["README.md"]
        }
    """
    
    model_config = ConfigDict(extra="ignore")
    
    enforce_typed_headers: bool = Field(
        default=True,
        description="Require all H2 headers to match typed registry"
    )
    
    require_emoji_prefix: bool = Field(
        default=True,
        description="Require emoji prefix on all H2 headers"
    )
    
    allow_custom_headers: bool = Field(
        default=False,
        description="Allow custom headers matching patterns"
    )
    
    custom_headers_patterns: List[str] = Field(
        default_factory=list,
        description="Regex patterns for allowed custom headers (when allow_custom_headers=true)"
    )
    
    ignored_files: List[str] = Field(
        default_factory=list,
        description="File patterns to skip validation (e.g., 'README.md', '*.draft.md')"
    )


# ============================================================================
# Issues/Milestones/Labels Configuration
# ============================================================================


class IssuesDefaults(BaseModel):
    """Default configuration for issues management."""

    model_config = ConfigDict(extra="ignore")

    file: str = Field(
        default="meta.json",
        description="Default filename for issues data (within issues section)"
    )
    auto_sync: bool = Field(
        default=False,
        description="Automatically sync with GitHub on create/update"
    )
    default_labels: List[str] = Field(
        default_factory=list,
        description="Default labels to apply to new issues"
    )
    require_milestone: bool = Field(
        default=False,
        description="Require milestone assignment for new issues"
    )
    template: Optional[str] = Field(
        default=None,
        description="Issue template to use"
    )


class MilestonesDefaults(BaseModel):
    """Default configuration for milestones management."""

    model_config = ConfigDict(extra="ignore")

    file: str = Field(
        default="meta.json",
        description="Default filename for milestones data (within milestones section)"
    )
    auto_sync: bool = Field(
        default=False,
        description="Automatically sync with GitHub on create/update"
    )
    default_state: str = Field(
        default="open",
        description="Default state for new milestones (open/closed)"
    )
    template: Optional[str] = Field(
        default=None,
        description="Milestone template to use"
    )

    @field_validator("default_state")
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate milestone state is valid."""
        if v not in ("open", "closed"):
            raise ValueError("default_state must be 'open' or 'closed'")
        return v


class LabelsDefaults(BaseModel):
    """Default configuration for labels management."""

    model_config = ConfigDict(extra="ignore")

    file: str = Field(
        default="meta.json",
        description="Default filename for labels data (within labels section)"
    )
    auto_sync: bool = Field(
        default=False,
        description="Automatically sync with GitHub on create/update"
    )
    label_prefixes: List[str] = Field(
        default_factory=lambda: ["type:", "priority:", "status:"],
        description="Standard label prefixes for organization"
    )
    template: Optional[str] = Field(
        default=None,
        description="Label set template to use"
    )


# ============================================================================
# Documentation Configuration
# ============================================================================


class DocsDefaults(BaseModel):
    """Default configuration for documentation management."""

    model_config = ConfigDict(extra="ignore")

    template: Optional[str] = Field(
        default=None,
        description="Documentation template to use"
    )
    include_github: bool = Field(
        default=False,
        description="Include .github/ docs in operations"
    )
    overwrite: bool = Field(
        default=False,
        description="Overwrite existing files during fix"
    )
    auto_format: bool = Field(
        default=True,
        description="Automatically format docs with variable substitution"
    )
    variable_prefix: str = Field(
        default="{",
        description="Variable substitution prefix (e.g., '{')"
    )
    variable_suffix: str = Field(
        default="}",
        description="Variable substitution suffix (e.g., '}')"
    )


# ============================================================================
# AI Agents/Prompts/Knowledge Configuration
# ============================================================================


class AgentsDefaults(BaseModel):
    """Default configuration for AI agents management."""

    model_config = ConfigDict(extra="ignore")

    directory: str = Field(
        default=".github/agents",
        description="Directory containing agent definitions"
    )
    file_extension: str = Field(
        default=".agent.md",
        description="File extension for agent files"
    )
    require_frontmatter: bool = Field(
        default=True,
        description="Require YAML frontmatter in agent files"
    )
    auto_update: bool = Field(
        default=False,
        description="Automatically update agents from org defaults"
    )
    version_tracking: bool = Field(
        default=True,
        description="Track agent versions in frontmatter"
    )


class PromptsDefaults(BaseModel):
    """Default configuration for prompts management."""

    model_config = ConfigDict(extra="ignore")

    directory: str = Field(
        default=".github/prompts",
        description="Directory containing prompt templates"
    )
    file_extension: str = Field(
        default=".prompt.md",
        description="File extension for prompt files"
    )
    require_frontmatter: bool = Field(
        default=True,
        description="Require YAML frontmatter in prompt files"
    )
    variable_syntax: str = Field(
        default="{var}",
        description="Variable syntax for prompts"
    )


class KnowledgeDefaults(BaseModel):
    """Default configuration for knowledge base management."""

    model_config = ConfigDict(extra="ignore")

    directory: str = Field(
        default=".github/knowledge",
        description="Directory containing knowledge documents"
    )
    file_extension: str = Field(
        default=".knowledge.md",
        description="File extension for knowledge files"
    )
    require_headers: bool = Field(
        default=True,
        description="Require standard header structure"
    )
    header_pattern: str = Field(
        default="agent",
        description="Header structure to match (agent/docs/custom)"
    )


# ============================================================================
# Repository Init Configuration
# ============================================================================


class RepoInitDefaults(BaseModel):
    """Default configuration for repository initialization."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    template: Optional[str] = Field(
        default=None,
        description="Default template for new repositories"
    )
    validate_repo: bool = Field(
        default=True,
        description="Validate repository structure during init",
        alias="validate",
        serialization_alias="validate",
    )
    copy_missing: bool = Field(
        default=True,
        description="Copy missing files from template"
    )
    init_git: bool = Field(
        default=True,
        description="Initialize git repository if not exists"
    )
    create_chimera_lab: bool = Field(
        default=True,
        description="Create .chimera-lab/ directory structure"
    )


# ============================================================================
# Organization Configuration
# ============================================================================


class OrgDefaults(BaseModel):
    """Container for all organization-level defaults."""

    model_config = ConfigDict(extra="ignore")

    repo_init: RepoInitDefaults = Field(
        default_factory=RepoInitDefaults,
        description="Repository initialization defaults"
    )
    issues: IssuesDefaults = Field(
        default_factory=IssuesDefaults,
        description="Issues management defaults"
    )
    milestones: MilestonesDefaults = Field(
        default_factory=MilestonesDefaults,
        description="Milestones management defaults"
    )
    labels: LabelsDefaults = Field(
        default_factory=LabelsDefaults,
        description="Labels management defaults"
    )
    docs: DocsDefaults = Field(
        default_factory=DocsDefaults,
        description="Documentation defaults"
    )
    agents: AgentsDefaults = Field(
        default_factory=AgentsDefaults,
        description="AI agents defaults"
    )
    prompts: PromptsDefaults = Field(
        default_factory=PromptsDefaults,
        description="Prompts defaults"
    )
    knowledge: KnowledgeDefaults = Field(
        default_factory=KnowledgeDefaults,
        description="Knowledge base defaults"
    )


class OrgConfig(BaseConfig):
    """Organization-level configuration (.chimera-lab/settings.json).
    
    This defines organization-wide settings and defaults that apply to all
    repositories unless overridden at the repository level.
    
    Example:
        {
            "org_name": "chimera-lab",
            "github_org": "chimera-lab",
            "slogan": "Innovative lab experiments",
            "template_root": "template.topic",
            "defaults": {
                "issues": {"auto_sync": true},
                "docs": {"auto_format": true}
            }
        }
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "org_name": "chimera-lab",
                "github_org": "chimera-lab",
                "slogan": "Building the future",
                "template_root": "template.topic"
            }
        }
    )

    # Organization identity
    org_name: str = Field(
        description="Organization name (derived from directory if not set)"
    )
    github_org: str = Field(
        description="GitHub organization name"
    )
    slogan: Optional[str] = Field(
        default=None,
        description="Organization slogan or tagline"
    )
    contact_email: Optional[str] = Field(
        default=None,
        description="Primary contact email"
    )
    contact_url: Optional[str] = Field(
        default=None,
        description="Organization website or contact URL"
    )

    # Template configuration
    template_root: str = Field(
        default="template.topic",
        description="Root directory for templates"
    )

    # Organization-wide defaults
    defaults: OrgDefaults = Field(
        default_factory=OrgDefaults,
        description="Default settings for all repositories"
    )

    @field_validator("org_name", "github_org")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate org_name and github_org are not empty."""
        if not v or not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()


# ============================================================================
# Repository Configuration
# ============================================================================


class RepoOverrides(BaseModel):
    """Repository-specific overrides for organization defaults.
    
    Only specify fields that differ from org defaults. Unspecified fields
    will inherit from the organization configuration.
    """

    model_config = ConfigDict(extra="ignore")

    # Partial overrides for each subsystem
    issues: Optional[IssuesDefaults] = Field(
        default=None,
        description="Issues configuration overrides"
    )
    milestones: Optional[MilestonesDefaults] = Field(
        default=None,
        description="Milestones configuration overrides"
    )
    labels: Optional[LabelsDefaults] = Field(
        default=None,
        description="Labels configuration overrides"
    )
    docs: Optional[DocsDefaults] = Field(
        default=None,
        description="Documentation configuration overrides"
    )
    agents: Optional[AgentsDefaults] = Field(
        default=None,
        description="Agents configuration overrides"
    )
    prompts: Optional[PromptsDefaults] = Field(
        default=None,
        description="Prompts configuration overrides"
    )
    knowledge: Optional[KnowledgeDefaults] = Field(
        default=None,
        description="Knowledge configuration overrides"
    )


class RepoConfig(BaseConfig):
    """Repository-level configuration ({repo}/.chimera-lab/settings.json).
    
    Repository configs only need to specify overrides. All unspecified
    settings are inherited from the organization config.
    
    Example:
        {
            "repo_name": "my-app.app",
            "description": "My application",
            "template": "app.template",
            "overrides": {
                "issues": {"auto_sync": true},
                "docs": {"overwrite": true}
            }
        }
    """

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "repo_name": "my-app.app",
                "description": "My awesome application",
                "template": "app.template"
            }
        }
    )

    # Repository identity
    repo_name: str = Field(
        description="Repository name (derived from directory if not set)"
    )
    github_repo: Optional[str] = Field(
        default=None,
        description="GitHub repository path (e.g., owner/repo-name)"
    )
    description: Optional[str] = Field(
        default=None,
        description="Repository description"
    )
    template: Optional[str] = Field(
        default=None,
        description="Template this repository is based on"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Repository tags for categorization"
    )

    # Repository-specific overrides
    overrides: RepoOverrides = Field(
        default_factory=RepoOverrides,
        description="Overrides for organization defaults"
    )

    @field_validator("repo_name")
    @classmethod
    def validate_repo_name(cls, v: str) -> str:
        """Validate repo_name is not empty."""
        if not v or not v.strip():
            raise ValueError("repo_name cannot be empty")
        return v.strip()


# ============================================================================
# Effective Configuration (Merged)
# ============================================================================


class EffectiveConfig(BaseModel):
    """Effective configuration after merging org defaults and repo overrides.
    
    This represents the final, resolved configuration that should be used
    by CLI commands. It combines organization defaults with repository
    overrides following the cascade: org -> repo -> CLI flags.
    """

    model_config = ConfigDict(extra="ignore")

    # Source configurations
    org: OrgConfig = Field(description="Organization configuration")
    repo: Optional[RepoConfig] = Field(
        default=None,
        description="Repository configuration (if in repo context)"
    )

    # Resolved defaults
    repo_init: RepoInitDefaults
    issues: IssuesDefaults
    milestones: MilestonesDefaults
    labels: LabelsDefaults
    docs: DocsDefaults
    agents: AgentsDefaults
    prompts: PromptsDefaults
    knowledge: KnowledgeDefaults

    @classmethod
    def from_configs(
        cls,
        org_config: OrgConfig,
        repo_config: Optional[RepoConfig] = None
    ) -> EffectiveConfig:
        """Create effective config by merging org and repo configs.
        
        Args:
            org_config: Organization configuration
            repo_config: Optional repository configuration
            
        Returns:
            EffectiveConfig with merged settings
        """
        # Start with org defaults
        effective = cls(
            org=org_config,
            repo=repo_config,
            repo_init=org_config.defaults.repo_init,
            issues=org_config.defaults.issues,
            milestones=org_config.defaults.milestones,
            labels=org_config.defaults.labels,
            docs=org_config.defaults.docs,
            agents=org_config.defaults.agents,
            prompts=org_config.defaults.prompts,
            knowledge=org_config.defaults.knowledge,
        )

        # Apply repository overrides if present
        if repo_config and repo_config.overrides:
            overrides = repo_config.overrides
            
            if overrides.issues:
                effective.issues = cls._merge_models(
                    effective.issues,
                    overrides.issues
                )
            if overrides.milestones:
                effective.milestones = cls._merge_models(
                    effective.milestones,
                    overrides.milestones
                )
            if overrides.labels:
                effective.labels = cls._merge_models(
                    effective.labels,
                    overrides.labels
                )
            if overrides.docs:
                effective.docs = cls._merge_models(
                    effective.docs,
                    overrides.docs
                )
            if overrides.agents:
                effective.agents = cls._merge_models(
                    effective.agents,
                    overrides.agents
                )
            if overrides.prompts:
                effective.prompts = cls._merge_models(
                    effective.prompts,
                    overrides.prompts
                )
            if overrides.knowledge:
                effective.knowledge = cls._merge_models(
                    effective.knowledge,
                    overrides.knowledge
                )

        return effective

    @staticmethod
    def _merge_models(base: BaseModel, override: BaseModel) -> BaseModel:
        """Merge two Pydantic models, with override taking precedence.
        
        Args:
            base: Base model (org defaults)
            override: Override model (repo overrides)
            
        Returns:
            New model with merged values
        """
        # Get base values
        merged_data = base.model_dump()
        
        # Apply overrides (only non-None values)
        override_data = override.model_dump(
            exclude_none=True,
            exclude_unset=True,
        )
        merged_data.update(override_data)
        
        # Return new instance of base model type
        return base.__class__.model_validate(merged_data)

    def get_nested(self, path: str) -> Any:
        """Get configuration value by nested path.
        
        Supports dot notation like:
        - "org.org_name"
        - "issues.auto_sync"
        - "repo.description"
        
        Args:
            path: Dot-separated path to config value
            
        Returns:
            Configuration value at path
            
        Raises:
            ValueError: If path is invalid or not found
        """
        parts = path.split(".")
        current: Any = self
        
        for part in parts:
            if hasattr(current, part):
                current = getattr(current, part)
            elif isinstance(current, dict) and part in current:
                current = current[part]
            else:
                raise ValueError(f"Invalid config path: {path} (failed at '{part}')")
        
        return current


# ============================================================================
# Configuration File Paths
# ============================================================================

# Configuration file constants
SETTINGS_FILENAME = "settings.json"
META_FILENAME = "meta.json"
CHIMERA_LAB_DIR = Path(".chimera-lab")


def get_org_config_path(org_root: Path) -> Path:
    """Get path to organization settings file.
    
    Args:
        org_root: Organization root directory
        
    Returns:
        Path to settings.json
    """
    return org_root / CHIMERA_LAB_DIR / SETTINGS_FILENAME


def get_repo_config_path(repo_root: Path) -> Path:
    """Get path to repository settings file.
    
    Args:
        repo_root: Repository root directory
        
    Returns:
        Path to settings.json
    """
    return repo_root / CHIMERA_LAB_DIR / SETTINGS_FILENAME


def get_repo_meta_path(repo_root: Path) -> Path:
    """Get path to repository meta/data file.
    
    Args:
        repo_root: Repository root directory
        
    Returns:
        Path to meta.json
    """
    return repo_root / CHIMERA_LAB_DIR / META_FILENAME


def get_org_meta_path(org_root: Path) -> Path:
    """Get path to organization meta/data file.
    
    Args:
        org_root: Organization root directory
        
    Returns:
        Path to meta.json
    """
    return org_root / CHIMERA_LAB_DIR / META_FILENAME
