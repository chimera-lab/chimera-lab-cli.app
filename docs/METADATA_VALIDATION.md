# Metadata Validation System

## :book: Table of Contents

- [Metadata Validation System](#metadata-validation-system)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [:building\_construction: Architecture](#building_construction-architecture)
    - [Pydantic Models (`src/cmrlab/types/validation.py`)](#pydantic-models-srccmrlabtypesvalidationpy)
    - [Validation Utilities (`src/cmrlab/metadata.py`)](#validation-utilities-srccmrlabmetadatapy)
  - [Model Details](#model-details)
    - [MetaModel (meta.json)](#metamodel-metajson)
    - [:gear: SettingsModel (settings.json)](#gear-settingsmodel-settingsjson)
    - [:warning: IssueDataModel (issues.json)](#warning-issuedatamodel-issuesjson)
    - [MilestoneModel (milestones.json)](#milestonemodel-milestonesjson)
    - [LabelModel (labels.json)](#labelmodel-labelsjson)
  - [ValidationIssue & ValidationResult](#validationissue-validationresult)
    - [ValidationIssue](#validationissue)
    - [ValidationResult](#validationresult)
  - [:bulb: Integration Examples](#bulb-integration-examples)
    - [:books: Integration with docs check command](#books-integration-with-docs-check-command)
    - [Bulk organization validation](#bulk-organization-validation)
    - [Custom validation pipeline](#custom-validation-pipeline)
  - [:test\_tube: Testing](#test_tube-testing)
  - [:electric\_plug: API Reference](#electric_plug-api-reference)
    - [MetadataValidator](#metadatavalidator)
  - [Error Handling](#error-handling)
    - [JSON Parsing Errors](#json-parsing-errors)
    - [Validation Errors](#validation-errors)
    - [Missing Files](#missing-files)
  - [Future Enhancements](#future-enhancements)
  - [See Also](#see-also)

## :book: Table of content

- [Table of content](#table-of-content)
- [Metadata Validation System](#metadata-validation-system)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [:building_construction: Architecture](#buildingconstruction-architecture)
    - [Pydantic Models (`src/cmrlab/types/validation.py`)](#pydantic-models-srccmrlabtypesvalidationpy)
    - [Validation Utilities (`src/cmrlab/metadata.py`)](#validation-utilities-srccmrlabmetadatapy)
  - [Model Details](#model-details)
    - [MetaModel (meta.json)](#metamodel-metajson)
    - [:gear: SettingsModel (settings.json)](#gear-settingsmodel-settingsjson)
    - [:warning: IssueDataModel (issues.json)](#warning-issuedatamodel-issuesjson)
    - [MilestoneModel (milestones.json)](#milestonemodel-milestonesjson)
    - [LabelModel (labels.json)](#labelmodel-labelsjson)
  - [ValidationIssue & ValidationResult](#validationissue-validationresult)
    - [ValidationIssue](#validationissue)
    - [ValidationResult](#validationresult)
  - [:bulb: Integration Examples](#bulb-integration-examples)
    - [:books: Integration with docs check command](#books-integration-with-docs-check-command)
    - [Bulk organization validation](#bulk-organization-validation)
    - [Custom validation pipeline](#custom-validation-pipeline)
  - [:test_tube: Testing](#testtube-testing)
  - [:electric_plug: API Reference](#electricplug-api-reference)
    - [MetadataValidator](#metadatavalidator)
  - [Error Handling](#error-handling)
    - [JSON Parsing Errors](#json-parsing-errors)
    - [Validation Errors](#validation-errors)
    - [Missing Files](#missing-files)
  - [Future Enhancements](#future-enhancements)
  - [See Also](#see-also)

## :book: Table of content

- [Table of content](#table-of-content)
- [Overview](#overview)
- [Architecture](#architecture)
  - [Pydantic Models (`src/cmrlab/types/validation.py`)](#pydantic-models-srccmrlabtypesvalidationpy)
  - [Validation Utilities (`src/cmrlab/metadata.py`)](#validation-utilities-srccmrlabmetadatapy)
- [Model Details](#model-details)
  - [MetaModel (meta.json)](#metamodel-metajson)
  - [SettingsModel (settings.json)](#settingsmodel-settingsjson)
  - [IssueDataModel (issues.json)](#issuedatamodel-issuesjson)
  - [MilestoneModel (milestones.json)](#milestonemodel-milestonesjson)
  - [LabelModel (labels.json)](#labelmodel-labelsjson)
- [ValidationIssue & ValidationResult](#validationissue-validationresult)
  - [ValidationIssue](#validationissue)
  - [ValidationResult](#validationresult)
- [Integration Examples](#integration-examples)
  - [Integration with docs check command](#integration-with-docs-check-command)
  - [Bulk organization validation](#bulk-organization-validation)
  - [Custom validation pipeline](#custom-validation-pipeline)
- [Testing](#testing)
- [API Reference](#api-reference)
  - [MetadataValidator](#metadatavalidator)
- [Error Handling](#error-handling)
  - [JSON Parsing Errors](#json-parsing-errors)
  - [Validation Errors](#validation-errors)
  - [Missing Files](#missing-files)
- [Future Enhancements](#future-enhancements)
- [See Also](#see-also)

## :clipboard: Overview

The metadata validation system provides Pydantic v2 models and validation utilities for all `.chimera-lab/` metadata files used in chimera-lab-cli.

**Files & Models**:

- `meta.json` → `MetaModel`
- `settings.json` → `SettingsModel`
- `issues.json` → `IssueDataModel` (list)
- `milestones.json` → `MilestoneModel` (nested by set)
- `labels.json` → `LabelModel` (nested by set)

______________________________________________________________________

## :building_construction: Architecture

### Pydantic Models (`src/cmrlab/types/validation.py`)

All models use Pydantic v2 with:

- `ConfigDict(extra="ignore")` - Unknown fields silently ignored
- Field validators for complex logic
- JSON schema examples for documentation
- Type hints (100% coverage)

**Example**: Loading and validating metadata

```python
from pathlib import Path
from cmrlab.types.validation import MetaModel
import json

meta_path = Path("repo/.chimera-lab/meta.json")
data = json.loads(meta_path.read_text())

## Validate and catch errors

try:
    meta = MetaModel.model_validate(data)
    print(f"Description: {meta.description}")
except ValidationError as e:
    print(f"Invalid metadata: {e}")
```

### Validation Utilities (`src/cmrlab/metadata.py`)

`MetadataValidator` class provides:

- **Load methods**: `load_meta()`, `load_settings()`, `load_issues()`, `load_milestones()`, `load_labels()`
- **Validation method**: `validate_all()` - validates all files in one call
- **Reporting**: `report_result()` - Rich-formatted error output

Each load method returns `Tuple[Model|None, List[ValidationIssue]]`:

- **Model**: Validated data or None if file missing/invalid
- **ValidationIssue list**: All problems found during validation

**Example**: Validating all metadata

```python
from pathlib import Path
from cmrlab.metadata import MetadataValidator

repo_path = Path("repo")

## Validate all files at once

result = MetadataValidator.validate_all(repo_path)

## Check for errors

if result.has_errors:
    print(f"Found {result.total_errors} errors")
    MetadataValidator.report_result(result, verbose=True)
else:
    print("All metadata is valid!")
```

______________________________________________________________________

## Model Details

### MetaModel (meta.json)

Repository metadata with optional fields:

```json
{
  "description": "CLI tool for managing chimera-lab",
  "tags": ["cli", "automation"],
  "authors": ["Alice", "Bob"],
  "version": "0.1.0",
  "homepage": "https://chimera-lab.org",
  "repository": "https://github.com/chimera-lab/cli",
  "license": "MIT"
}
```

**Fields**:

- `description` (str, optional): Repository description
- `tags` (list[str], default=[]): Keywords/categories
- `authors` (list[str], default=[]): Maintainers
- `version` (str, optional): Current version
- `homepage` (str, optional): Homepage URL
- `repository` (str, optional): Repository URL
- `license` (str, optional): License type

### :gear: SettingsModel (settings.json)

Repository configuration:

```json
{
  "visibility": "public",
  "default_branch": "main",
  "protect_main": true,
  "auto_merge": false,
  "delete_head_on_merge": true,
  "allow_force_pushes": false
}
```

**Fields**:

- `visibility` (str, default="public"): public or private
- `default_branch` (str, default="main"): Default branch
- `protect_main` (bool, default=False): Require status checks
- `auto_merge` (bool, default=False): Enable auto-merge
- `delete_head_on_merge` (bool, default=True): Delete branch after merge
- `allow_force_pushes` (bool, default=False): Allow force pushes

### :warning: IssueDataModel (issues.json)

Issue data for synchronization:

```json
[
  {
    "id": 1,
    "title": "Implement feature X",
    "milestone": "1 - Planning",
    "estimate_hours": 16
  }
]
```

**Fields**:

- `id` (int, required): Issue ID
- `title` (str, required): Issue title
- `milestone` (str, optional): Associated milestone
- `estimate_hours` (int, optional): Hours estimate (non-negative)

**Validation**:

- `estimate_hours` must be >= 0 if provided

### MilestoneModel (milestones.json)

Release milestones organized by sets:

```json
{
  "default": [
    {
      "title": "1 - Planning",
      "description": "Define direction",
      "due_on": "2025-03-31",
      "state": "open"
    }
  ]
}
```

**Fields**:

- `title` (str, required): Milestone title
- `description` (str, optional): Description
- `due_on` (str, optional): Due date (ISO format YYYY-MM-DD)
- `state` (str, default="open"): open or closed

### LabelModel (labels.json)

Issue labels organized by sets:

```json
{
  "default": [
    {
      "name": "bug",
      "description": "Something isn't working",
      "color": "d73a4a"
    }
  ]
}
```

**Fields**:

- `name` (str, required): Label name
- `description` (str, optional): Description
- `color` (str, optional): Hex color (normalized to lowercase, # optional)

**Validation**:

- `color` must be valid 6-digit hex (e.g., "d73a4a" or "#d73a4a")

______________________________________________________________________

## ValidationIssue & ValidationResult

### ValidationIssue

Single validation problem:

```python
ValidationIssue(
    severity="ERROR",          # ERROR, WARNING, INFO
    check_type="METADATA",     # Category (README, LINK, DOCSTRING, etc.)
    file_path="/path/to/file",
    line_number=5,             # Optional
    message="Invalid color hex code",
    fixable=False              # Can be auto-fixed?
)
```

### ValidationResult

Aggregated validation results:

```python
result = MetadataValidator.validate_all(repo_path)

## :bar_chart: Check status

if result.has_errors:
    print(f"Found {result.total_errors} errors")

if result.is_valid:
    print("All valid!")

## :warning: List issues

for issue in result.issues:
    print(f"{issue.severity}: {issue.message}")

## Report with Rich formatting

MetadataValidator.report_result(result, verbose=True)
```

______________________________________________________________________

## :bulb: Integration Examples

### :books: Integration with docs check command

```python
from pathlib import Path
from cmrlab.metadata import MetadataValidator
from cmrlab.types.validation import ValidationResult

def check_docs(repo_path: Path, strict: bool = False) -> ValidationResult:
    """Check documentation and metadata."""
    
    # Validate metadata files
    result = MetadataValidator.validate_all(repo_path)
    
    # [Future] Add README checks
    # [Future] Add docstring checks
    # [Future] Add link checks
    
    return result
```

### Bulk organization validation

```python
from cmrlab.walker import Walker
from cmrlab.metadata import MetadataValidator

def validate_organization(org_path: Path) -> dict:
    """Validate all repos in organization."""
    
    walker = Walker(org_path)
    repos = walker.discover_repositories()
    
    results = {}
    for repo_name, repo_path in repos.items():
        result = MetadataValidator.validate_all(repo_path)
        results[repo_name] = result
    
    return results
```

### Custom validation pipeline

```python
from cmrlab.metadata import MetadataValidator
from cmrlab.types.validation import ValidationIssue

def custom_validate(repo_path: Path) -> ValidationResult:
    """Custom validation with additional checks."""
    
    # Load metadata
    meta, meta_issues = MetadataValidator.load_meta(repo_path)
    issues = meta_issues.copy()
    
    # Custom check: require description
    if meta is None or not meta.description:
        issues.append(
            ValidationIssue(
                severity="ERROR",
                check_type="METADATA",
                file_path=str(repo_path / ".chimera-lab" / "meta.json"),
                message="Repository must have a description",
                fixable=False
            )
        )
    
    # Custom check: require version
    if meta and not meta.version:
        issues.append(
            ValidationIssue(
                severity="WARNING",
                check_type="METADATA",
                file_path=str(repo_path / ".chimera-lab" / "meta.json"),
                message="Consider adding a version to metadata",
                fixable=False
            )
        )
    
    # Aggregate
    errors = [i for i in issues if i.severity == "ERROR"]
    warnings = [i for i in issues if i.severity == "WARNING"]
    
    return ValidationResult(
        issues=issues,
        total_errors=len(errors),
        total_warnings=len(warnings),
        total_infos=0
    )
```

______________________________________________________________________

## :test_tube: Testing

Comprehensive test suite in `test.repository/test_metadata_validation.py`:

**Test Classes**:

- `TestMetaModel` - MetaModel validation
- `TestSettingsModel` - SettingsModel validation
- `TestIssueDataModel` - Issue validation
- `TestMilestoneModel` - Milestone validation
- `TestLabelModel` - Label validation
- `TestMetadataValidator` - Load/validate methods
- `TestMetadataIntegration` - Real-world scenarios

**Run Tests**:

```bash

## :test_tube: Run all metadata validation tests

pytest test.repository/test_metadata_validation.py -v

## Run specific test class

pytest test.repository/test_metadata_validation.py::TestLabelModel -v

## Run with coverage

pytest test.repository/test_metadata_validation.py --cov=cmrlab.metadata
```

______________________________________________________________________

## :electric_plug: API Reference

### MetadataValidator

```python
class MetadataValidator:
    @staticmethod
    def load_meta(path: Path) -> Tuple[Optional[MetaModel], List[ValidationIssue]]:
        """Load and validate meta.json."""
    
    @staticmethod
    def load_settings(path: Path) -> Tuple[Optional[SettingsModel], List[ValidationIssue]]:
        """Load and validate settings.json."""
    
    @staticmethod
    def load_issues(path: Path) -> Tuple[Optional[List[IssueDataModel]], List[ValidationIssue]]:
        """Load and validate issues.json."""
    
    @staticmethod
    def load_milestones(path: Path) -> Tuple[Optional[Dict[str, List[MilestoneModel]]], List[ValidationIssue]]:
        """Load and validate milestones.json."""
    
    @staticmethod
    def load_labels(path: Path) -> Tuple[Optional[Dict[str, List[LabelModel]]], List[ValidationIssue]]:
        """Load and validate labels.json."""
    
    @staticmethod
    def validate_all(path: Path) -> ValidationResult:
        """Validate all metadata files."""
    
    @staticmethod
    def report_result(result: ValidationResult, verbose: bool = False) -> None:
        """Print Rich-formatted validation report."""
```

______________________________________________________________________

## Error Handling

### JSON Parsing Errors

```python

## Invalid JSON is caught with line number

meta, issues = MetadataValidator.load_meta(repo_path)

## :warning: issues[0].message: "Invalid JSON: Expecting value: line 5 column 3"

## :warning: issues[0].line_number: 5

```

### Validation Errors

```python

## Pydantic validation errors are detailed

try:
    IssueDataModel.model_validate({"id": 1, "estimate_hours": -5})
except ValidationError as e:
    # e.errors()[0]["msg"] = "estimate_hours must be non-negative"
```

### Missing Files

```python

## Missing files don't produce errors (optional)

meta, issues = MetadataValidator.load_meta(repo_path)

## If meta.json doesn't exist:

## meta is None

## :warning: issues is [] (empty list)

```

______________________________________________________________________

## Future Enhancements

1. **Schema Generation**: Auto-generate JSON schemas from models
1. **Migration Tools**: Helpers for upgrading metadata file versions
1. **Defaults**: Support for default metadata files in org root
1. **Caching**: Optional metadata caching with TTL
1. **Dry-run**: Preview changes before writing metadata files
1. **Transformation**: Tools to transform between formats (JSON/YAML)

______________________________________________________________________

## See Also

- [CODE_STANDARDS.md](CODE_STANDARDS.md) - Type hints and Pydantic patterns
- [ROADMAP.md](ROADMAP.md) - Task #70 specification
- [Pydantic v2 Docs](https://docs.pydantic.dev/latest/)
