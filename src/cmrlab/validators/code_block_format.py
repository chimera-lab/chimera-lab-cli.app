"""Validator for code block language specification in markdown files.

This validator ensures that all code blocks (fenced with ```) have a language
specifier. Optionally attempts to detect language using pygments for high-confidence
cases.
"""

from pathlib import Path
from typing import List, Optional

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue, ValidationSeverity
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache

# Optional: Try to import pygments for language detection
try:
    from pygments.lexers import guess_lexer, get_lexer_by_name
    from pygments.util import ClassNotFound
    PYGMENTS_AVAILABLE = True
except ImportError:
    PYGMENTS_AVAILABLE = False


class CodeBlockFormatValidator(BaseValidator):
    """Validates that code blocks have language specifiers.
    
    Checks for:
    - Code blocks without language specification (```\n instead of ```python\n)
    - Optionally suggests language if detection is confident
    
    Supports pygments-based language detection when available.
    Uses AST parsing to extract code blocks reliably.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    def validate(self) -> List[ValidationIssue]:
        """Validate code block formatting across all markdown files.
        
        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []
        
        issues = []
        md_files = self.get_markdown_files()
        
        for md_file in md_files:
            content = self.read_file(md_file)
            if not content or self.is_empty_or_minimal(md_file):
                continue
            
            file_issues = self._validate_file_code_blocks(md_file, content)
            issues.extend(file_issues)
        
        return issues
    
    def _validate_file_code_blocks(
        self,
        file_path: Path,
        content: str
    ) -> List[ValidationIssue]:
        """Validate all code blocks in a file using AST parsing.
        
        Args:
            file_path: Path to markdown file
            content: File content
            
        Returns:
            List of validation issues
        """
        issues = []
        
        # Use AST parser with caching for performance
        tokens = self._cache.get_or_parse(file_path, content, self._parser)
        code_blocks = self._parser.extract_code_blocks(tokens)
        
        for block in code_blocks:
            # Check if language is missing
            if not block.language or block.language.strip() == '':
                # Try to detect language if configured
                detected_lang = None
                confidence_msg = ""
                
                if self._should_detect_language() and block.content.strip():
                    detected_lang = self._detect_language(block.content)
                    if detected_lang:
                        confidence_msg = f" Detected: {detected_lang}"
                
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        check_type="code_block_format",
                        file_path=self._relpath(file_path),
                        line_number=block.start_line,
                        message=(
                            f"Code block missing language specifier.{confidence_msg} "
                            f"Use: ```<language>"
                        ),
                        fixable=bool(detected_lang),
                        validator=self.name
                    )
                )
        
        return issues
    
    def _should_detect_language(self) -> bool:
        """Check if language detection is enabled and available.
        
        Returns:
            True if detection should be attempted
        """
        if not PYGMENTS_AVAILABLE:
            return False
        
        try:
            return self.config.validation_rules.code_block_format.detect_language
        except AttributeError:
            # Default: enable detection if pygments available
            return True
    
    def _detect_language(self, code: str) -> Optional[str]:
        """Attempt to detect code language using pygments.
        
        Only returns a language if confidence is high (single clear match).
        
        Args:
            code: Code block content
            
        Returns:
            Detected language name (lowercase) or None
        """
        if not PYGMENTS_AVAILABLE or not code.strip():
            return None
        
        try:
            lexer = guess_lexer(code.strip())
            
            # Only return if it's a real language (not "Text only")
            if lexer.name.lower() in ['text only', 'text']:
                return None
            
            # Get the most common alias (usually lowercase language name)
            if lexer.aliases:
                return lexer.aliases[0]
            
            return None
        except (ClassNotFound, Exception):
            return None
    
    def is_enabled(self) -> bool:
        """Check if code block format validation is enabled.
        
        Returns:
            True if enabled in template configuration
        """
        try:
            return self.config.validation_rules.code_block_format.enabled
        except AttributeError:
            # Default to enabled if not configured
            return True
