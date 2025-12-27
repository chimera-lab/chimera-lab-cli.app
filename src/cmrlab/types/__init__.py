"""Type models and validation utilities for chimera-lab-cli.

Exports:
- Metadata models: MetaModel, SettingsModel, IssueDataModel, MilestoneModel, LabelModel
- Collections: IssuesCollection, MilestonesCollection, LabelsCollection
- Validation models: ValidationSeverity, ValidationMessage, BaseEntityValidation, IssueValidation,
  MilestoneValidation, LabelValidation, ConfigValidation, DocumentValidation, ValidationIssue,
  ValidationResult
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
    ValidationSeverity,
    ValidationMessage,
    BaseEntityValidation,
    IssueValidation,
    MilestoneValidation,
    LabelValidation,
    ConfigValidation,
    DocumentValidation,
    ConfigScope,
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
from cmrlab.types.template_rules import (
    ValidationRules,
    HeaderRules,
    LinkRules,
    TOCRules,
    MarkdownRules,
    TemplateFileRules,
    SubmoduleRules,
)
from cmrlab.types.service_models import (
    TemplateDetectionResult,
    MarkdownStructureReport,
    FileHeaderReport,
    GitCommandResult,
    RepoInitResult,
    OrgStatsResult,
)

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
    "ValidationSeverity",
    "ValidationMessage",
    "BaseEntityValidation",
    "IssueValidation",
    "MilestoneValidation",
    "LabelValidation",
    "ConfigValidation",
    "DocumentValidation",
    "ConfigScope",
    "ValidationIssue",
    "ValidationResult",
    # Template Models
    "TemplateVariable",
    "TemplateFile",
    "TemplateManifest",
    # Template Rules
    "ValidationRules",
    "HeaderRules",
    "LinkRules",
    "TOCRules",
    "MarkdownRules",
    "TemplateFileRules",
    "SubmoduleRules",
    # Repository
    "RepoModel",
    "IssueModel",
    "IssueCollection",
    # Service Models
    "TemplateDetectionResult",
    "MarkdownStructureReport",
    "FileHeaderReport",
    "GitCommandResult",
    "RepoInitResult",
    "OrgStatsResult",
]
