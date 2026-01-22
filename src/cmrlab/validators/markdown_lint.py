"""Wrapper for pymarkdownlnt markdown linter.

This validator integrates pymarkdownlnt (Python markdown linter) to provide
comprehensive markdown formatting validation with 47+ rules including:
- MD001: Header increment
- MD004: List marker consistency  
- MD009: Trailing spaces
- MD022: Headers surrounded by blank lines
- MD024: Duplicate headers
- MD025: Single H1
- MD032: Lists surrounded by blank lines
- MD051: Broken link fragments
- And 40+ more rules

The validator uses PyMarkdownApi directly (no subprocess overhead) and converts
scan failures to ValidationIssue format for unified reporting.
"""

from pathlib import Path
from typing import List, Dict, Optional
import io
import tempfile

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue
from cmrlab.core.file_processor import UnifiedFileProcessor

try:
    from pymarkdown.api import PyMarkdownApi
    PYMARKDOWNLNT_AVAILABLE = True
except ImportError:
    PYMARKDOWNLNT_AVAILABLE = False


class MarkdownLintValidator(BaseValidator):
    """Validates markdown formatting using pymarkdownlnt.
    
    Optimizations:
    - Shared PyMarkdownApi instance across files
    - In-memory processing without temp files where possible
    - Cached frontmatter detection
    - Integration with UnifiedFileProcessor
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._api: Optional['PyMarkdownApi'] = None
        self._frontmatter_cache: Dict[str, tuple[int, int]] = {}
    
    @property
    def api(self) -> 'PyMarkdownApi':
        """Get or create shared PyMarkdownApi instance."""
        if self._api is None:
            self._api = self._configure_api()
        return self._api
    
    def validate(self) -> List[ValidationIssue]:
        """Run pymarkdownlnt batch processing and convert output to ValidationIssue.
        
        Uses shared PyMarkdownApi instance and optimized file processing.
        
        Returns:
            List of validation issues found by markdown linter
        """
        if not self.is_enabled():
            return []
        
        # Check if pymarkdownlnt is available
        if not PYMARKDOWNLNT_AVAILABLE:
            return [
                ValidationIssue(
                    severity="ERROR",
                    check_type="markdown_lint.missing",
                    file_path=None,
                    line_number=None,
                    message=(
                        "pymarkdownlnt not installed. "
                        "Run: pip install pymarkdownlnt"
                    ),
                    fixable=False
                )
            ]
        
        # Get all markdown files with early exit
        md_files = self.get_markdown_files()
        if not md_files:
            return []
        
        # Batch process all files
        issues = []
        for md_file in md_files:
            try:
                # Use cached content from UnifiedFileProcessor with emoji normalization
                content = self.read_file(md_file)
                if not content or self.is_empty_or_minimal(md_file):
                    continue
                    
                file_issues = self._scan_file_optimized(md_file, content)
                issues.extend(file_issues)
            except Exception as e:
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="markdown_lint.error",
                        file_path=str(md_file.relative_to(self.repo_path)),
                        line_number=None,
                        message=f"Failed to scan file: {e}",
                        fixable=False
                    )
                )
        
        return issues
    
    def _configure_api(self) -> 'PyMarkdownApi':
        """Configure PyMarkdownApi with template rules.
        
        Returns:
            Configured PyMarkdownApi instance
        """
        api = PyMarkdownApi()
        
        # Disable rules based on template config
        disabled_rules = self._get_disabled_rules()
        for rule in disabled_rules:
            api.disable_rule_by_identifier(rule)
        
        return api
    
    def _scan_file_optimized(
        self,
        md_file: Path,
        content: str
    ) -> List[ValidationIssue]:
        """Optimized scan of a single markdown file.
        
        Uses cached content and processes frontmatter in-memory when possible.
        Falls back to temp file only when necessary for PyMarkdownApi compatibility.
        
        Args:
            md_file: Path to markdown file
            content: Cached file content
            
        Returns:
            List of validation issues found
        """
        if not content:
            return []
        
        # Get cached frontmatter detection
        file_key = str(md_file)
        if file_key not in self._frontmatter_cache:
            self._frontmatter_cache[file_key] = self._detect_frontmatter(content)
        
        frontmatter_lines, content_start = self._frontmatter_cache[file_key]
        
        # Process content based on frontmatter presence
        if frontmatter_lines > 0:
            # Remove frontmatter for validation
            lines = content.split('\n')
            content_without_frontmatter = '\n'.join(lines[content_start:])
            
            # Try in-memory processing first (future optimization)
            # For now, use optimized temp file approach
            result = self._scan_content_with_temp_file(content_without_frontmatter)
            
            # Adjust line numbers to account for removed frontmatter
            issues = []
            for failure in result.scan_failures:
                issues.append(self._create_validation_issue(
                    failure, md_file, failure.line_number + frontmatter_lines
                ))
            
            return issues
        else:
            # No frontmatter, scan directly
            result = self.api.scan_path(str(md_file))
            
            issues = []
            for failure in result.scan_failures:
                issues.append(self._create_validation_issue(
                    failure, md_file, failure.line_number
                ))
            
            return issues
    
    def _scan_content_with_temp_file(self, content: str) -> 'PyMarkdownApi.ScanResult':
        """Scan content using minimal temp file approach.
        
        Uses context manager for proper cleanup and minimal temp file lifecycle.
        
        Args:
            content: Markdown content to scan
            
        Returns:
            PyMarkdownApi scan result
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            return self.api.scan_path(temp_path)
        finally:
            try:
                Path(temp_path).unlink()
            except:
                pass
    
    def _create_validation_issue(
        self, 
        failure: 'PyMarkdownApi.ScanFailure', 
        md_file: Path, 
        line_number: int
    ) -> ValidationIssue:
        """Create ValidationIssue from PyMarkdownApi scan failure.
        
        Args:
            failure: PyMarkdownApi scan failure
            md_file: Source file path
            line_number: Adjusted line number
            
        Returns:
            ValidationIssue instance
        """
        return ValidationIssue(
            severity=self._get_severity_for_rule(failure.rule_id),
            check_type=f"markdown.{failure.rule_id.lower()}",
            file_path=str(md_file.relative_to(self.repo_path)),
            line_number=line_number,
            message=f"{failure.rule_id}: {failure.rule_description}{failure.extra_error_information}",
            fixable=self._is_fixable(failure.rule_id)
        )
    
    def _detect_frontmatter(self, content: str) -> tuple[int, int]:
        """Detect YAML frontmatter at start of file.
        
        Frontmatter format:
        ---
        key: value
        ---
        
        Args:
            content: File content
            
        Returns:
            Tuple of (number of frontmatter lines, content start line index)
        """
        lines = content.split('\n')
        
        # Check if file starts with ---
        if not lines or not lines[0].strip() == '---':
            return 0, 0
        
        # Find closing ---
        for i in range(1, len(lines)):
            if lines[i].strip() == '---':
                # Found closing delimiter
                # Return number of frontmatter lines (including delimiters) and start of content
                return i + 1, i + 1
        
        # No closing delimiter found, treat as no frontmatter
        return 0, 0
    
    def _get_disabled_rules(self) -> List[str]:
        """Get list of rules to disable based on template config.
        
        Returns:
            List of rule IDs to disable
        """
        # Rules commonly disabled for documentation:
        # MD013: Line length (too restrictive for docs)
        # MD033: Inline HTML (needed for badges, formatting)
        # MD040: Fenced code language (not always necessary)
        # MD041: First line H1 (templates may have frontmatter)
        # MD043: Required header structure (template-specific)
        # MD044: Proper names capitalization (too opinionated)
        
        return [
            "MD013",  # Line length
            "MD033",  # Inline HTML
            "MD040",  # Fenced code language
            "MD041",  # First line H1
            "MD043",  # Required header structure
            "MD044",  # Proper names capitalization
        ]
    
    def _get_severity_for_rule(self, rule: str) -> str:
        """Get severity level for markdown rule.
        
        Critical rules (ERROR):
        - MD051: Broken link fragments (broken functionality)
        - MD052: Missing reference definitions (broken links)
        
        All others are WARNING (formatting/style issues).
        
        Args:
            rule: Rule code (e.g., MD032)
            
        Returns:
            Severity level: "ERROR" or "WARNING"
        """
        # Critical rules that break functionality
        critical_rules = {"MD051", "MD052"}
        
        return "ERROR" if rule in critical_rules else "WARNING"
    
    def _is_fixable(self, rule: str) -> bool:
        """Check if rule violation can be auto-fixed.
        
        Args:
            rule: Rule code
            
        Returns:
            True if fixable by pymarkdownlnt fix command
        """
        # Rules that pymarkdownlnt can auto-fix (verified empirically)
        fixable_rules = {
            "MD009",  # Trailing spaces
            "MD010",  # Hard tabs
            "MD012",  # Multiple blank lines
            "MD014",  # Dollar signs in shell
            # MD018 NOT fixable - pymarkdown fix doesn't correct it
            "MD019",  # Multiple spaces after hash
            "MD022",  # Headers should be surrounded
            "MD023",  # Headers must start at beginning
            "MD026",  # Trailing punctuation in header
            "MD027",  # Multiple spaces after blockquote
            "MD030",  # Spaces after list markers
            "MD031",  # Fenced code blocks surrounded
            "MD032",  # Lists surrounded by blank lines
            "MD034",  # Bare URL
            "MD037",  # Spaces inside emphasis
            "MD038",  # Spaces inside code span
            "MD039",  # Spaces inside link text
        }
        
        return rule in fixable_rules
    
    def fix_file(self, file_path: Path) -> int:
        """Apply auto-fixes to a markdown file using shared PyMarkdownApi.
        
        Handles YAML frontmatter by preserving it and only fixing content.
        Uses optimized temp file approach and cached frontmatter detection.
        
        Args:
            file_path: Path to markdown file to fix
            
        Returns:
            Number of issues fixed (0 if none or error)
        """
        if not self.is_enabled():
            return 0
        
        if not PYMARKDOWNLNT_AVAILABLE:
            return 0
        
        try:
            # Use cached content with emoji normalization
            content = self.read_file(file_path)
            if not content or self.is_empty_or_minimal(file_path):
                return 0
            
            # Get cached frontmatter detection
            file_key = str(file_path)
            if file_key not in self._frontmatter_cache:
                self._frontmatter_cache[file_key] = self._detect_frontmatter(content)
            
            frontmatter_lines, content_start = self._frontmatter_cache[file_key]
            
            if frontmatter_lines > 0:
                # Separate frontmatter from content
                lines = content.split('\n')
                frontmatter = '\n'.join(lines[:frontmatter_lines])
                content_only = '\n'.join(lines[content_start:])
                
                # Use optimized temp file processing
                fixed_count = self._fix_content_with_temp_file(
                    content_only, frontmatter, file_path
                )
                return fixed_count
            else:
                # No frontmatter, fix directly
                result_before = self.api.scan_path(str(file_path))
                issues_before = len(result_before.scan_failures)
                
                self.api.fix_path(str(file_path))
                
                result_after = self.api.scan_path(str(file_path))
                issues_after = len(result_after.scan_failures)
                
                # Invalidate cache after fixing
                self._file_processor.invalidate_cache(file_path)
                
                return issues_before - issues_after
            
        except Exception:
            return 0
    
    def _fix_content_with_temp_file(
        self, 
        content_only: str, 
        frontmatter: str, 
        file_path: Path
    ) -> int:
        """Fix content using optimized temp file approach.
        
        Args:
            content_only: Markdown content without frontmatter
            frontmatter: YAML frontmatter to preserve
            file_path: Original file path to write back
            
        Returns:
            Number of issues fixed
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write(content_only)
            temp_path = f.name
        
        try:
            # Count issues before
            result_before = self.api.scan_path(temp_path)
            issues_before = len(result_before.scan_failures)
            
            # Fix temp file
            self.api.fix_path(temp_path)
            
            # Count issues after
            result_after = self.api.scan_path(temp_path)
            issues_after = len(result_after.scan_failures)
            
            # Read fixed content
            with open(temp_path, 'r', encoding='utf-8') as f:
                fixed_content = f.read()
            
            # Reconstruct file with frontmatter
            final_content = frontmatter + '\n' + fixed_content
            file_path.write_text(final_content, encoding='utf-8')
            
            # Invalidate cache after fixing
            self._file_processor.invalidate_cache(file_path)
            
            return issues_before - issues_after
        finally:
            try:
                Path(temp_path).unlink()
            except:
                pass
    
    def is_enabled(self) -> bool:
        """Check if markdown linting is enabled.
        
        Returns:
            True if markdown validation rules are enabled in config
        """
        # Always enabled if markdown rules exist in config
        return self.config.validation_rules.markdown.enabled
