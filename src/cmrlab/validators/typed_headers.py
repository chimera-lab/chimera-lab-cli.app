"""Typed headers validator for chimera-lab documentation.

Validates H2 headers in markdown documents against the typed headers registry.
Enforces emoji prefixes and custom patterns based on configuration.

Configuration cascade (template → org → repo):
- enforce_typed_headers: Require headers from registry
- require_emoji_prefix: Require emoji on all headers
- allow_custom_headers: Allow custom patterns
- custom_headers_patterns: Regex patterns for custom headers
- ignored_files: Files to skip validation

Usage:
    from cmrlab.validators.typed_headers import TypedHeaderValidator
    
    validator = TypedHeaderValidator(repo_root)
    issues = validator.validate()
    
    for issue in issues:
        print(f"{issue.file}:{issue.line} - {issue.message}")
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.typed_headers import (
    TYPED_HEADERS,
    ContentType,
    get_typed_header,
    is_typed_header,
    match_variable_header,
    strip_emoji,
)
from cmrlab.types.config import HeaderValidationConfig
from cmrlab.types.validation import ValidationIssue, ValidationSeverity
from cmrlab.validators.base import BaseValidator


class TypedHeaderValidator(BaseValidator):
    """Validator for typed headers in markdown documents.
    
    Validates that H2 headers:
    1. Match typed headers from registry (if enforce_typed_headers=true)
    2. Have emoji prefixes (if require_emoji_prefix=true)
    3. Match custom patterns (if allow_custom_headers=true)
    
    Configuration loaded from:
    - repository.template/.chimera-lab/settings.json
    - {org}/.chimera-lab/settings.json
    - {repo}/.chimera-lab/settings.json
    """
    
    def __init__(
        self,
        repo_root: Path,
        config: Optional["TemplateConfig"] = None,
        header_config: Optional[HeaderValidationConfig] = None
    ):
        """Initialize validator.
        
        Args:
            repo_root: Repository root path
            config: Template configuration (for BaseValidator compatibility)
            header_config: Header validation configuration (loaded if not provided)
        """
        # Import here to avoid circular dependency
        from cmrlab.core.template_config import TemplateConfig
        
        if config is None:
            config = TemplateConfig(repo_root)
        
        # Initialize base class first (sets self.repo_path)
        super().__init__(repo_root, config)
        
        # Initialize validator-specific attributes
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
        self._header_config = header_config or self._load_config()
    
    def _load_config(self) -> HeaderValidationConfig:
        """Load header validation config with cascade.
        
        Returns:
            Merged configuration from template → org → repo
        """
        from cmrlab.utils.patterns import get_header_validation_config
        return get_header_validation_config(self.repo_path)
    
    def validate(self) -> List[ValidationIssue]:
        """Validate all markdown files in repository.
        
        Returns:
            List of validation issues found
        """
        issues = []
        
        for file_path in self.get_markdown_files():
            # Check if file should be ignored
            if self._should_ignore_file(file_path):
                continue
            
            # Validate headers in file
            file_issues = self._validate_file(file_path)
            issues.extend(file_issues)
        
        return issues
    
    def _should_ignore_file(self, file_path: Path) -> bool:
        """Check if file should be ignored based on configuration.
        
        Args:
            file_path: File to check
            
        Returns:
            True if file should be ignored
        """
        relative_path = file_path.relative_to(self.repo_path)
        
        for pattern in self._header_config.ignored_files:
            if relative_path.match(pattern):
                return True
        
        return False
    
    def _validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate headers in a single file.
        
        Args:
            file_path: File to validate
            
        Returns:
            List of validation issues
        """
        issues = []
        
        try:
            content = file_path.read_text(encoding='utf-8')
        except Exception as e:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                check_type="typed-header",
                file_path=str(file_path.relative_to(self.repo_path)),
                line_number=0,
                message=f"Failed to read file: {e}",
                fixable=False,
                validator="TypedHeaderValidator"
            ))
            return issues
        
        # Parse markdown to AST
        tokens = self._cache.get_or_parse(file_path, content, self._parser)
        headers = self._parser.extract_headers(tokens)
        
        # Filter H2 headers only
        h2_headers = [h for h in headers if h.level == 2]
        
        # Validate each H2 header
        for header in h2_headers:
            header_issues = self._validate_header(header, file_path)
            issues.extend(header_issues)
        
        return issues
    
    def _validate_header(
        self,
        header,
        file_path: Path
    ) -> List[ValidationIssue]:
        """Validate a single H2 header.
        
        Args:
            header: Header object from AST
            file_path: File containing header
            
        Returns:
            List of validation issues for this header
        """
        issues = []
        
        # First, check if this is a valid typed or variable header
        clean_text = strip_emoji(header.text).strip()
        is_valid_typed = is_typed_header(clean_text)
        is_valid_variable = match_variable_header(clean_text) is not None
        
        # Detect emoji or shortcode prefix manually if header.emoji is None
        has_emoji_or_shortcode = header.emoji is not None
        if not has_emoji_or_shortcode:
            # Check if text starts with an emoji (Unicode emoji characters + variation selectors)
            # Includes Miscellaneous Technical (U+2300-U+23FF) for keyboard emoji ⌨
            import re
            emoji_pattern = re.compile(r'^[\U0001F300-\U0001F9FF\u2300-\u23FF\u2600-\u26FF\u2700-\u27BF][\uFE00-\uFE0F]?')
            # Check if text starts with shortcode (:emoji_name:)
            shortcode_pattern = re.compile(r'^:[a-z_]+:')
            has_emoji_or_shortcode = bool(emoji_pattern.match(header.text) or shortcode_pattern.match(header.text))
        
        # Check emoji/shortcode prefix requirement (skip for valid variable headers)
        if self._header_config.require_emoji_prefix and not has_emoji_or_shortcode:
            # Variable headers (Chapter:, Guide:, Step:) are valid without emoji
            if not is_valid_variable:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    check_type="typed-header",
                    file_path=str(file_path.relative_to(self.repo_path)),
                    line_number=header.line,
                    message=f"Header missing emoji prefix: '{header.text}'",
                    fixable=True,
                    validator="TypedHeaderValidator"
                ))
        
        # Check typed header enforcement
        if self._header_config.enforce_typed_headers:
            # Try exact match
            if not is_valid_typed:
                # Already checked variable header above
                if not is_valid_variable:
                    # Check if custom header is allowed
                    if not self._is_custom_allowed(clean_text):
                        # Generate helpful suggestions
                        suggestions = self._get_similar_headers(clean_text)
                        suggestion_text = ""
                        if suggestions:
                            suggestion_text = f" Did you mean: {', '.join(suggestions)}?"
                        
                        issues.append(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            check_type="typed-header",
                            file_path=str(file_path.relative_to(self.repo_path)),
                            line_number=header.line,
                            message=f"Header not in typed registry: '{clean_text}'.{suggestion_text}",
                            fixable=False,
                            validator="TypedHeaderValidator"
                        ))
        
        return issues
    
    def _is_custom_allowed(self, header_text: str) -> bool:
        """Check if custom header matches allowed patterns.
        
        Args:
            header_text: Header text (without emoji)
            
        Returns:
            True if custom header is allowed
        """
        if not self._header_config.allow_custom_headers:
            return False
        
        if not self._header_config.custom_headers_patterns:
            return False
        
        for pattern in self._header_config.custom_headers_patterns:
            try:
                if re.match(pattern, header_text):
                    return True
            except re.error:
                # Invalid regex pattern - skip
                continue
        
        return False
    
    def _get_similar_headers(
        self,
        text: str,
        max_suggestions: int = 3
    ) -> List[str]:
        """Get similar typed header suggestions.
        
        Uses simple string matching to find similar headers.
        
        Args:
            text: Header text to find matches for
            max_suggestions: Maximum number of suggestions
            
        Returns:
            List of similar header names
        """
        text_lower = text.lower()
        suggestions = []
        
        # Try substring matching
        for name in TYPED_HEADERS.keys():
            if text_lower in name.lower() or name.lower() in text_lower:
                suggestions.append(name)
                if len(suggestions) >= max_suggestions:
                    break
        
        # Try word matching if no substring matches
        if not suggestions:
            text_words = set(text_lower.split())
            for name in TYPED_HEADERS.keys():
                name_words = set(name.lower().split())
                if text_words & name_words:  # Intersection
                    suggestions.append(name)
                    if len(suggestions) >= max_suggestions:
                        break
        
        return suggestions
