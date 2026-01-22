"""Strict section validation.

This module validates strict section requirements:
- H1 must have :file_folder: emoji prefix
- Specific sections (Files, References) must contain only links
- Link format validation: [{path}]({path}) for files, [{domain}/{last}]({url}) for URLs

Author: chimera-lab
Created: 2026-01-07
"""

import re
from pathlib import Path
from typing import List
from urllib.parse import urlparse

from cmrlab.validators.section_content import SectionContentValidator
from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.validation import ValidationIssue, ValidationSeverity
from cmrlab.types.template_rules import StrictSectionRules
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache


class StrictSectionValidator(SectionContentValidator):
    """Validates strict section requirements.
    
    Enforces:
    1. H1 must have :file_folder: emoji prefix
    2. Files section contains only list of links
    3. References section contains only list of links
    4. Link format: [{path}]({path}) for files, [{domain}/{last}]({url}) for URLs
    
    Uses AST parsing for reliable header and link extraction.
    """
    
    def __init__(self, repo_root: Path, config: TemplateConfig):
        """Initialize validator.
        
        Args:
            repo_root: Repository root path
            config: Template configuration with validation rules
        """
        super().__init__(repo_root, config)
        self.rules = config.validation_rules.strict_sections
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    @property
    def name(self) -> str:
        """Validator name."""
        return "StrictSections"
    
    def validate(self) -> List[ValidationIssue]:
        """Run validation on all markdown files.
        
        Returns:
            List of validation issues found across all files
        """
        if not self.rules.enabled:
            return []
        
        issues: List[ValidationIssue] = []
        
        # Get all markdown files
        markdown_files = list(self.repo_path.rglob("*.md"))
        
        for file_path in markdown_files:
            issues.extend(self.validate_file(file_path))
        
        return issues
    
    def validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate strict section requirements in a markdown file.
        
        Args:
            file_path: Path to markdown file to validate
            
        Returns:
            List of validation issues found
        """
        if not self.rules.enabled:
            return []
        
        issues: List[ValidationIssue] = []
        
        try:
            content = file_path.read_text(encoding="utf-8")
            lines = content.splitlines()
            
            # Use AST parser with caching for performance
            tokens = self._cache.get_or_parse(file_path, content, self._parser)
            headers = self._parser.extract_headers(tokens)
            
            # Validate H1 emoji prefix using AST-extracted headers
            if self.rules.require_h1_file_folder_emoji:
                issues.extend(self._validate_h1_emoji_ast(headers, file_path))
            
            # Validate Files section
            if self.rules.validate_files_section and "Files" in self.rules.links_only_sections:
                issues.extend(self._validate_links_only_section(
                    lines, file_path, "Files", ":page_facing_up:"
                ))
            
            # Validate References section
            if self.rules.validate_references_section and "References" in self.rules.links_only_sections:
                issues.extend(self._validate_links_only_section(
                    lines, file_path, "References", ":books:"
                ))
            
        except Exception as e:
            issues.append(ValidationIssue(
                file_path=str(file_path.relative_to(self.repo_path)),
                line_number=1,
                
                severity=ValidationSeverity.ERROR,
                check_type="STRICT_SECTION_ERROR",
                message=f"Failed to validate strict sections: {e}",
                # rule="strict_sections",
                
            ))
        
        return issues
    
    def _validate_h1_emoji_ast(self, headers: List, file_path: Path) -> List[ValidationIssue]:
        """Validate H1 header has :file_folder: emoji prefix using AST data.
        
        Args:
            headers: List of Header objects from AST
            file_path: Path to file being validated
            
        Returns:
            List of validation issues
        """
        issues: List[ValidationIssue] = []
        
        # Find first H1 from AST-extracted headers
        for header in headers:
            if header.level == 1:
                # Check if it has :file_folder: emoji (already extracted by parser)
                if header.emoji != ":file_folder:":
                    issues.append(ValidationIssue(
                        file_path=str(file_path.relative_to(self.repo_path)),
                        line_number=header.line,
                        severity=ValidationSeverity.ERROR,
                        check_type="H1_MISSING_FILE_FOLDER_EMOJI",
                        message="H1 header must start with :file_folder: emoji",
                        fixable=True,
                    ))
                break  # Only check first H1
        
        return issues
    
    def _validate_links_only_section(
        self,
        lines: List[str],
        file_path: Path,
        section_name: str,
        expected_emoji: str,
    ) -> List[ValidationIssue]:
        """Validate section contains only list of links.
        
        Args:
            lines: File content split by lines
            file_path: Path to file being validated
            section_name: Name of section to validate (e.g., "Files", "References")
            expected_emoji: Expected emoji prefix for section header
            
        Returns:
            List of validation issues
        """
        issues: List[ValidationIssue] = []
        
        # Find section using AST-based method
        section_range = self._find_section_by_header_ast(
            file_path=file_path,
            header_text=section_name,
            header_level=2,
            case_sensitive=False,
        )
        
        if not section_range or section_range[0] == 0:
            # Section not found - not an error for strict validation
            return issues
        
        start_line, end_line = section_range
        
        # Extract section content (skip header) - pass lines list
        section_content = self._extract_section_content(
            lines,
            start_line,
            end_line,
            skip_header=True,
        )
        
        if not section_content.strip():
            # Empty section - could be an error, but we'll just check format
            return issues
        
        # Validate content: must be only list items with links
        section_lines = section_content.splitlines()
        in_list = False
        
        for i, line in enumerate(section_lines):
            actual_line_num = start_line + i + 2  # +2 because we skip header
            
            # Skip empty lines
            if not line.strip():
                continue
            
            # Must be a list item starting with - or *
            if not re.match(r"^\s*[-*]\s+", line):
                issues.append(ValidationIssue(
                    file_path=str(file_path.relative_to(self.repo_path)),
                    line_number=actual_line_num,
                    
                    severity=ValidationSeverity.ERROR,
                    check_type=f"{section_name.upper()}_NOT_LIST_ITEM",
                    message=f"{section_name} section must contain only list items",
                    # rule=f"strict_sections.{section_name.lower()}_format",
                    
                    fixable=False,
                ))
                continue
            
            in_list = True
            
            # Extract link from list item
            link_match = re.search(r"\[([^\]]+)\]\(([^)]+)\)", line)
            
            if not link_match:
                issues.append(ValidationIssue(
                    file_path=str(file_path.relative_to(self.repo_path)),
                    line_number=actual_line_num,
                    
                    severity=ValidationSeverity.ERROR,
                    check_type=f"{section_name.upper()}_MISSING_LINK",
                    message=f"{section_name} list items must contain markdown links",
                    # rule=f"strict_sections.{section_name.lower()}_links",
                    
                    fixable=False,
                ))
                continue
            
            link_text = link_match.group(1)
            link_url = link_match.group(2)
            
            # Validate link format
            issues.extend(self._validate_link_format(
                link_text,
                link_url,
                actual_line_num,
                file_path,
                section_name,
            ))
        
        return issues
    
    def _validate_link_format(
        self,
        link_text: str,
        link_url: str,
        line_num: int,
        file_path: Path,
        section_name: str,
    ) -> List[ValidationIssue]:
        """Validate link format based on type (file or URL).
        
        Args:
            link_text: Link display text
            link_url: Link URL/path
            line_num: Line number in file
            file_path: Path to file being validated
            section_name: Section name (for error messages)
            
        Returns:
            List of validation issues
        """
        issues: List[ValidationIssue] = []
        
        # Check if it's a URL or file path
        is_url = link_url.startswith(("http://", "https://", "ftp://"))
        
        if is_url:
            # URL format: [{domain}/{last_slash_value}]({url})
            parsed = urlparse(link_url)
            domain = parsed.netloc
            path_parts = [p for p in parsed.path.split("/") if p]
            last_part = path_parts[-1] if path_parts else ""
            
            expected_text = f"{domain}/{last_part}" if last_part else domain
            
            if link_text != expected_text:
                issues.append(ValidationIssue(
                    file_path=str(file_path.relative_to(self.repo_path)),
                    line_number=line_num,
                    
                    severity=ValidationSeverity.WARNING,
                    check_type=f"{section_name.upper()}_INVALID_URL_FORMAT",
                    message=f"URL link format should be [{{domain}}/{{last}}]({{url}})",
                    # rule=f"strict_sections.{section_name.lower()}_link_format",
                    
                    fixable=True,
                    # fix_suggestion=f"Use format: [{expected_text}]({link_url})",
                ))
        else:
            # File path format: [:emoji_shortcode: {path}]({path}) ONLY
            # Must have emoji shortcode prefix like [:page_facing_up: path](path)
            emoji_shortcode_pattern = r'^:[\w_]+:\s*(.+)$'
            emoji_match = re.match(emoji_shortcode_pattern, link_text)
            
            if not emoji_match:
                # No emoji shortcode found - this is invalid
                issues.append(ValidationIssue(
                    file_path=str(file_path.relative_to(self.repo_path)),
                    line_number=line_num,
                    
                    severity=ValidationSeverity.WARNING,
                    check_type=f"{section_name.upper()}_MISSING_EMOJI_PREFIX",
                    message=f"File link format should be [:emoji: {{path}}]({{path}})",
                    # rule=f"strict_sections.{section_name.lower()}_link_format",
                    
                    fixable=True,
                    # fix_suggestion=f"Use format: [:page_facing_up: {link_url}]({link_url})",
                ))
            else:
                # Check if the extracted path matches the URL
                expected_path = link_url
                actual_path = emoji_match.group(1)
                
                # Skip template variables like {{org.contacts.email.security}}
                if actual_path.startswith("{{") and actual_path.endswith("}}"):
                    pass  # Template variables are valid
                elif actual_path != expected_path:
                    issues.append(ValidationIssue(
                        file_path=str(file_path.relative_to(self.repo_path)),
                        line_number=line_num,
                        
                        severity=ValidationSeverity.WARNING,
                        check_type=f"{section_name.upper()}_PATH_MISMATCH",
                        message=f"File link path mismatch - text has '{actual_path}' but URL is '{expected_path}'",
                        # rule=f"strict_sections.{section_name.lower()}_link_format",
                        
                        fixable=True,
                        # fix_suggestion=f"Use format: [:emoji: {link_url}]({link_url})",
                    ))
        
        return issues
    
    def can_fix(self) -> bool:
        """Can this validator auto-fix issues."""
        return True
    
    def fix_file(self, file_path: Path) -> bool:
        """Fix strict section issues in a markdown file.
        
        Currently fixes:
        - H1 missing :file_folder: emoji prefix
        
        Args:
            file_path: Path to markdown file to fix
            
        Returns:
            True if fixes were applied, False otherwise
        """
        if not self.rules.enabled:
            return False
        
        try:
            content = file_path.read_text(encoding="utf-8")
            lines = content.splitlines()
            modified = False
            
            # Fix H1 emoji prefix
            if self.rules.require_h1_file_folder_emoji:
                for i, line in enumerate(lines):
                    if line.startswith("# ") and not re.match(r"^#\s+:file_folder:", line):
                        # Add :file_folder: emoji
                        lines[i] = line.replace("# ", "# :file_folder: ", 1)
                        modified = True
                        break  # Only fix first H1
            
            # Write back if modified
            if modified:
                file_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                return True
            
        except Exception:
            pass
        
        return False
