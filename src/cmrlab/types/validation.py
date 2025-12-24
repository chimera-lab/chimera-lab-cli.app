"""Validation models for .chimera-lab metadata files and documentation checks.

This module defines Pydantic v2 models for:
- .chimera-lab/meta.json - Repository metadata
- .chimera-lab/settings.json - Repository configuration
- .chimera-lab/issues.json - Issue data
- .chimera-lab/milestones.json - Release milestone definitions
- .chimera-lab/labels.json - Issue label definitions
- Documentation validation results
"""

from typing import List, Optional, Dict, Any, Literal
from pathlib import Path
from pydantic import BaseModel, RootModel, Field, ConfigDict, field_validator


# ============================================================================
# Metadata File Models
# ============================================================================

class MetaModel(BaseModel):
    """Repository metadata model (.chimera-lab/meta.json)."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "description": "CLI tool for managing chimera-lab organizations",
                "tags": ["cli", "automation", "github"],
                "authors": ["Team"]
            }
        }
    )

    description: Optional[str] = Field(
        default=None,
        description="Repository description"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Repository tags/keywords"
    )
    authors: List[str] = Field(
        default_factory=list,
        description="Repository authors"
    )
    version: Optional[str] = Field(
        default=None,
        description="Current version"
    )
    homepage: Optional[str] = Field(
        default=None,
        description="Homepage URL"
    )
    repository: Optional[str] = Field(
        default=None,
        description="Repository URL"
    )
    license: Optional[str] = Field(
        default=None,
        description="License type"
    )


class SettingsModel(BaseModel):
    """Repository settings model (.chimera-lab/settings.json)."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "visibility": "public",
                "default_branch": "main",
                "protect_main": True
            }
        }
    )

    visibility: Optional[str] = Field(
        default="public",
        description="Repository visibility (public/private)"
    )
    default_branch: Optional[str] = Field(
        default="main",
        description="Default branch name"
    )
    protect_main: bool = Field(
        default=False,
        description="Protect main branch"
    )
    auto_merge: bool = Field(
        default=False,
        description="Allow auto-merge for pull requests"
    )
    delete_head_on_merge: bool = Field(
        default=True,
        description="Delete branch on merge"
    )
    allow_force_pushes: bool = Field(
        default=False,
        description="Allow force pushes"
    )


class IssueDataModel(BaseModel):
    """Issue data model for .chimera-lab/issues.json."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "id": 1,
                "title": "Add new feature",
                "milestone": "1 - Planning",
                "estimate_hours": 16
            }
        }
    )

    id: int = Field(description="Issue ID")
    title: str = Field(description="Issue title")
    milestone: Optional[str] = Field(
        default=None,
        description="Associated milestone"
    )
    estimate_hours: Optional[int] = Field(
        default=None,
        description="Estimated hours to complete"
    )
    labels: List[str] = Field(
        default_factory=list,
        description="Associated labels"
    )
    assignees: List[str] = Field(
        default_factory=list,
        description="Issue assignees"
    )

    @field_validator("estimate_hours")
    @classmethod
    def validate_estimate(cls, v: Optional[int]) -> Optional[int]:
        """Validate estimate is positive if provided."""
        if v is not None and v < 0:
            raise ValueError("estimate_hours must be non-negative")
        return v


class MilestoneModel(BaseModel):
    """Milestone model for .chimera-lab/milestones.json."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "title": "1 - Planning",
                "description": "Define direction and roadmap"
            }
        }
    )

    title: str = Field(description="Milestone title")
    description: Optional[str] = Field(
        default=None,
        description="Milestone description"
    )
    due_on: Optional[str] = Field(
        default=None,
        description="Due date (ISO format YYYY-MM-DD)"
    )
    state: Optional[str] = Field(
        default="open",
        description="Milestone state (open/closed)"
    )


class LabelModel(BaseModel):
    """Label model for .chimera-lab/labels.json."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "name": "bug",
                "description": "Something isn't working",
                "color": "#d73a4a"
            }
        }
    )

    name: str = Field(description="Label name")
    description: Optional[str] = Field(
        default=None,
        description="Label description"
    )
    color: Optional[str] = Field(
        default="cccccc",
        description="Hex color code (without #)"
    )

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: Optional[str]) -> Optional[str]:
        """Validate color is valid hex (with or without #)."""
        if v is None:
            return v
        # Remove # if present
        c = v.lstrip("#")
        # Check valid hex
        if not (len(c) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in c)):
            raise ValueError("color must be valid hex (e.g., 'd73a4a')")
        return c.lower()


# ============================================================================
# Metadata Collections
# ============================================================================

class IssuesCollection(RootModel):
    """Collection of issues from .chimera-lab/issues.json."""

    root: List[IssueDataModel] = Field(default_factory=list)


class MilestonesCollection(RootModel):
    """Collection of milestone sets from .chimera-lab/milestones.json."""

    root: Dict[str, List[MilestoneModel]] = Field(default_factory=dict)


class LabelsCollection(RootModel):
    """Collection of label sets from .chimera-lab/labels.json."""

    root: Dict[str, List[LabelModel]] = Field(default_factory=dict)


# ============================================================================
# Documentation Validation Models
# ============================================================================

class ValidationIssue(BaseModel):
    """Single validation finding with severity and location."""

    model_config = ConfigDict(extra="ignore")

    severity: str = Field(
        description="Severity level: ERROR, WARNING, INFO"
    )
    check_type: str = Field(
        description="Validation category (README, LINK, DOCSTRING, METADATA, etc.)"
    )
    file_path: str = Field(
        description="Path of the file with the issue"
    )
    line_number: Optional[int] = Field(
        default=None,
        description="Line number if available"
    )
    message: str = Field(
        description="Human-friendly description of the issue"
    )
    fixable: bool = Field(
        default=False,
        description="Whether this issue can be auto-fixed"
    )


class ValidationResult(BaseModel):
    """Aggregated validation output."""

    model_config = ConfigDict(extra="ignore")

    issues: List[ValidationIssue] = Field(default_factory=list)
    total_errors: int = 0
    total_warnings: int = 0
    total_infos: int = 0

    @property
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return self.total_errors > 0

    @property
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return self.total_errors == 0


# ============================================================================
# Template System Models
# ============================================================================

class TemplateVariable(BaseModel):
    """Variable definition for template rendering.

    Variables can be provided globally at apply-time or defined within the
    manifest. A manifest-defined variable may include a default value and
    a description. When rendering, precedence is: overrides > manifest > default.
    """

    model_config = ConfigDict(extra="ignore")

    name: str = Field(description="Variable name")
    required: bool = Field(default=False, description="Whether variable is required")
    default: Optional[str] = Field(default=None, description="Default value")
    description: Optional[str] = Field(default=None, description="Human description")


class TemplateFile(BaseModel):
    """File mapping for template application.

    - mode: 'copy' copies bytes, 'render' performs variable substitution.
    - overwrite: when False, existing target files are not modified.
    """

    model_config = ConfigDict(extra="ignore")

    source: str = Field(description="Source path inside the template root")
    target: str = Field(description="Target path relative to destination root")
    mode: Literal["copy", "render"] = Field(default="render", description="Apply mode")
    overwrite: bool = Field(default=True, description="Overwrite existing target")


class TemplateManifest(BaseModel):
    """Template manifest definition.

    Supports simple inheritance via `extends`, which may be a relative path to
    another manifest. Merging rules:
    - variables: merged by name; child entries override parent entries.
    - files: concatenated; child entries are appended; duplicates of same target
      are allowed but will be applied in order.
    """

    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(default=None, description="Template name")
    version: Optional[str] = Field(default=None, description="Template version")
    extends: Optional[str] = Field(default=None, description="Parent manifest path")
    variables: List[TemplateVariable] = Field(default_factory=list, description="Variables defined by the template")
    files: List[TemplateFile] = Field(default_factory=list, description="Files to apply")

    @staticmethod
    def merge(parent: "TemplateManifest", child: "TemplateManifest") -> "TemplateManifest":
        """Merge parent and child manifests, returning a new manifest.

        Child variables override parent variables by name. Files are concatenated
        preserving order: parent's files first, then child's files.
        """
        # Merge variables by name
        var_map: Dict[str, TemplateVariable] = {v.name: v for v in parent.variables}
        for v in child.variables:
            var_map[v.name] = v
        merged_variables = list(var_map.values())

        merged_files = list(parent.files) + list(child.files)

        return TemplateManifest(
            name=child.name or parent.name,
            version=child.version or parent.version,
            extends=None,  # Resolved after merge
            variables=merged_variables,
            files=merged_files,
        )
