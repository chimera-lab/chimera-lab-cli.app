"""Markdown linting rule using pymarkdownlnt.

Uses BatchDocumentRule for external tool integration.
"""

from pathlib import Path
from typing import List, Dict, Optional
import tempfile

from cmrlab.core.document_rule import BatchDocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import ParsedDocument

try:
    from pymarkdown.api import PyMarkdownApi
    PYMARKDOWNLNT_AVAILABLE = True
except ImportError:
    PYMARKDOWNLNT_AVAILABLE = False


class PymarkdownLintRule(BatchDocumentRule):
    """Validates markdown formatting using pymarkdownlnt.
    
    BatchDocumentRule (external tool):
    - Uses PyMarkdownApi for 47+ markdown rules
    - Handles YAML frontmatter detection
    - Converts scan failures to Issue format
    """
    
    # Rules commonly disabled for documentation
    DISABLED_RULES = [
        "MD013",  # Line length (too restrictive for docs)
        "MD033",  # Inline HTML (needed for badges, formatting)
        "MD040",  # Fenced code language (handled by CodeBlockFormatRule)
        "MD041",  # First line H1 (templates may have frontmatter)
        "MD043",  # Required header structure (template-specific)
        "MD044",  # Proper names capitalization (too opinionated)
    ]
    
    # Critical rules that break functionality (ERROR severity)
    CRITICAL_RULES = {"MD051", "MD052"}
    
    # Rules that pymarkdownlnt can auto-fix
    FIXABLE_RULES = {
        "MD009",  # Trailing spaces
        "MD010",  # Hard tabs
        "MD012",  # Multiple blank lines
        "MD014",  # Dollar signs in shell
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
    
    def __init__(self, config):
        """Initialize with PyMarkdownApi.
        
        Args:
            config: Template configuration object
        """
        super().__init__(config)
        self._api: Optional['PyMarkdownApi'] = None
        self._frontmatter_cache: Dict[str, tuple[int, int]] = {}
    
    @property
    def api(self) -> 'PyMarkdownApi':
        """Get or create shared PyMarkdownApi instance."""
        if self._api is None:
            self._api = self._configure_api()
        return self._api
    
    @property
    def rule_id(self) -> str:
        return "pymarkdownlnt"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.WARNING  # Most are warnings, overridden per-issue
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Scan content for markdown linting issues.
        
        Args:
            doc: Parsed document (uses doc.content and doc.file_path)
            ctx: Document context
        
        Returns:
            List of issues found by pymarkdownlnt
        """
        if not self.is_enabled():
            return []
        
        if not PYMARKDOWNLNT_AVAILABLE:
            return []
        
        try:
            # Detect frontmatter
            content = doc.content
            file_key = str(doc.file_path)
            if file_key not in self._frontmatter_cache:
                self._frontmatter_cache[file_key] = self._detect_frontmatter(content)
            
            frontmatter_lines, content_start = self._frontmatter_cache[file_key]
            
            # Scan content (remove frontmatter if present)
            if frontmatter_lines > 0:
                lines = content.split('\n')
                content_without_frontmatter = '\n'.join(lines[content_start:])
                result = self._scan_content_with_temp_file(content_without_frontmatter)
                line_offset = frontmatter_lines
            else:
                result = self._scan_content_with_temp_file(content)
                line_offset = 0
            
            # Convert scan failures to Issues
            issues = []
            for failure in result.scan_failures:
                issues.append(
                    Issue(
                        rule_id=f"{self.rule_id}.{failure.rule_id.lower()}",
                        severity=self._get_severity(failure.rule_id),
                        line=failure.line_number + line_offset,
                        column=failure.column_number if hasattr(failure, 'column_number') else 1,
                        message=f"{failure.rule_id}: {failure.rule_description}{failure.extra_error_information}",
                        fix_available=failure.rule_id in self.FIXABLE_RULES,
                        context={
                            'rule_id': failure.rule_id,
                            'frontmatter_offset': line_offset,
                        },
                    )
                )
            
            return issues
        
        except Exception:
            return []
    
    def fix_all(self, content: str, issues: List[Issue], ctx: DocumentContext) -> str:
        """Apply pymarkdownlnt fixes to content.
        
        Args:
            content: Original content
            issues: List of issues from test_document()
            ctx: Document context
        
        Returns:
            Fixed content
        """
        if not issues:
            return content
        
        # Get frontmatter offset from first issue
        line_offset = issues[0].context.get('frontmatter_offset', 0)
        
        if line_offset > 0:
            # Has frontmatter - separate and fix only content
            lines = content.split('\n')
            frontmatter = '\n'.join(lines[:line_offset])
            content_only = '\n'.join(lines[line_offset:])
            
            fixed_content = self._fix_content_with_temp_file(content_only)
            return frontmatter + '\n' + fixed_content
        else:
            # No frontmatter - fix directly
            return self._fix_content_with_temp_file(content)
    
    def _configure_api(self) -> 'PyMarkdownApi':
        """Configure PyMarkdownApi with disabled rules.
        
        Returns:
            Configured PyMarkdownApi instance
        """
        api = PyMarkdownApi()
        
        for rule in self.DISABLED_RULES:
            api.disable_rule_by_identifier(rule)
        
        return api
    
    def _scan_content_with_temp_file(self, content: str) -> 'PyMarkdownApi.ScanResult':
        """Scan content using temporary file.
        
        PyMarkdownApi requires file paths, so we use a temp file.
        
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
    
    def _fix_content_with_temp_file(self, content: str) -> str:
        """Fix content using temporary file.
        
        Args:
            content: Content to fix
            
        Returns:
            Fixed content
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Apply fixes
            self.api.fix_path(temp_path)
            
            # Read fixed content
            return Path(temp_path).read_text(encoding='utf-8')
        finally:
            try:
                Path(temp_path).unlink()
            except:
                pass
    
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
                return i + 1, i + 1
        
        # No closing delimiter found, treat as no frontmatter
        return 0, 0
    
    def _get_severity(self, rule_id: str) -> IssueSeverity:
        """Get severity level for rule.
        
        Args:
            rule_id: Rule identifier (e.g., MD032)
        
        Returns:
            Severity level
        """
        if rule_id in self.CRITICAL_RULES:
            return IssueSeverity.ERROR
        else:
            return IssueSeverity.WARNING
    
    def is_enabled(self) -> bool:
        """Check if pymarkdownlnt is enabled.
        
        Returns:
            True if markdown validation is enabled and pymarkdownlnt is available
        """
        if not PYMARKDOWNLNT_AVAILABLE:
            return False
        
        try:
            return self.config.validation_rules.markdown.enabled
        except AttributeError:
            return True  # Default to enabled
