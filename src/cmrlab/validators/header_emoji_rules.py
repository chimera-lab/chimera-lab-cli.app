"""Header emoji rules validator.

Validates strict header emoji rules based on chimera-lab organization standards:
1. H1 must use :file_folder: emoji
2. Typed headers (predefined content) must use specific emoji from RULES.md
3. H2 non-typed must use emoji different from H1 (:file_folder:)
4. H3+ non-typed must inherit emoji from parent H2

Uses AST parsing for reliable header extraction.

Based on: .github/RULES.md - Document Headers section
"""

from pathlib import Path
from typing import List, Optional, Dict
import re

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue, ValidationSeverity
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache
from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.markdown import Header


class HeaderEmojiRulesValidator(BaseValidator):
    """Validates header emoji rules according to chimera-lab standards."""
    
    # Typed headers with mandatory emojis (from RULES.md)
    # Format: 'header_name': (emoji, is_variable_content)
    # - is_variable_content=False: Text must match exactly (e.g., "Overview")
    # - is_variable_content=True: Text is flexible (e.g., "Issue Analysis", "Task Planning")
    TYPED_HEADERS = {
        'table of contents': (':book:', False),
        'appendix': (':paperclip:', False),
        'chapter': (':book:', True),  # Variable content: any chapter name
        'common problems': (':hammer_and_wrench:', False),
        'components': (':puzzle_piece:', False),
        'configuration': (':wrench:', False),
        'contributing': (':busts_in_silhouette:', False),
        'credits': (':medal_military:', False),
        'customization': (':control_knobs:', False),
        'files': (':page_facing_up:', False),
        'guide': (':world_map:', True),  # Variable content: "Issue Analysis", "Task Planning", etc.
        'step': (':compass:', True),  # Variable content: child of guide/chapter
        'installation': (':inbox_tray:', False),
        'introduction': (':loudspeaker:', False),
        'material': (':package:', False),
        'notes': (':notebook:', False),
        'overview': (':telescope:', False),
        'references': (':books:', False),
        'requirements': (':clipboard:', False),
        'see also': (':link:', False),
        'software': (':gear:', False),
        'structure': (':building_construction:', False),
        'sources': (':newspaper:', False),
        'submodule': (':card_file_box:', False),
        'technologies': (':triangular_ruler:', False),
        'terminology': (':mag:', False),
        'to-do list': (':memo:', False),
        'tools': (':toolbox:', False),
        'usage': (':keyboard:', False),
        'license': (':scroll:', False),
        'warnings': (':warning:', False),
    }
    
    # Map emoji to header type for variable headers (reverse lookup)
    VARIABLE_HEADER_EMOJIS = {
        ':world_map:': 'guide',
        ':compass:': 'step',
        ':book:': 'chapter',  # Note: :book: can be both fixed (TOC) and variable (chapters)
    }
    
    @property
    def name(self) -> str:
        """Validator name."""
        return "HeaderEmojiRules"
    
    def __init__(self, repo_root: Path, config: TemplateConfig):
        """Initialize validator.
        
        Args:
            repo_root: Repository root path
            config: Template configuration with validation rules
        """
        super().__init__(repo_root, config)
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    def validate(self) -> List[ValidationIssue]:
        """Validate header emoji rules in all markdown files.
        
        Returns:
            List of validation issues found
        """
        issues: List[ValidationIssue] = []
        
        # Get all markdown files
        markdown_files = list(self.repo_path.rglob("*.md"))
        
        for file_path in markdown_files:
            if self._should_skip_file(file_path):
                continue
            issues.extend(self._validate_file(file_path))
        
        return issues

    def validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate header emoji rules in a single file.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            List of validation issues found in this file
        """
        if self._should_skip_file(file_path):
            return []
        return self._validate_file(file_path)
    
    def _should_skip_file(self, file_path: Path) -> bool:
        """Check if file should be skipped during validation.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file should be skipped
        """
        # Skip files in common ignore directories
        skip_dirs = {'.git', 'node_modules', '.venv', '__pycache__', 'htmlcov', '.pytest_cache'}
        if any(part in skip_dirs for part in file_path.parts):
            return True
            
        # Skip binary or non-text files
        if file_path.suffix.lower() in {'.jpg', '.png', '.gif', '.pdf', '.zip', '.tar', '.gz'}:
            return True
            
        return False
    
    def _validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate header emoji rules in a single file.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            List of validation issues
        """
        issues: List[ValidationIssue] = []
        
        try:
            content = file_path.read_text(encoding='utf-8')
            tokens = self._cache.get_or_parse(file_path, content, self._parser)
            headers = self._parser.extract_headers(tokens)
            
            for i, header in enumerate(headers):
                issues.extend(self._validate_header(header, headers, i, file_path))
                
        except Exception as e:
            issues.append(ValidationIssue(
                message=f"Failed to validate file: {e}",
                severity=ValidationSeverity.ERROR,
                file_path=str(file_path),
                line_number=1,
                check_type="header_emoji_rules",
                fixable=False,
                validator="header_emoji_rules"
            ))
        
        return issues
    
    def _validate_header(self, header: Header, all_headers: List[Header], 
                        index: int, file_path: Path) -> List[ValidationIssue]:
        """Validate a single header against emoji rules.
        
        Args:
            header: Header to validate
            all_headers: List of all headers in file
            index: Index of current header in all_headers
            file_path: File path for error reporting
            
        Returns:
            List of validation issues
        """
        issues: List[ValidationIssue] = []
        
        if header.level == 1:
            # H1 must use :file_folder:
            if header.emoji != ':file_folder:':
                issues.append(ValidationIssue(
                    message=f"H1 must use :file_folder: emoji, found '{header.emoji or 'none'}'",
                    severity=ValidationSeverity.ERROR,
                    file_path=str(file_path),
                    line_number=header.line,
                    check_type="HEADER_EMOJI",
                    fixable=True,
                    validator="header_emoji_rules"
                ))
                
        elif header.level == 2:
            # Check if H2 is typed header (use text without emoji)
            content_lower = header.raw_text.lower().strip() if header.raw_text else ''
            
            # First check for exact match (fixed content headers)
            if content_lower in self.TYPED_HEADERS:
                expected_emoji, is_variable = self.TYPED_HEADERS[content_lower]
                if header.emoji != expected_emoji:
                    issues.append(ValidationIssue(
                        message=f"Typed header '{header.raw_text}' must use '{expected_emoji}', found '{header.emoji or 'none'}'",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="HEADER_EMOJI",
                        fixable=True,
                        validator="header_emoji_rules"
                    ))
            # Check if it's a variable header by emoji
            elif header.emoji in self.VARIABLE_HEADER_EMOJIS:
                # Variable content header: emoji is correct, text can vary
                # Exception: :book: must be "Table of Contents" if exact match
                if header.emoji == ':book:' and content_lower != 'table of contents':
                    # This is a chapter with variable content - OK
                    pass
                # All other variable headers are valid if emoji matches
                pass
            else:
                # Non-typed H2: must use typed header or variable header emoji
                # Strict mode: Only typed headers are allowed for H2
                if header.emoji == ':file_folder:':
                    issues.append(ValidationIssue(
                        message=f"H2 must use different emoji than H1 (:file_folder:), found '{header.emoji}'",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="header_emoji_rules",
                        fixable=True,
                        validator="header_emoji_rules"
                    ))
                elif header.emoji is None:
                    issues.append(ValidationIssue(
                        message=f"H2 '{header.raw_text}' must be a typed header with approved emoji",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="header_emoji_rules",
                        fixable=False,
                        validator="header_emoji_rules"
                    ))
                else:
                    # H2 with emoji but not in typed headers or variable headers
                    issues.append(ValidationIssue(
                        message=f"H2 '{header.emoji} {header.raw_text}' uses non-approved emoji. Use only typed headers from approved list",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="header_emoji_rules",
                        fixable=False,
                        validator="header_emoji_rules"
                    ))
                    
        elif header.level >= 3:
            # H3+ must inherit emoji from parent H2, UNLESS it's a typed header
            content_lower = header.raw_text.lower().strip() if header.raw_text else ''
            
            # First check for exact match typed headers
            is_exact_typed = content_lower in self.TYPED_HEADERS
            
            if is_exact_typed:
                # H3+ typed header must use specific emoji
                expected_emoji, is_variable = self.TYPED_HEADERS[content_lower]
                if header.emoji != expected_emoji:
                    issues.append(ValidationIssue(
                        message=f"Typed header '{header.raw_text}' must use '{expected_emoji}', found '{header.emoji or 'none'}'",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="HEADER_EMOJI",
                        fixable=True,
                        validator="header_emoji_rules"
                    ))
            # Check if it's a variable header by emoji
            elif header.emoji in self.VARIABLE_HEADER_EMOJIS:
                # Variable content header: emoji is correct, text can vary
                # This is valid (e.g., H3 with :world_map: under a Guide parent)
                pass
            else:
                # H3+ non-typed header - must inherit from typed parent H2
                parent_header = self._find_parent_header(all_headers, index, 2)
                if parent_header:
                    parent_content_lower = parent_header.raw_text.lower().strip() if parent_header.raw_text else ''
                    parent_is_typed = parent_content_lower in self.TYPED_HEADERS
                    parent_is_variable = parent_header.emoji in self.VARIABLE_HEADER_EMOJIS
                    
                    if not parent_is_typed and not parent_is_variable:
                        # Parent H2 is also not typed - this is an error
                        issues.append(ValidationIssue(
                            message=f"H{header.level} '{header.raw_text}' is not typed and parent H2 '{parent_header.raw_text}' is also not typed. Structure must use typed headers or inherit from typed parents.",
                            severity=ValidationSeverity.ERROR,
                            file_path=str(file_path),
                            line_number=header.line,
                            check_type="HEADER_EMOJI",
                            fixable=False,
                            validator="header_emoji_rules"
                        ))
                    elif parent_header.emoji:
                        if header.emoji != parent_header.emoji:
                            issues.append(ValidationIssue(
                                message=f"H{header.level} must inherit parent emoji '{parent_header.emoji}', found '{header.emoji or 'none'}'",
                                severity=ValidationSeverity.ERROR,
                                file_path=str(file_path),
                                line_number=header.line,
                                check_type="HEADER_EMOJI",
                                fixable=True,
                                validator="header_emoji_rules"
                            ))
                    elif header.emoji is None:
                        issues.append(ValidationIssue(
                            message=f"H{header.level} must have an emoji prefix (should inherit from typed parent H2)",
                            severity=ValidationSeverity.ERROR,
                            file_path=str(file_path),
                            line_number=header.line,
                            check_type="HEADER_EMOJI",
                            fixable=True,  # Can fix by inheriting from typed parent
                            validator="header_emoji_rules"
                        ))
                else:
                    issues.append(ValidationIssue(
                        message=f"H{header.level} '{header.raw_text}' is not typed and has no parent H2 to inherit from",
                        severity=ValidationSeverity.ERROR,
                        file_path=str(file_path),
                        line_number=header.line,
                        check_type="HEADER_EMOJI",
                        fixable=False,
                        validator="header_emoji_rules"
                    ))
        
        return issues
    
    def _find_parent_header(self, headers: List[Header], current_index: int, 
                           target_level: int) -> Optional[Header]:
        """Find the parent header of specified level.
        
        Args:
            headers: List of all headers
            current_index: Index of current header
            target_level: Level of parent to find (e.g., 2 for H2)
            
        Returns:
            Parent header or None if not found
        """
        # Look backwards from current header
        for i in range(current_index - 1, -1, -1):
            if headers[i].level == target_level:
                return headers[i]
            elif headers[i].level < target_level:
                # Found header at higher level, stop searching
                break
        return None
    
    def auto_fix_file(self, file_path: Path) -> List[str]:
        """Auto-fix header emoji violations in a file.
        
        Args:
            file_path: Path to file to fix
            
        Returns:
            List of fix descriptions
        """
        fixes: List[str] = []
        
        try:
            content = file_path.read_text(encoding='utf-8')
            lines = content.split('\n')
            tokens = self._cache.get_or_parse(file_path, content, self._parser)
            headers = self._parser.extract_headers(tokens)
            
            for i, header in enumerate(headers):
                if header.level >= 3:
                    # Fix H3+ to inherit from parent H2
                    parent = self._find_parent_header(headers, i, 2)
                    if parent and parent.emoji and header.emoji != parent.emoji:
                        old_line = lines[header.line - 1]
                        
                        if header.emoji:
                            # Replace existing emoji
                            new_line = re.sub(r':([\w_]+):', parent.emoji, old_line, count=1)
                        else:
                            # Add emoji at start of header text
                            new_line = re.sub(r'^(#{3,})\s+(.+)$', f'\\1 {parent.emoji} \\2', old_line)
                        
                        lines[header.line - 1] = new_line
                        fixes.append(f"Line {header.line}: {header.emoji or 'none'} → {parent.emoji}")
                        
                elif header.level == 2:
                    # Fix typed headers to use correct emoji
                    content_lower = header.raw_text.lower().strip() if header.raw_text else ''
                    if content_lower in self.TYPED_HEADERS:
                        expected_emoji, is_variable = self.TYPED_HEADERS[content_lower]
                        if header.emoji != expected_emoji:
                            old_line = lines[header.line - 1]
                            
                            if header.emoji:
                                # Replace existing emoji
                                new_line = re.sub(r':([\w_]+):', expected_emoji, old_line, count=1)
                            else:
                                # Add emoji at start of header text
                                new_line = re.sub(r'^(#{2})\s+(.+)$', f'\\1 {expected_emoji} \\2', old_line)
                            
                            lines[header.line - 1] = new_line
                            fixes.append(f"Line {header.line}: {header.emoji or 'none'} → {expected_emoji}")
            
            # Save fixed content
            if fixes:
                file_path.write_text('\n'.join(lines), encoding='utf-8')
                
        except Exception as e:
            fixes.append(f"Error fixing file: {e}")
        
        return fixes
