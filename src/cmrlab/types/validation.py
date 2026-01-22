"""Validation models for .chimera-lab metadata files and documentation checks.

This module defines Pydantic v2 models for:
- .chimera-lab/meta.json - Consolidated repository data (issues, milestones, labels, metadata)
- .chimera-lab/settings.json - Repository configuration
- Documentation validation results

The meta.json file replaces the previous separate JSON files:
- issues.json (now meta.json:issues section) 
- milestones.json (now meta.json:milestones section)
- labels.json (now meta.json:labels section)
"""

from typing import List, Optional, Dict, Any, Literal
from pathlib import Path
from enum import Enum

from pydantic import BaseModel, RootModel, Field, ConfigDict, field_validator

from cmrlab.types.agents import DocumentType


# ============================================================================
# Validation Message Models
# ============================================================================


class ValidationSeverity(str, Enum):
    """Severity levels for validation findings."""

    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class ValidationMessage(BaseModel):
    """Detailed validation message with optional remediation guidance."""

    model_config = ConfigDict(extra="ignore")

    severity: ValidationSeverity = Field(
        default=ValidationSeverity.ERROR,
        description="Severity level for this message"
    )
    field: Optional[str] = Field(
        default=None,
        description="Field or attribute related to the issue"
    )
    message: str = Field(
        description="Human-friendly description of the issue"
    )
    hint: Optional[str] = Field(
        default=None,
        description="Optional hint to help resolve the issue"
    )
    recommendation: Optional[str] = Field(
        default=None,
        description="Actionable recommendation or remediation step"
    )
    line_number: Optional[int] = Field(
        default=None,
        description="Line number for file-based validations"
    )


class BaseEntityValidation(BaseModel):
    """Base class for entity-level validation results."""

    model_config = ConfigDict(extra="ignore")

    entity_type: str = Field(description="Entity type being validated")
    identifier: Optional[str] = Field(
        default=None,
        description="Human-readable identifier (issue title, config name, etc.)"
    )
    source_path: Optional[Path] = Field(
        default=None,
        description="Source file path when applicable"
    )
    messages: List[ValidationMessage] = Field(
        default_factory=list,
        description="Validation messages associated with the entity"
    )

    @property
    def is_valid(self) -> bool:
        """Return True when no ERROR-level messages are present."""

        return all(msg.severity != ValidationSeverity.ERROR for msg in self.messages)

    @property
    def error_count(self) -> int:
        """Number of ERROR severity messages."""

        return sum(1 for msg in self.messages if msg.severity == ValidationSeverity.ERROR)

    @property
    def warning_count(self) -> int:
        """Number of WARNING severity messages."""

        return sum(1 for msg in self.messages if msg.severity == ValidationSeverity.WARNING)

    @property
    def info_count(self) -> int:
        """Number of INFO severity messages."""

        return sum(1 for msg in self.messages if msg.severity == ValidationSeverity.INFO)


class IssueValidation(BaseEntityValidation):
    """Validation metadata for a single issue definition."""

    entity_type: Literal["issue"] = "issue"
    issue_id: Optional[int] = Field(
        default=None,
        description="Numeric ID or sequence for the issue"
    )
    title: Optional[str] = Field(
        default=None,
        description="Issue title for reporting"
    )
    milestone: Optional[str] = Field(
        default=None,
        description="Milestone referenced by the issue"
    )
    labels: List[str] = Field(
        default_factory=list,
        description="Labels attached to the issue"
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def default_identifier(cls, value: Optional[str], info: Any) -> Optional[str]:
        """Fallback identifier using issue ID or title."""

        if value:
            return value
        issue_id = info.data.get("issue_id")
        title = info.data.get("title")
        if issue_id is not None:
            return f"Issue #{issue_id}"
        return title


class MilestoneValidation(BaseEntityValidation):
    """Validation metadata for milestones."""

    entity_type: Literal["milestone"] = "milestone"
    title: Optional[str] = Field(
        default=None,
        description="Milestone title"
    )
    due_on: Optional[str] = Field(
        default=None,
        description="Scheduled due date"
    )
    state: Optional[str] = Field(
        default=None,
        description="Milestone state (open/closed)"
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def default_milestone_identifier(cls, value: Optional[str], info: Any) -> Optional[str]:
        """Use title as default identifier when not provided."""

        return value or info.data.get("title")


class LabelValidation(BaseEntityValidation):
    """Validation metadata for labels."""

    entity_type: Literal["label"] = "label"
    name: Optional[str] = Field(
        default=None,
        description="Label name"
    )
    color: Optional[str] = Field(
        default=None,
        description="Label hex color"
    )
    description: Optional[str] = Field(
        default=None,
        description="Label description"
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def default_label_identifier(cls, value: Optional[str], info: Any) -> Optional[str]:
        """Use label name when identifier is not explicitly provided."""

        return value or info.data.get("name")


class ConfigScope(str, Enum):
    """Scopes for configuration validation."""

    ORG = "org"
    REPO = "repo"
    WORKSPACE = "workspace"


class ConfigValidation(BaseEntityValidation):
    """Validation metadata for configuration files."""

    entity_type: Literal["config"] = "config"
    config_name: str = Field(
        description="Logical configuration name (settings, meta, etc.)"
    )
    scope: ConfigScope = Field(
        default=ConfigScope.REPO,
        description="Scope of the configuration file"
    )
    config_path: Optional[Path] = Field(
        default=None,
        description="Path to the configuration file"
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def default_config_identifier(cls, value: Optional[str], info: Any) -> Optional[str]:
        """Compose identifier from scope and config name."""

        if value:
            return value
        scope = info.data.get("scope") or ConfigScope.REPO
        name = info.data.get("config_name", "config")
        return f"{scope.value}:{name}"


class DocumentValidation(BaseEntityValidation):
    """Validation metadata for agent/prompt/knowledge documents."""

    entity_type: Literal["document"] = "document"
    document_type: DocumentType = Field(
        description="Document type (agent, prompt, knowledge)"
    )
    document_name: str = Field(
        description="Document name (frontmatter name)"
    )
    file_path: Optional[Path] = Field(
        default=None,
        description="Path to the markdown document"
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def default_document_identifier(cls, value: Optional[str], info: Any) -> Optional[str]:
        """Use document type and name for identifiers."""

        if value:
            return value
        doc_type = info.data.get("document_type")
        doc_name = info.data.get("document_name")
        if doc_type and doc_name:
            return f"{doc_type.value}:{doc_name}"
        return doc_name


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
    """Issue data model for .chimera-lab/meta.json issues section."""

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
    """Milestone model for .chimera-lab/meta.json milestones section."""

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
    """Label model for .chimera-lab/meta.json labels section."""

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
    """Collection of issues from .chimera-lab/meta.json issues section."""

    root: List[IssueDataModel] = Field(default_factory=list)


class MilestonesCollection(RootModel):
    """Collection of milestone sets from .chimera-lab/meta.json milestones section."""

    root: Dict[str, List[MilestoneModel]] = Field(default_factory=dict)


class LabelsCollection(RootModel):
    """Collection of label sets from .chimera-lab/meta.json labels section."""

    root: Dict[str, List[LabelModel]] = Field(default_factory=dict)


# ============================================================================
# Documentation Validation Models
# ============================================================================

class ValidationIssue(BaseModel):
    """Single validation finding with severity and location."""

    model_config = ConfigDict(extra="ignore")

    severity: ValidationSeverity = Field(
        default=ValidationSeverity.ERROR,
        description="Severity level for the issue"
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
    validator: Optional[str] = Field(
        default=None,
        description="Name of the validator that generated this issue"
    )


class ValidationResult(BaseModel):
    """Aggregated validation output."""

    model_config = ConfigDict(extra="ignore")

    issues: List[ValidationIssue] = Field(default_factory=list)
    entities: List[BaseEntityValidation] = Field(
        default_factory=list,
        description="Entity-level validation summaries"
    )
    total_errors: int = Field(
        default=0,
        description="Number of error-level findings",
        ge=0
    )
    total_warnings: int = Field(
        default=0,
        description="Number of warning-level findings",
        ge=0
    )
    total_infos: int = Field(
        default=0,
        description="Number of informational findings",
        ge=0
    )

    @property
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return self.total_errors > 0

    @property
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return self.total_errors == 0

    def add_issue(self, issue: ValidationIssue) -> None:
        """Append a validation issue and update aggregate counters."""

        self.issues.append(issue)
        if issue.severity == ValidationSeverity.ERROR:
            self.total_errors += 1
        elif issue.severity == ValidationSeverity.WARNING:
            self.total_warnings += 1
        else:
            self.total_infos += 1

    def add_entity_validation(self, validation: BaseEntityValidation) -> None:
        """Attach entity-level validation and roll up its messages."""

        self.entities.append(validation)
        self.total_errors += validation.error_count
        self.total_warnings += validation.warning_count
        self.total_infos += validation.info_count
        for message in validation.messages:
            self.issues.append(
                ValidationIssue(
                    severity=message.severity,
                    check_type=validation.entity_type,
                    file_path=str(validation.source_path) if validation.source_path else validation.entity_type,
                    line_number=message.line_number,
                    message=message.message,
                    fixable=bool(message.recommendation)
                )
            )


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
