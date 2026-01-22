"""Documentation validation orchestrator.

This module provides DocsValidator, which coordinates all documentation
validators and produces a comprehensive validation report.
"""

from pathlib import Path
from typing import List, Dict, Set, Optional
from collections import defaultdict

import time

from cmrlab.core.template_config import TemplateConfig
from cmrlab.core.file_processor import UnifiedFileProcessor
from cmrlab.utils.performance import PerformanceProfiler
from cmrlab.validators import (
    TemplateFileValidator,
    SubmodulesValidator,
)
from cmrlab.validators.markdown_lint import MarkdownLintValidator
from cmrlab.validators.links import LinkValidator
from cmrlab.validators.headers import HeaderValidator
from cmrlab.validators.toc import TOCValidator
from cmrlab.validators.emoji_prefix import EmojiPrefixValidator
from cmrlab.validators.emoji_format import EmojiFormatValidator
from cmrlab.validators.strict_sections import StrictSectionValidator
from cmrlab.validators.header_emoji_rules import HeaderEmojiRulesValidator
from cmrlab.validators.ordered_lists import OrderedListValidator
from cmrlab.validators.code_block_format import CodeBlockFormatValidator
from cmrlab.validators.typed_headers import TypedHeaderValidator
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
        
        File-Centric Architecture (v0.4.0+):
        - Shared UnifiedFileProcessor for caching across all validators
        - Process each file once through relevant validators
        - Eliminate N×M file operations (validators × files)
        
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
        
        # Performance profiling (optional)
        self.profiler: Optional[PerformanceProfiler] = None
        
        # File-Centric Processing Components
        self.file_processor = UnifiedFileProcessor(self.repo_path)
        self.markdown_validators = []
        self.non_markdown_validators = []
        
        # Initialize validators with separation by file type
        self._initialize_validators()
    
    def _initialize_validators(self) -> None:
        """Initialize validators separated by file type for file-centric processing.
        
        File-Centric Architecture:
        - Markdown validators: Process .md files only
        - Non-markdown validators: Process all files or specific types
        - All validators share the same UnifiedFileProcessor instance
        
        Markdown validators (process .md files only):
        - MarkdownLintValidator: pymarkdownlnt rules
        - LinkValidator: Link validation
        - HeaderValidator: Header structure
        - TOCValidator: Table of contents
        - EmojiPrefixValidator: Emoji prefix rules
        - EmojiFormatValidator: Emoji format consistency
        - HeaderEmojiRulesValidator: Header emoji inheritance rules
        - StrictSectionValidator: Strict section rules (if enabled)
        
        Non-markdown validators (process all relevant files):
        - TemplateFileValidator: Template compliance
        - SubmodulesValidator: Submodule validation (if enabled)
        """
            
        # Initialize all validators with shared file processor
        all_validators = []
        
        # BASE: Standard markdown linting (pymarkdownlnt) - processes .md files
        markdown_lint_validator = MarkdownLintValidator(self.repo_path, self.config)
        all_validators.append(markdown_lint_validator)
        
        # Get disabled validators from settings.json if available
        disabled_validators = []
        try:
            settings_file = self.repo_path / ".chimera-lab" / "settings.json"
            if settings_file.exists():
                import json
                settings = json.loads(settings_file.read_text())
                disabled_validators = settings.get("validation", {}).get("disabled_validators", [])
        except Exception:
            pass  # Ignore errors, just use empty list
        
        # Chimera-lab markdown-specific validators - process .md files
        link_validator = LinkValidator(self.repo_path, self.config, check_external=False)
        header_validator = HeaderValidator(self.repo_path, self.config)
        toc_validator = TOCValidator(self.repo_path, self.config)
        emoji_prefix_validator = EmojiPrefixValidator(self.repo_path, self.config)
        emoji_format_validator = EmojiFormatValidator(self.repo_path, self.config)
        header_emoji_rules_validator = HeaderEmojiRulesValidator(self.repo_path, self.config)
        ordered_list_validator = OrderedListValidator(self.repo_path, self.config)
        code_block_format_validator = CodeBlockFormatValidator(self.repo_path, self.config)
        typed_header_validator = TypedHeaderValidator(self.repo_path)
        
        # Filter out disabled validators
        validator_map = {
            "LinkValidator": link_validator,
            "HeaderValidator": header_validator,
            "TOCValidator": toc_validator,
            "EmojiPrefixValidator": emoji_prefix_validator,
            "EmojiFormat": emoji_format_validator,
            "header_emoji_rules": header_emoji_rules_validator,
            "OrderedListValidator": ordered_list_validator,
            "CodeBlockFormatValidator": code_block_format_validator,
            "TypedHeaderValidator": typed_header_validator,
        }
        
        for name, validator in validator_map.items():
            if name not in disabled_validators:
                all_validators.append(validator)
        
        # Optional: Strict section validators for .md files
        if self.config.validation_rules.strict_sections.enabled:
            strict_validator = StrictSectionValidator(self.repo_path, self.config)
            all_validators.append(strict_validator)
        
        # Non-markdown validators - process specific file types or all files
        template_validator = TemplateFileValidator(self.repo_path, self.config)
        all_validators.append(template_validator)
        
        if self.config.validation_rules.submodules.enabled:
            submodules_validator = SubmodulesValidator(self.repo_path, self.config)
            all_validators.append(submodules_validator)
        
        # Separate validators by file type processing
        self.markdown_validators = [
            v for v in all_validators 
            if isinstance(v, (MarkdownLintValidator, LinkValidator, HeaderValidator,
                            TOCValidator, EmojiPrefixValidator, EmojiFormatValidator,
                            HeaderEmojiRulesValidator, StrictSectionValidator,
                            OrderedListValidator, CodeBlockFormatValidator, TypedHeaderValidator))
        ]
        
        self.non_markdown_validators = [
            v for v in all_validators
            if isinstance(v, (TemplateFileValidator, SubmodulesValidator))
        ]
    
    def enable_profiling(self) -> None:
        """Enable detailed performance profiling.
        
        Creates PerformanceProfiler instance to collect detailed metrics
        during validation operations.
        """
        self.profiler = PerformanceProfiler(self.repo_path)
    
    def validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate a single file.
        
        Args:
            file_path: Path to file to validate
            
        Returns:
            List of ValidationIssue objects for this file
        """
        issues: List[ValidationIssue] = []
        
        if not file_path.exists():
            return issues
        
        # Only validate markdown files
        if file_path.suffix != ".md":
            return issues
        
        # Get cached content
        content = self.file_processor.get_cached_content(file_path)
        if not content or self.file_processor.is_empty_or_minimal(file_path):
            return issues
        
        # Apply all markdown validators to this file
        for validator in self.markdown_validators:
            if not validator.is_enabled():
                continue
            
            try:
                # Use file-specific validation methods when available
                if hasattr(validator, 'validate_file'):
                    file_issues = validator.validate_file(file_path)
                else:
                    # Fallback: use standard validate() but filter for this file
                    all_issues = validator.validate()
                    file_issues = [i for i in all_issues if i.file_path == str(file_path)]
                
                issues.extend(file_issues)
            except Exception as e:
                # Continue with other validators even if one fails
                console.print(f"[yellow]Warning:[/yellow] Validator {validator.__class__.__name__} failed: {e}")
        
        # Apply non-markdown validators (they handle their own filtering)
        for validator in self.non_markdown_validators:
            if not validator.is_enabled():
                continue
            
            try:
                all_issues = validator.validate()
                # Filter for this specific file
                file_issues = [i for i in all_issues if i.file_path == str(file_path)]
                issues.extend(file_issues)
            except Exception:
                pass  # Silently skip if validator doesn't apply to this file
        
        return issues
    
    def validate_all(self) -> List[ValidationIssue]:
        """Run all validators using file-centric processing with optional profiling.
        
        File-Centric Architecture:
        1. Process each markdown file once through all markdown validators
        2. Process non-markdown validators separately (they handle their own files)
        3. Use shared UnifiedFileProcessor for caching
        4. Eliminate N×M file operations
        5. Optional: Collect detailed performance metrics with profiler
        
        Performance improvement expected: 40-60% over validator-centric approach.
        
        Returns:
            List of ValidationIssue objects from all validators
        """
        if self._cached_issues is not None:
            return self._cached_issues

        issues: List[ValidationIssue] = []
        self.timings = {}
        
        # Start profiling if enabled
        if self.profiler:
            self.profiler.start_operation("validation")
        
        # Check if we have any markdown files to validate
        markdown_files = self.file_processor.get_markdown_files()
        
        # Track timing for file-centric processing
        start_file_centric = time.perf_counter()
        
        # File-Centric Processing: Process each markdown file once
        for md_file in markdown_files:
            try:
                # Get cached content once per file
                content = self.file_processor.get_cached_content(md_file)
                if not content or self.file_processor.is_empty_or_minimal(md_file):
                    continue
                
                # Apply all markdown validators to this file
                for validator in self.markdown_validators:
                    if not validator.is_enabled():
                        continue
                    
                    validator_start = time.perf_counter()
                    early_exits = 0
                    errors = 0
                    
                    try:
                        # Use file-specific validation methods when available
                        if hasattr(validator, 'validate_file'):
                            file_issues = validator.validate_file(md_file)
                        else:
                            # Fallback: use standard validate() but with early exit
                            # This ensures compatibility with existing validators
                            file_issues = self._validate_single_file(validator, md_file)
                        
                        # Add validator name to issues
                        for issue in file_issues:
                            if not issue.validator:
                                issue.validator = validator.name
                        
                        issues.extend(file_issues)
                        
                    except Exception as e:
                        errors = 1
                        issues.append(
                            ValidationIssue(
                                severity="ERROR",
                                check_type="validator.execution_error",
                                file_path=str(md_file.relative_to(self.repo_path)),
                                line_number=None,
                                message=(
                                    f"Validator {validator.__class__.__name__} "
                                    f"failed on {md_file.name}: {e}"
                                ),
                                fixable=False,
                                validator=str(getattr(validator, 'name', validator.__class__.__name__)),
                            )
                        )
                    finally:
                        elapsed = time.perf_counter() - validator_start
                        validator_name = validator.__class__.__name__
                        self.timings[validator_name] = (
                            self.timings.get(validator_name, 0.0) + elapsed
                        )
                        
                        # Record profiler metrics if enabled
                        if self.profiler:
                            # Get issues for this validator from this file
                            validator_name = str(getattr(validator, 'name', validator.__class__.__name__))
                            validator_issues = [i for i in issues if i.validator == validator_name]
                            self.profiler.record_validator_metrics(
                                validator_name=validator_name,
                                files_processed=[md_file],
                                issues=validator_issues,
                                execution_time=elapsed,
                                early_exit_count=early_exits,
                                error_count=errors
                            )
            
            except Exception as e:
                # File-level error
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="file.processing_error",
                        file_path=str(md_file.relative_to(self.repo_path)),
                        line_number=None,
                        message=f"Failed to process file: {e}",
                        fixable=False,
                    )
                )
        
        file_centric_elapsed = time.perf_counter() - start_file_centric
        self.timings["file_centric_processing"] = file_centric_elapsed
        
        # Process non-markdown validators (they handle their own file discovery)
        for validator in self.non_markdown_validators:
            if not validator.is_enabled():
                continue
            
            validator_start = time.perf_counter()
            validator_errors = 0
            
            try:
                validator_issues = validator.validate()
                # Add validator name to each issue
                for issue in validator_issues:
                    if not issue.validator:
                        issue.validator = validator.name
                issues.extend(validator_issues)
                
            except Exception as e:
                validator_errors = 1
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
                        validator=validator.name,
                    )
                )
            finally:
                elapsed = time.perf_counter() - validator_start
                validator_name = validator.__class__.__name__
                self.timings[validator_name] = (
                    self.timings.get(validator_name, 0.0) + elapsed
                )
                
                # Record profiler metrics if enabled
                if self.profiler:
                    # For non-markdown validators, use empty file list since they discover their own
                    validator_issues = [i for i in issues if i.validator == validator.name]
                    self.profiler.record_validator_metrics(
                        validator_name=validator_name,
                        files_processed=[],  # They handle their own file discovery
                        issues=validator_issues,
                        execution_time=elapsed,
                        early_exit_count=0,
                        error_count=validator_errors
                    )

        self.timings["total"] = sum(self.timings.values())
        self._cached_issues = issues
        
        # Finish profiling if enabled
        if self.profiler:
            self.profiler.finish_operation()
        
        return issues
    
    def _validate_single_file(self, validator, md_file: Path) -> List[ValidationIssue]:
        """Validate single file with compatibility fallback.
        
        For validators that don't support file-specific validation,
        temporarily filter their file discovery to process only the target file.
        
        Args:
            validator: Validator instance
            md_file: Path to markdown file
            
        Returns:
            List of validation issues for this file only
        """
        # Store original get_markdown_files method
        original_method = getattr(validator, 'get_markdown_files', None)
        
        if original_method:
            # Temporarily override file discovery to return only this file
            def single_file_discovery():
                return [md_file]
            
            validator.get_markdown_files = single_file_discovery
            
            try:
                # Run validator (it will only process our single file)
                return validator.validate()
            finally:
                # Restore original method
                validator.get_markdown_files = original_method
        else:
            # Validator doesn't have get_markdown_files, use standard validate
            return validator.validate()
    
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
    
    def get_performance_report(self):
        """Get performance report if profiling is enabled.
        
        Returns:
            PerformanceReport if profiler is active, None otherwise
        """
        if self.profiler:
            return self.profiler.get_latest_report()
        return None
    
    def print_performance_summary(self) -> None:
        """Print performance summary if profiling is enabled."""
        report = self.get_performance_report()
        if report:
            self.profiler.print_summary(report)
