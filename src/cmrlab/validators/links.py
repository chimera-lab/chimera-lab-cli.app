"""Link validation for markdown files.

This module provides LinkValidator, which checks for broken internal/external
links and validates link emoji prefixes according to template rules.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from markdown_it.token import Token

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache


class LinkValidator(BaseValidator):
    """Validates links in markdown files with template-aware rules.
    
    This validator checks for:
    - Broken internal links (file paths and anchors)
    - Broken external links (if check_external enabled)
    - Missing emoji prefixes on links (if template requires)
    - Correct emoji usage based on link type (external, org repo, etc.)
    
    The validation rules are configurable per template:
    - app.template: Link emoji prefixes optional
    - repository.template: Link emoji prefixes required
    - topic.template: Strict emoji validation for terms
    """
    
    def __init__(self, repo_path: Path, config, check_external: bool = False):
        """Initialize link validator.
        
        Args:
            repo_path: Repository root path
            config: Template configuration
            check_external: Whether to check external HTTP links (slower)
        """
        super().__init__(repo_path, config)
        self.check_external = check_external
        self.rules = config.validation_rules.links
        self._parser = MarkdownASTParser()
        self._cache = get_ast_cache()
    
    def is_enabled(self) -> bool:
        """Check if link validation should run.
        
        Link validation always runs for broken links, but emoji
        validation is conditional on template settings.
        
        Returns:
            True (always validate broken links at minimum)
        """
        return True
    
    def _has_template_variable(self, text: str) -> bool:
        """Check if text contains template variables (e.g., {{variable}}).
        
        Args:
            text: Text to check (URL, link label, etc.)
            
        Returns:
            True if text contains template variable syntax
        """
        template_pattern = re.compile(r'\{\{[^}]+\}\}')
        return bool(template_pattern.search(text))
    
    def validate(self) -> List[ValidationIssue]:
        """Run link validation on all markdown files.
        
        Returns:
            List of validation issues found
        """
        issues: List[ValidationIssue] = []
        
        for md_file in self.get_markdown_files():
            # Early exit: skip if file is empty or minimal
            if self.is_empty_or_minimal(md_file):
                continue
            
            # Early exit: skip files without links
            if not self.has_links(md_file):
                continue
            
            content = self.read_file(md_file)
            if not content:
                continue
            
            # Use cached parsing for performance
            tokens = self._cache.get_or_parse(md_file, content, self._parser)
            
            # Extract headers using centralized parser
            headers = self._parser.extract_headers(tokens)
            header_slugs = {h.slug: h.text for h in headers}
            
            # Check each link token
            for token in tokens:
                if token.type == "inline" and hasattr(token, "children") and token.children:
                    for idx, child_token in enumerate(token.children):
                        if child_token.type == "link_open":
                            issues.extend(
                                self._check_link(
                                    child_token, token.children, idx, 
                                    md_file, header_slugs, token
                                )
                            )
        
        return issues
    
    def _check_link(
        self,
        token: Token,
        all_tokens: List[Token],
        token_idx: int,
        md_file: Path,
        header_slugs: Dict[str, str],
        parent_token: Token
    ) -> List[ValidationIssue]:
        """Check a single link for validity and emoji prefix.
        
        Args:
            token: The link_open token
            all_tokens: All tokens in inline element
            token_idx: Index of token in all_tokens
            md_file: File containing the link
            header_slugs: Available header slugs for anchor validation
            parent_token: Parent inline token (for line numbers)
        
        Returns:
            List of validation issues for this link
        """
        link_issues: List[ValidationIssue] = []
        
        href = token.attrGet("href") or ""
        line = (parent_token.map[0] + 1 if parent_token.map else None)
        label = self._link_label(all_tokens, token_idx)
        
        # Skip validation for links with template variables
        if self._has_template_variable(href) or self._has_template_variable(label or ""):
            return link_issues
        
        # Check external links
        if href.startswith("http://") or href.startswith("https://"):
            # Check reachability if enabled
            if self.check_external and not self._check_external_link(href):
                link_issues.append(ValidationIssue(
                    severity="WARNING",
                    check_type="LINK",
                    file_path=self._relpath(md_file),
                    line_number=line,
                    message=f"External link unreachable: {href}",
                    fixable=False
                ))
            
            # Check emoji prefix if template requires
            if self.rules.require_emoji_prefix:
                expected_emoji = self._get_expected_emoji(href, label)
                if expected_emoji and not label.startswith(expected_emoji):
                    link_issues.append(ValidationIssue(
                        severity="WARNING",
                        check_type="LINK",
                        file_path=self._relpath(md_file),
                        line_number=line,
                        message=f"Link missing {expected_emoji} prefix: {label or href}",
                        fixable=True
                    ))
            
            return link_issues
        
        # Check internal anchor links
        if href.startswith("#"):
            slug = href[1:]
            if slug not in header_slugs:
                link_issues.append(ValidationIssue(
                    severity="ERROR",
                    check_type="LINK",
                    file_path=self._relpath(md_file),
                    line_number=line,
                    message=f"Broken anchor link: {href}",
                    fixable=False
                ))
            elif self.rules.require_emoji_prefix:
                # Check if anchor link has correct emoji from target header
                header_text = header_slugs.get(slug, "")
                header_emoji = self._leading_emoji(header_text)
                if header_emoji and not label.startswith(header_emoji):
                    link_issues.append(ValidationIssue(
                        severity="WARNING",
                        check_type="LINK",
                        file_path=self._relpath(md_file),
                        line_number=line,
                        message=f"Anchor link should start with {header_emoji}: {label or href}",
                        fixable=True
                    ))
            return link_issues
        
        # Check file path links
        path_part = href.split("#")[0]
        anchor_part = href[href.index("#"):] if "#" in href else None
        
        if path_part:
            target = (md_file.parent / path_part).resolve()
            
            # Check if path exists
            if not target.exists():
                if path_part.startswith("/"):
                    root_target = (self.repo_path / path_part.lstrip("/")).resolve()
                    if not root_target.exists():
                        link_issues.append(ValidationIssue(
                            severity="ERROR",
                            check_type="LINK",
                            file_path=self._relpath(md_file),
                            line_number=line,
                            message=f"Broken link: {href}",
                            fixable=False
                        ))
                else:
                    link_issues.append(ValidationIssue(
                        severity="ERROR",
                        check_type="LINK",
                        file_path=self._relpath(md_file),
                        line_number=line,
                        message=f"Broken link: {href}",
                        fixable=False
                    ))
            elif anchor_part:
                # File exists, check anchor
                target_content = self.read_file(target)
                if target_content:
                    target_tokens = self._cache.get_or_parse(target, target_content, self._parser)
                    target_headers = self._parser.extract_headers(target_tokens)
                    target_slugs = {h.slug: h.text for h in target_headers}
                    
                    slug = anchor_part[1:]
                    if slug not in target_slugs:
                        link_issues.append(ValidationIssue(
                            severity="ERROR",
                            check_type="LINK",
                            file_path=self._relpath(md_file),
                            line_number=line,
                            message=f"Broken anchor in {path_part}: {anchor_part}",
                            fixable=False
                        ))
        
        return link_issues
    
    def _get_expected_emoji(self, href: str, label: str) -> Optional[str]:
        """Determine expected emoji prefix based on link type.
        
        Args:
            href: Link URL
            label: Link label text
        
        Returns:
            Expected emoji prefix or None if not required
        """
        # External links
        if href.startswith("http://") or href.startswith("https://"):
            # Term/glossary link (heuristic: has anchor fragment like #repository)
            # Check this FIRST before checking repository links
            if "#" in href and ("template.topic" in href or "chimera-lab" in href):
                return self.rules.emoji_prefixes.get("term", ":mag:")
            
            # Check if it's a GitHub link
            if "github.com/" in href:
                # Org repository link
                if "chimera-lab" in href:
                    return self.rules.emoji_prefixes.get("org_repo", ":open_file_folder:")
                # Other repository
                return self.rules.emoji_prefixes.get("other_repo", ":file_folder:")
            
            # General external link
            return self.rules.emoji_prefixes.get("external", ":globe_with_meridians:")
        
        return None
    
    @staticmethod
    def _leading_emoji(text: str) -> str:
        """Extract leading emoji from text.
        
        Args:
            text: Text to check for emoji
        
        Returns:
            Leading emoji code (e.g., ":book:") or empty string
        """
        emoji_match = re.match(r"(:[^:]+:)", text.strip())
        return emoji_match.group(1) if emoji_match else ""
    
    @staticmethod
    def _link_label(tokens: List[Token], link_open_index: int) -> str:
        """Extract link label text."""
        label_parts: List[str] = []
        for token in tokens[link_open_index + 1:]:
            if token.type == "link_close":
                break
            if token.content:
                label_parts.append(token.content)
        return "".join(label_parts).strip()
    
    @staticmethod
    def _slugify(text: str) -> str:
        """Convert text to URL slug for anchor matching."""
        # Convert emoji shortcodes to text tokens (e.g., :book: -> book)
        slug = re.sub(r":([a-z0-9_+-]+):", r"\1", text)
        slug = re.sub(r"[^a-zA-Z0-9_\s-]", "", slug).strip().lower()
        return re.sub(r"[\s]+", "-", slug)
    
    @staticmethod
    def _build_unique_slugs(headers: List[Tuple[str, int]]) -> Dict[str, str]:
        """Build unique slugs for headers, adding suffixes for duplicates.
        
        GitHub/markdown processors add -1, -2, etc. to duplicate slugs.
        This matches that behavior for anchor validation.
        
        Args:
            headers: List of (header_text, level) tuples
            
        Returns:
            Dict mapping unique slug to original header text
        """
        slug_counts: Dict[str, int] = {}
        header_slugs: Dict[str, str] = {}
        
        for text, _ in headers:
            base_slug = LinkValidator._slugify(text)
            
            # Track how many times we've seen this slug
            if base_slug in slug_counts:
                s
