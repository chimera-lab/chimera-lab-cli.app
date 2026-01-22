"""Validates emoji prefix conventions for headers and links.

This validator consolidates emoji validation from HeaderValidator and LinkValidator,
enforcing template-specific emoji prefix rules for:
- Section headers (H2-H6) requiring emoji prefixes
- Internal/external link references with descriptive emoji icons

Replaces custom logic in:
- HeaderValidator.validate_header_emoji_prefix()
- LinkValidator.validate_link_emoji()
"""

from pathlib import Path
from typing import List, Optional, Set
import re

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue


class EmojiPrefixValidator(BaseValidator):
    """Validates emoji prefix conventions for headers and links."""
    
    def _get_emoji_pattern(self):
        """Get compiled emoji detection pattern with caching."""
        return self.compile_pattern(
            r'^[#\s]*'  # Optional header markers
            r'[\U0001F300-\U0001F9FF'  # Emoji ranges
            r'\U0001FA00-\U0001FAFF'
            r'\U00002600-\U000027BF'
            r'\U0001F1E0-\U0001F1FF'
            r'\u2000-\u3300'
            r'\uFE00-\uFE0F'
            r'\u200D]'
        )
    
    def _get_header_pattern(self):
        """Get compiled header pattern with caching."""
        return self.compile_pattern(r'^(#{1,6})\s+(.+)$')
    
    def _get_link_pattern(self):
        """Get compiled link pattern with caching."""
        return self.compile_pattern(r'\[([^\]]+)\]\(([^)]+)\)')
    
    def validate(self) -> List[ValidationIssue]:
        """Validate emoji prefixes in all markdown files.
        
        Returns:
            List of validation issues for missing/incorrect emoji prefixes
        """
        if not self.is_enabled():
            return []
        
        issues = []
        
        for md_file in self.get_markdown_files():
            try:
                file_issues = self._validate_file(md_file)
                issues.extend(file_issues)
            except Exception as e:
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="emoji_prefix.error",
                        file_path=self._relpath(md_file),
                        line_number=None,
                        message=f"Failed to validate emoji prefixes: {e}",
                        fixable=False
                    )
                )
        
        return issues
    
    def _validate_file(self, file_path: Path) -> List[ValidationIssue]:
        """Validate emoji prefixes in a single file.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            List of validation issues found
        """
        issues = []
        
        # Early exit: skip if file is empty or minimal
        if self.is_empty_or_minimal(file_path):
            return issues
        
        # Early exit: check if file has headers/links before processing
        has_headers = self.has_headers(file_path) and self.config.validation_rules.headers.require_emoji_prefix
        has_links = self.has_links(file_path) and self.config.validation_rules.links.require_emoji_prefix
        
        if not has_headers and not has_links:
            return issues
        
        # Use BaseValidator's cached read_file
        content = self.read_file(file_path)
        if not content:
            return issues
        
        lines = content.split('\n')
        
        # Validate headers only if needed
        if has_headers:
            issues.extend(self._validate_header_emojis(lines, file_path))
        
        # Validate links only if needed
        if has_links:
            issues.extend(self._validate_link_emojis(lines, file_path))
        
        return issues
    
    def _validate_header_emojis(
        self,
        lines: List[str],
        file_path: Path
    ) -> List[ValidationIssue]:
        """Validate emoji prefixes in headers.
        
        Template rules:
        - H1: No emoji required (title/document name)
        - H2-H6: Emoji required at start of header text
        
        Args:
            lines: File content lines
            file_path: Path to file
            
        Returns:
            List of validation issues
        """
        issues = []
        
        for line_no, line in enumerate(lines, start=1):
            match = self._get_header_pattern().match(line)
            if not match:
                continue
            
            level_markers, header_text = match.groups()
            level = len(level_markers)
            
            # H1 doesn't require emoji
            if level == 1:
                continue
            
            # H2-H6 should have emoji prefix
            if not self._has_emoji_prefix(header_text):
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="emoji_prefix.header_missing",
                        file_path=str(file_path),
                        line_number=line_no,
                        message=(
                            f"H{level} header missing emoji prefix: "
                            f"'{header_text.strip()}'"
                        ),
                        fixable=False  # Requires human to choose appropriate emoji
                    )
                )
        
        return issues
    
    def _validate_link_emojis(
        self,
        lines: List[str],
        file_path: Path
    ) -> List[ValidationIssue]:
        """Validate emoji prefixes in link references.
        
        Template conventions:
        - Internal links (#sections): 🔗 or 📝 prefix recommended
        - External links (http): 🌐 or 🔗 prefix recommended
        - File links (.md, .png): 📄 or 🖼️ prefix recommended
        
        Only validates if link text is plain (no formatting).
        
        Args:
            lines: File content lines
            file_path: Path to file
            
        Returns:
            List of validation issues
        """
        issues = []
        
        for line_no, line in enumerate(lines, start=1):
            # Find all links in line
            for match in self._get_link_pattern().finditer(line):
                link_text, link_url = match.groups()
                
                # Skip if link text has formatting or is short
                if self._is_formatted_link(link_text) or len(link_text) < 5:
                    continue
                
                # Skip if already has emoji
                if self._has_emoji_prefix(link_text):
                    continue
                
                # Get link type for better message
                link_type = self._classify_link(link_url)
                suggested_emoji = self._suggest_emoji_for_link(link_type)
                
                issues.append(
                    ValidationIssue(
                        severity="INFO",  # Lower priority than headers
                        check_type=f"emoji_prefix.link_{link_type}",
                        file_path=str(file_path),
                        line_number=line_no,
                        message=(
                            f"Link text could use emoji prefix: "
                            f"'{link_text}' ({link_type} link, "
                            f"suggested: {suggested_emoji})"
                        ),
                        fixable=False
                    )
                )
        
        return issues
    
    def _has_emoji_prefix(self, text: str) -> bool:
        """Check if text starts with emoji or emoji shortcode.
        
        Accepts both Unicode emojis (📖, 🗺, 🧭) and shortcode format (:book:, :world_map:).
        
        Args:
            text: Text to check
            
        Returns:
            True if text starts with emoji character or :shortcode:
        """
        text = text.lstrip()
        
        # Check for Unicode emoji
        if self._get_emoji_pattern().match(text):
            return True
        
        # Check for emoji shortcode format (:emoji_name:)
        shortcode_pattern = re.compile(r'^:[a-z_]+:')
        return bool(shortcode_pattern.match(text))
    
    def _is_formatted_link(self, link_text: str) -> bool:
        """Check if link text contains markdown formatting.
        
        Args:
            link_text: Link display text
            
        Returns:
            True if link has code, emphasis, or strong formatting
        """
        # Skip links with inline code, emphasis, strong
        formatting_chars = ['`', '*', '_', '**', '__']
        return any(char in link_text for char in formatting_chars)
    
    def _classify_link(self, url: str) -> str:
        """Classify link type for appropriate emoji suggestion.
        
        Args:
            url: Link URL or reference
            
        Returns:
            Link type: "internal", "external", "file", "other"
        """
        url = url.strip()
        
        if url.startswith('#'):
            return "internal"  # Internal section reference
        elif url.startswith('http://') or url.startswith('https://'):
            return "external"  # External web link
        elif any(url.endswith(ext) for ext in ['.md', '.txt', '.pdf', '.doc']):
            return "file"  # Document file
        elif any(url.endswith(ext) for ext in ['.png', '.jpg', '.gif', '.svg']):
            return "image"  # Image file
        else:
            return "other"
    
    def _suggest_emoji_for_link(self, link_type: str) -> str:
        """Get suggested emoji for link type.
        
        Args:
            link_type: Link classification
            
        Returns:
            Suggested emoji character(s)
        """
        emoji_map = {
            "internal": "🔗 or 📝",
            "external": "🌐 or 🔗",
            "file": "📄",
            "image": "🖼️",
            "other": "🔗"
        }
        return emoji_map.get(link_type, "🔗")
    
    def is_enabled(self) -> bool:
        """Check if emoji prefix validation is enabled.
        
        Returns:
            True if either header or link emoji rules are enabled
        """
        header_enabled = (
            self.config.validation_rules.headers.enabled and
            self.config.validation_rules.headers.require_emoji_prefix
        )
        
        link_enabled = (
            self.config.validation_rules.links.enabled and
            self.config.validation_rules.links.require_emoji_prefix
        )
        
        return header_enabled or link_enabled
