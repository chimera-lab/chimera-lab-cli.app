"""Type models and validation utilities for chimera-lab-cli.

Exports:
- Metadata models: MetaModel, SettingsModel, IssueDataModel, MilestoneModel, LabelModel
- Collections: IssuesCollection, MilestonesCollection, LabelsCollection
- Validation models: ValidationIssue, ValidationResult
- Repository models: RepoModel
- Validators: MetadataValidator
"""

from cmrlab.types.validation import (
    MetaModel,
    SettingsModel,
    IssueDataModel,
    MilestoneModel,
    LabelModel,
    IssuesCollection,
    MilestonesCollection,
    LabelsCollection,
    ValidationIssue,
    ValidationResult,
    TemplateVariable,
    TemplateFile,
    TemplateManifest,
)
from cmrlab.types.repository import RepoModel
from cmrlab.types.issues import IssueModel, IssueCollection
from cmrlab.types.milestones import MilestoneModel as GithubMilestoneModel
from cmrlab.types.labels import LabelModel as GithubLabelModel

__all__ = [
    # Metadata models
    "MetaModel",
    "SettingsModel",
    "IssueDataModel",
    "MilestoneModel",
    "LabelModel",
    # Collections
    "IssuesCollection",
    "MilestonesCollection",
    "LabelsCollection",
    # Validation
    "ValidationIssue",
    "ValidationResult",
    # Template Models
    "TemplateVariable",
    "TemplateFile",
    "TemplateManifest",
    # Repository
    "RepoModel",
    "IssueModel",
    "IssueCollection",
]
