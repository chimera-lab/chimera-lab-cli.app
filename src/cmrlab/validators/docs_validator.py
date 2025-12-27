"""Documentation validation orchestrator.

This module provides DocsValidator, which coordinates all documentation
validators and produces a comprehensive validation report.
"""

from pathlib import Path
from typing import List, Dict, Optional
from collections import defaultdict

import time

from cmrlab.core.template_config import TemplateConfig
from cmrlab.validators import (
    LinkValidator,
    HeaderValidator,
    TOCValidator,
    MarkdownValidator,
    TemplateFileValidator,
    SubmodulesValidator,
)
from cmrlab.types.validation import ValidationIssue


class DocsValidator:
    """Orchestrates all documentation validators for comprehensive checking.
    
    This class manages all individual validators (link, header, TOC, markdown,
    template file) and combines their results into a single validation report.
    Each validator respects template-specific rules loaded from TemplateConfig.
    
    Attributes:
        repo_path: Absolute path to repository being validated
        config: Template configuration with validation rules
        validators: List of validators to run
    
    Example usage:
    
        validator = DocsValidator(Path('./my-repo'))
        issues = validator.validate_all()
        
        print(f"Found {len(issues)} issues:")
        for issue in issues:
            print(f"  {issue.severity}: {issue.message}")
    """
    
    def __init__(self, repo_path: Path):
        """Initialize DocsValidator with repository path.
        
        Args:
            repo_path: Absolute path to repository root
        
        Raises:
            ValueError: If repo_path does not exist
        """
        self.repo_path = repo_path.resolve()
        
        if not self.repo_path.exists():
            raise ValueError(f"Repository path does not exist: {repo_path}")
        
        self.config = TemplateConfig(self.repo_path)
        self.timings = {}
        self._cached_issues: list[ValidationIssue] | None = None
        
        # Initialize all validators
        self.validators = self._initialize_validators()
    
    def _initialize_validators(self) -> List:
        """Initialize all validators with current config.
        
        Returns:
            List of initialized validator instances
        """
        validators = []
        
        # Add validators in order of priority
        validators.append(
            TemplateFileValidator(self.repo_path, self.config)
        )
        if self.config.validation_rules.submodules.enabled:
            validators.append(
                SubmodulesValidator(self.repo_path, self.config)
            )
        validators.append(
            LinkValidator(self.repo_path, self.config, check_external=False)
        )
        validators.append(
            HeaderValidator(self.repo_path, self.config)
        )
        validators.append(
            TOCValidator(self.repo_path, self.config)
        )
        validators.append(
            MarkdownValidator(self.repo_path, self.config)
        )
        
        return validators
    
    def validate_all(self) -> List[ValidationIssue]:
        """Run all validators and return combined results.
        
        Returns:
            List of ValidationIssue objects from all validators
        """
        if self._cached_issues is not None:
            return self._cached_issues

        issues: List[ValidationIssue] = []
        self.timings = {}
        for validator in self.validators:
            if not validator.is_enabled():
                continue
            start = time.perf_counter()
            try:
                validator_issues = validator.validate()
                issues.extend(validator_issues)
            except Exception as e:
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="validator.execution_error",
                        file_path="<internal>",
                        line_number=None,
                        message=(
                            f"Validator {validator.__class__.__name__} "
                            f"failed: {e}"
                        ),
                        fixable=False,
                    )
                )
            finally:
                elapsed = time.perf_counter() - start
                self.timings[validator.__class__.__name__] = (
                    self.timings.get(validator.__class__.__name__, 0.0)
                    + elapsed
                )

        self.timings["total"] = sum(self.timings.values())
        self._cached_issues = issues
        return issues
    
    def validate_by_type(self) -> Dict[str, List[ValidationIssue]]:
        """Get validation results grouped by check type.
        
        Returns:
            Dictionary mapping check_type to list of issues
        """
        issues = self.validate_all()
        grouped: Dict[str, List[ValidationIssue]] = defaultdict(list)
        
        for issue in issues:
            grouped[issue.check_type].append(issue)
        
        return dict(grouped)
    
    def validate_by_file(self) -> Dict[str, List[ValidationIssue]]:
        """Get validation results grouped by file path.
        
        Returns:
            Dictionary mapping file_path to list of issues
        """
        issues = self.validate_all()
        grouped: Dict[str, List[ValidationIssue]] = defaultdict(list)
        
        for issue in issues:
            grouped[issue.file_path].append(issue)
        
        return dict(grouped)
    
    def validate_by_severity(self) -> Dict[str, List[ValidationIssue]]:
        """Get validation results grouped by severity.
        
        Returns:
            Dictionary mapping severity to list of issues
            ('ERROR', 'WARNING', 'INFO')
        """
        issues = self.validate_all()
        grouped: Dict[str, List[ValidationIssue]] = defaultdict(list)
        
        for issue in issues:
            grouped[issue.severity].append(issue)
        
        return dict(grouped)
    
    def get_summary(self) -> Dict[str, int]:
        """Get summary statistics of validation results.
        
        Returns:
            Dictionary with counts:
            {
                'total': int,
                'errors': int,
                'warnings': int,
                'infos': int,
                'files_with_issues': int,
                'check_types': int
            }
        """
        issues = self.validate_all()
        by_severity = self.validate_by_severity()
        by_file = self.validate_by_file()
        by_type = self.validate_by_type()
        
        return {
            'total': len(issues),
            'errors': len(by_severity.get('ERROR', [])),
            'warnings': len(by_severity.get('WARNING', [])),
            'infos': len(by_severity.get('INFO', [])),
            'files_with_issues': len(by_file),
            'check_types': len(by_type),
            'template': self.config.template_name,
        }
    
    def has_errors(self) -> bool:
        """Check if validation found any errors.
        
        Returns:
            True if there are any ERROR severity issues
        """
        by_severity = self.validate_by_severity()
        return len(by_severity.get('ERROR', [])) > 0
    
    def has_warnings(self) -> bool:
        """Check if validation found any warnings.
        
        Returns:
            True if there are any WARNING severity issues
        """
        by_severity = self.validate_by_severity()
        return len(by_severity.get('WARNING', [])) > 0
