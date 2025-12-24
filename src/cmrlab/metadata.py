"""Metadata validation utilities for .chimera-lab files.

Provides helpers for loading, validating, and reporting errors from:
- meta.json
- settings.json
- issues.json
- milestones.json
- labels.json
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union

from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from cmrlab.types.validation import (
    MetaModel,
    SettingsModel,
    IssueDataModel,
    MilestoneModel,
    LabelModel,
    ValidationIssue,
    ValidationResult,
)


console = Console()


class MetadataValidator:
    """Validates .chimera-lab metadata files with Rich error reporting."""

    @staticmethod
    def load_meta(path: Path) -> Tuple[Optional[MetaModel], List[ValidationIssue]]:
        """Load and validate meta.json from .chimera-lab directory.

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            Tuple of (validated MetaModel or None, list of validation issues)
        """
        return MetadataValidator._load_json_file(
            path,
            "meta.json",
            MetaModel,
            "Repository metadata"
        )

    @staticmethod
    def load_settings(path: Path) -> Tuple[Optional[SettingsModel], List[ValidationIssue]]:
        """Load and validate settings.json from .chimera-lab directory.

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            Tuple of (validated SettingsModel or None, list of validation issues)
        """
        return MetadataValidator._load_json_file(
            path,
            "settings.json",
            SettingsModel,
            "Repository settings"
        )

    @staticmethod
    def load_issues(path: Path) -> Tuple[Optional[List[IssueDataModel]], List[ValidationIssue]]:
        """Load and validate issues.json from .chimera-lab directory.

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            Tuple of (list of IssueDataModel or None, list of validation issues)
        """
        issues, validation_issues = MetadataValidator._load_json_file(
            path,
            "issues.json",
            list,  # type: ignore
            "Issue data"
        )
        
        # Validate each issue if list was loaded
        if issues is not None:
            validated_issues: List[IssueDataModel] = []
            for idx, issue_data in enumerate(issues):
                try:
                    validated_issues.append(IssueDataModel.model_validate(issue_data))
                except ValidationError as e:
                    validation_issues.append(
                        ValidationIssue(
                            severity="ERROR",
                            check_type="METADATA",
                            file_path=str(path / ".chimera-lab" / "issues.json"),
                            line_number=idx + 1,
                            message=f"Invalid issue at index {idx}: {e.error_count()} errors",
                            fixable=False
                        )
                    )
            return validated_issues if validated_issues else None, validation_issues
        
        return issues, validation_issues

    @staticmethod
    def load_milestones(path: Path) -> Tuple[Optional[Dict[str, List[MilestoneModel]]], List[ValidationIssue]]:
        """Load and validate milestones.json from .chimera-lab directory.
        
        Supports two formats:
        1. Dict[str, List[MilestoneModel]] - Named sets of milestones
        2. List[MilestoneModel] - Simple list (will be stored under "default" key)

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            Tuple of (dict of milestone sets or None, list of validation issues)
        """
        milestones_data, validation_issues = MetadataValidator._load_json_file(
            path,
            "milestones.json",
            (dict, list),  # type: ignore
            "Milestone data"
        )
        
        if milestones_data is None:
            return None, validation_issues
        
        # Convert list format to dict format
        if isinstance(milestones_data, list):
            milestones_data = {"default": milestones_data}
        
        # Validate each milestone set
        validated_milestones: Dict[str, List[MilestoneModel]] = {}
        for set_name, milestone_list in milestones_data.items():
            validated_set: List[MilestoneModel] = []
            if not isinstance(milestone_list, list):
                validation_issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="METADATA",
                        file_path=str(path / ".chimera-lab" / "milestones.json"),
                        message=f"Milestone set '{set_name}' is not a list",
                        fixable=False
                    )
                )
                continue
            
            for idx, milestone_data in enumerate(milestone_list):
                try:
                    validated_set.append(MilestoneModel.model_validate(milestone_data))
                except ValidationError as e:
                    validation_issues.append(
                        ValidationIssue(
                            severity="ERROR",
                            check_type="METADATA",
                            file_path=str(path / ".chimera-lab" / "milestones.json"),
                            message=f"Invalid milestone in set '{set_name}' at index {idx}: {str(e)[:100]}",
                            fixable=False
                        )
                    )
            
            if validated_set:
                validated_milestones[set_name] = validated_set
        
        return validated_milestones if validated_milestones else None, validation_issues

    @staticmethod
    def load_labels(path: Path) -> Tuple[Optional[Dict[str, List[LabelModel]]], List[ValidationIssue]]:
        """Load and validate labels.json from .chimera-lab directory.
        
        Supports two formats:
        1. Dict[str, List[LabelModel]] - Named sets of labels
        2. List[LabelModel] - Simple list (will be stored under "default" key)

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            Tuple of (dict of label sets or None, list of validation issues)
        """
        labels_data, validation_issues = MetadataValidator._load_json_file(
            path,
            "labels.json",
            (dict, list),  # type: ignore
            "Label data"
        )
        
        if labels_data is None:
            return None, validation_issues
        
        # Convert list format to dict format
        if isinstance(labels_data, list):
            labels_data = {"default": labels_data}
        
        # Validate each label set
        validated_labels: Dict[str, List[LabelModel]] = {}
        for set_name, label_list in labels_data.items():
            validated_set: List[LabelModel] = []
            if not isinstance(label_list, list):
                validation_issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="METADATA",
                        file_path=str(path / ".chimera-lab" / "labels.json"),
                        message=f"Label set '{set_name}' is not a list",
                        fixable=False
                    )
                )
                continue
            
            for idx, label_data in enumerate(label_list):
                try:
                    validated_set.append(LabelModel.model_validate(label_data))
                except ValidationError as e:
                    validation_issues.append(
                        ValidationIssue(
                            severity="ERROR",
                            check_type="METADATA",
                            file_path=str(path / ".chimera-lab" / "labels.json"),
                            message=f"Invalid label in set '{set_name}' at index {idx}: {str(e)[:100]}",
                            fixable=False
                        )
                    )
            
            if validated_set:
                validated_labels[set_name] = validated_set
        
        return validated_labels if validated_labels else None, validation_issues

    @staticmethod
    def validate_all(path: Path) -> ValidationResult:
        """Validate all .chimera-lab metadata files.

        Args:
            path: Path to repository or .chimera-lab directory

        Returns:
            ValidationResult with all issues aggregated
        """
        all_issues: List[ValidationIssue] = []
        
        # Load all metadata files
        _, meta_issues = MetadataValidator.load_meta(path)
        all_issues.extend(meta_issues)
        
        _, settings_issues = MetadataValidator.load_settings(path)
        all_issues.extend(settings_issues)
        
        _, issues_issues = MetadataValidator.load_issues(path)
        all_issues.extend(issues_issues)
        
        _, milestones_issues = MetadataValidator.load_milestones(path)
        all_issues.extend(milestones_issues)
        
        _, labels_issues = MetadataValidator.load_labels(path)
        all_issues.extend(labels_issues)
        
        # Aggregate by severity
        errors = [i for i in all_issues if i.severity == "ERROR"]
        warnings = [i for i in all_issues if i.severity == "WARNING"]
        infos = [i for i in all_issues if i.severity == "INFO"]
        
        return ValidationResult(
            issues=all_issues,
            total_errors=len(errors),
            total_warnings=len(warnings),
            total_infos=len(infos)
        )

    @staticmethod
    def report_result(result: ValidationResult, verbose: bool = False) -> None:
        """Print validation result with Rich formatting.

        Args:
            result: ValidationResult to report
            verbose: If True, show all issues; if False, show errors only
        """
        if not result.issues:
            console.print("[green]✓[/green] All metadata files are valid")
            return
        
        # Filter issues based on verbosity
        issues_to_show = result.issues
        if not verbose:
            issues_to_show = [i for i in result.issues if i.severity == "ERROR"]
        
        # Create table
        table = Table(title="Metadata Validation Results", show_header=True)
        table.add_column("File", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Severity", style="yellow")
        table.add_column("Message", style="white")
        
        for issue in issues_to_show:
            # Color severity
            if issue.severity == "ERROR":
                severity_str = "[red]ERROR[/red]"
            elif issue.severity == "WARNING":
                severity_str = "[yellow]WARNING[/yellow]"
            else:
                severity_str = "[cyan]INFO[/cyan]"
            
            # Format file with line number if available
            file_str = issue.file_path
            if issue.line_number:
                file_str = f"{file_str}:{issue.line_number}"
            
            table.add_row(file_str, issue.check_type, severity_str, issue.message)
        
        console.print(table)
        
        # Print summary
        summary = f"Found: {result.total_errors} error(s), {result.total_warnings} warning(s), {result.total_infos} info(s)"
        if result.has_errors:
            console.print(f"[red]{summary}[/red]")
        elif result.total_warnings > 0:
            console.print(f"[yellow]{summary}[/yellow]")
        else:
            console.print(f"[green]{summary}[/green]")

    @staticmethod
    def _load_json_file(
        path: Path,
        filename: str,
        model_class: Any,
        description: str
    ) -> Tuple[Optional[Any], List[ValidationIssue]]:
        """Load and validate a JSON file.

        Args:
            path: Path to repository or .chimera-lab directory
            filename: Name of the file to load
            model_class: Pydantic model class for validation
            description: Human-friendly description for error messages

        Returns:
            Tuple of (validated model or None, list of validation issues)
        """
        issues: List[ValidationIssue] = []
        
        # Resolve path
        chimera_path = path / ".chimera-lab" if not path.name == ".chimera-lab" else path
        file_path = chimera_path / filename
        
        # Check if file exists
        if not file_path.exists():
            return None, issues  # File not found is not an error
        
        # Load JSON
        try:
            with open(file_path, "r") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="METADATA",
                    file_path=str(file_path),
                    line_number=e.lineno,
                    message=f"Invalid JSON: {e.msg}",
                    fixable=False
                )
            )
            return None, issues
        except Exception as e:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    check_type="METADATA",
                    file_path=str(file_path),
                    message=f"Failed to read file: {str(e)}",
                    fixable=False
                )
            )
            return None, issues
        
        # Validate with model
        if model_class in (MetaModel, SettingsModel):
            try:
                validated = model_class.model_validate(data)
                return validated, issues
            except ValidationError as e:
                for error in e.errors():
                    issues.append(
                        ValidationIssue(
                            severity="ERROR",
                            check_type="METADATA",
                            file_path=str(file_path),
                            message=f"{'.'.join(str(x) for x in error['loc'])}: {error['msg']}",
                            fixable=False
                        )
                    )
                return None, issues
        else:
            # For list/dict types, return raw data
            return data, issues
