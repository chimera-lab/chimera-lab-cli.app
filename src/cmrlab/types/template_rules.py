"""Pydantic models for template validation rules.

This module defines the data structures for template-specific validation rules.
Each template can define its own set of rules for headers, links, TOC, markdown
formatting, and other aspects of documentation.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class HeaderRules(BaseModel):
    """Rules for header validation.
    
    Attributes:
        enabled: Whether header validation is enabled
        require_emoji_prefix: Whether headers must have emoji prefixes
        check_hierarchy: Check that headers don't skip levels
        check_duplicates: Check for duplicate header text
        approved_emojis: List of approved emoji codes (e.g., [":book:", ":wrench:"])
                        Empty list means any emoji is allowed
        max_depth: Maximum header level allowed (1-6)
        require_single_h1: Whether only one H1 header is allowed
    """
    enabled: bool = True
    require_emoji_prefix: bool = True
    check_hierarchy: bool = True
    check_duplicates: bool = True
    approved_emojis: List[str] = Field(default_factory=list)
    max_depth: int = 6
    require_single_h1: bool = True
    
    class Config:
        extra = "ignore"


class LinkRules(BaseModel):
    """Rules for link validation.
    
    Attributes:
        enabled: Whether link validation is enabled
        require_emoji_prefix: Whether links need emoji prefixes based on type
        check_external: Whether to validate external HTTP links (slower)
        emoji_prefixes: Mapping of link types to required emoji prefixes
                       e.g., {"external": ":globe_with_meridians:",
                              "org_repo": ":open_file_folder:",
                              "other_repo": ":file_folder:",
                              "term": ":mag:"}
    """
    enabled: bool = True
    require_emoji_prefix: bool = True
    check_external: bool = False
    emoji_prefixes: Dict[str, str] = Field(default_factory=lambda: {
        "external": ":globe_with_meridians:",
        "org_repo": ":open_file_folder:",
        "other_repo": ":file_folder:",
        "term": ":mag:",
    })
    
    class Config:
        extra = "ignore"


class TOCRules(BaseModel):
    """Rules for Table of Contents validation.
    
    Attributes:
        enabled: Whether TOC validation is enabled
        require_toc: Whether a TOC section is required
        check_completeness: Check that TOC includes all headers
        check_links: Check that TOC links point to valid headers
        max_depth: Maximum heading depth to include in TOC
        position: Where TOC should be placed
                 - "after_h1": After the first H1 header
                 - "before_first_h2": Before the first H2 header
                 - "custom": No specific position required
        auto_generate: Whether to auto-generate TOC during fix
    """
    enabled: bool = True
    require_toc: bool = True
    check_completeness: bool = True
    check_links: bool = True
    max_depth: int = 6
    position: str = "after_h1"  # "after_h1", "before_first_h2", "custom"
    auto_generate: bool = True
    
    class Config:
        extra = "ignore"


class MarkdownRules(BaseModel):
    """Rules for markdown formatting.
    
    Attributes:
        enabled: Whether markdown formatting validation is enabled
        check_list_spacing: Require blank lines before/after lists (MD032)
        check_trailing_whitespace: Check for trailing whitespace
        check_list_markers: Check for consistent list markers (-, *, +)
        max_line_length: Maximum line length (0 = no limit)
    """
    enabled: bool = True
    check_list_spacing: bool = True
    check_trailing_whitespace: bool = True
    check_list_markers: bool = True
    max_line_length: int = 0  # 0 means no limit
    
    class Config:
        extra = "ignore"


class TemplateFileRules(BaseModel):
    """Rules for template file compliance.
    
    Attributes:
        enabled: Whether template file validation is enabled
        check_required_files: Whether to check for required files
        require_settings: Whether .chimera-lab/settings.json is required
        required_files: List of required file paths (relative to repo root)
    """
    enabled: bool = True
    check_required_files: bool = True
    require_settings: bool = False
    required_files: List[str] = Field(default_factory=lambda: [
        "README.md",
        ".chimera-lab/meta.json",
    ])
    
    class Config:
        extra = "ignore"


class SubmoduleRules(BaseModel):
    """Rules for submodule section validation (topic.template specific).
    
    Attributes:
        enabled: Whether submodule validation is enabled
        require_submodules_section: Whether to require submodules section
        validate_intro: Whether to validate submodule intro text
    """
    enabled: bool = False
    require_submodules_section: bool = False
    validate_intro: bool = False
    
    class Config:
        extra = "ignore"


class ValidationRules(BaseModel):
    """Complete set of validation rules for a template.
    
    This is the main configuration object that contains all validation
    rules for a specific template. Templates can override defaults by
    including a "validation" section in their manifest.json.
    
    Example manifest.json with validation rules:
    
        {
          "name": "app.template",
          "version": "1.0.0",
          "validation": {
            "headers": {
              "require_emoji": false,
              "approved_emojis": []
            },
            "toc": {
              "required": false
            },
            "markdown": {
              "enforce_spacing": true
            }
          }
        }
    """
    headers: HeaderRules = Field(default_factory=HeaderRules)
    links: LinkRules = Field(default_factory=LinkRules)
    toc: TOCRules = Field(default_factory=TOCRules)
    markdown: MarkdownRules = Field(default_factory=MarkdownRules)
    template_files: TemplateFileRules = Field(default_factory=TemplateFileRules)
    submodules: SubmoduleRules = Field(default_factory=SubmoduleRules)
    
    @classmethod
    def default(cls) -> "ValidationRules":
        """Default validation rules (repository.template base).
        
        These are the strictest rules that apply to all repositories
        unless overridden by a specific template.
        
        Returns:
            ValidationRules with default strict settings
        """
        return cls(
            headers=HeaderRules(
                require_emoji=True,
                approved_emojis=[],  # Empty = allow any emoji
                require_single_h1=True
            ),
            links=LinkRules(
                require_emoji_prefix=True,
                check_external=False
            ),
            toc=TOCRules(
                required=True,
                position="after_h1"
            ),
            markdown=MarkdownRules(
                enforce_spacing=True,
                blank_lines_around_headers=True,
                blank_lines_around_lists=True
            ),
            template_files=TemplateFileRules(
                validate_structure=True
            ),
            submodules=SubmoduleRules(
                require_submodule_sections=False
            )
        )
    
    @classmethod
    def for_topic_template(cls) -> "ValidationRules":
        """Validation rules for topic.template.
        
        Topics have stricter requirements for submodules and TOC.
        
        Returns:
            ValidationRules optimized for topic repositories
        """
        rules = cls.default()
        rules.submodules.enabled = True
        rules.submodules.require_submodules_section = True
        rules.submodules.validate_intro = True
        rules.toc.require_toc = True
        return rules
    
    @classmethod
    def for_app_template(cls) -> "ValidationRules":
        """Validation rules for app.template.
        
        Apps have more relaxed documentation requirements.
        
        Returns:
            ValidationRules optimized for application repositories
        """
        rules = cls.default()
        rules.headers.require_emoji_prefix = False
        rules.links.require_emoji_prefix = False
        rules.toc.require_toc = False
        return rules
    
    def to_dict(self) -> Dict:
        """Convert ValidationRules to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation suitable for meta.json
        """
        return {
            "headers": {
                "enabled": self.headers.enabled,
                "require_emoji_prefix": self.headers.require_emoji_prefix,
                "check_hierarchy": self.headers.check_hierarchy,
                "check_duplicates": self.headers.check_duplicates,
            },
            "links": {
                "enabled": self.links.enabled,
                "require_emoji_prefix": self.links.require_emoji_prefix,
                "check_external": self.links.check_external,
            },
            "toc": {
                "enabled": self.toc.enabled,
                "require_toc": self.toc.require_toc,
                "auto_generate": self.toc.auto_generate,
            },
            "markdown": {
                "enabled": self.markdown.enabled,
                "check_list_spacing": self.markdown.check_list_spacing,
                "check_trailing_whitespace": self.markdown.check_trailing_whitespace,
                "check_list_markers": self.markdown.check_list_markers,
            },
            "template_files": {
                "enabled": self.template_files.enabled,
                "require_settings": self.template_files.require_settings,
            },
            "submodules": {
                "enabled": self.submodules.enabled,
                "require_submodules_section": self.submodules.require_submodules_section,
            },
        }
    
    class Config:
        extra = "ignore"
