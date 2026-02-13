"""Pydantic models for template validation rules.

This module defines the data structures for template-specific validation rules.
Each template can define its own set of rules for headers, links, TOC, markdown
formatting, and other aspects of documentation.
"""

from typing import Dict, List
from pydantic import BaseModel, Field, ConfigDict


class HeaderRules(BaseModel):
    """Rules for header validation.
    
    Attributes:
        enabled: Whether header validation is enabled
        require_emoji_prefix: Whether headers must have emoji prefixes
        check_hierarchy: Check that headers don't skip levels
        check_duplicates: Check for duplicate header text
        require_h1: Whether document must have at least one H1 header
        approved_emojis: List of approved emoji codes (e.g., [":book:", ":wrench:"])
                        Empty list means any emoji is allowed
        max_depth: Maximum header level allowed (1-6)
        require_single_h1: Whether only one H1 header is allowed
        enforce_typed_headers: Require H2 headers to match typed registry
        allow_custom_headers: Allow custom headers not in registry
    """
    enabled: bool = True
    require_emoji_prefix: bool = True
    check_hierarchy: bool = True
    check_duplicates: bool = True
    require_h1: bool = True
    approved_emojis: List[str] = Field(default_factory=list)
    max_depth: int = 6
    require_single_h1: bool = True
    enforce_typed_headers: bool = True
    allow_custom_headers: bool = False
    
    model_config = ConfigDict(extra="ignore")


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
    
    model_config = ConfigDict(extra="ignore")


class TOCRules(BaseModel):
    """Rules for Table of Contents validation.
    
    Attributes:
        enabled: Whether TOC validation is enabled
        require_toc: Whether a TOC section is required
        strict_mode: Treat TOC as strict auto-generated section (ERROR on sync issues)
        check_sync: Check that TOC matches auto-generated version (primary check)
        check_format: Validate TOC structure (header, blank line, list format)
        check_completeness: Check that TOC includes all headers (legacy)
        check_links: Check that TOC links point to valid headers (legacy)
        max_depth: Maximum heading depth to include in TOC
        position: Where TOC should be placed
                 - "after_h1": After the first H1 header
                 - "before_first_h2": Before the first H2 header
                 - "custom": No specific position required
        auto_generate: Whether to auto-generate TOC during fix
        header_format: Expected TOC header format (default: "## :book: Table of Contents")
        require_blank_line_after_header: Require blank line after TOC header
    """
    enabled: bool = True
    require_toc: bool = True
    strict_mode: bool = True  # Treat TOC as strict section with ERROR severity
    check_sync: bool = True  # Primary check: TOC must match generated version
    check_format: bool = True  # Validate TOC structure and format
    check_completeness: bool = True
    check_links: bool = True
    max_depth: int = 6
    position: str = "after_h1"  # "after_h1", "before_first_h2", "custom"
    auto_generate: bool = True
    header_format: str = "## :book: Table of Contents"  # Expected header format
    require_blank_line_after_header: bool = True  # Blank line after header
    
    model_config = ConfigDict(extra="ignore")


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
    
    model_config = ConfigDict(extra="ignore")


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
    
    model_config = ConfigDict(extra="ignore")


class SubmoduleRules(BaseModel):
    """Rules for submodule section validation (topic.template specific).
    
    Attributes:
        enabled: Whether submodule validation is enabled
        require_submodules_section: Whether to require submodules section
        validate_intro: Whether to validate submodule intro text
        auto_generate_section: Whether fixers should auto-generate the section
        skip_template_submodules: Skip submodules whose name ends with .template
        intro_source: How to extract intro text (e.g., "first_paragraph")
        heading_level: Heading level to use for the submodules section
    """
    enabled: bool = False
    require_submodules_section: bool = False
    validate_intro: bool = False
    auto_generate_section: bool = False
    skip_template_submodules: bool = True
    intro_source: str = "first_paragraph"
    heading_level: int = 2
    
    model_config = ConfigDict(extra="ignore")


class StrictSectionRules(BaseModel):
    """Rules for strict section validation.
    
    These rules enforce specific content requirements for predefined sections
    like 'Files' and 'References', and validate H1 header emoji prefixes.
    
    Attributes:
        enabled: Whether strict section validation is enabled
        require_h1_file_folder_emoji: H1 must have :file_folder: emoji prefix
        validate_files_section: Validate 'Files' section contains only links
        validate_references_section: Validate 'References' section contains only links
        links_only_sections: List of section names that must contain only links
    
    Example:
        - H1: "# :file_folder: Chimera-lab"
        - Files section: Only markdown links in list format
        - Link format: [{path}]({path}) for files, [{domain}/{last}]({url}) for URLs
    """
    enabled: bool = True
    require_h1_file_folder_emoji: bool = True
    validate_files_section: bool = True
    validate_references_section: bool = True
    links_only_sections: List[str] = Field(
        default_factory=lambda: ["Files", "References"]
    )
    
    model_config = ConfigDict(extra="ignore")


class EmojiFormatRules(BaseModel):
    """Rules for emoji format validation.
    
    Controls how emojis are validated and auto-fixed in documentation.
    
    Fields:
        enabled: Whether emoji format validation is enabled
        enforce_shortcodes: Require shortcode format (:emoji:) instead of Unicode
        auto_fix_enabled: Whether auto-fixing is enabled for emoji format issues
    """
    enabled: bool = True
    enforce_shortcodes: bool = True
    auto_fix_enabled: bool = True
    
    model_config = ConfigDict(extra="ignore")


class OrderedListRules(BaseModel):
    """Rules for ordered list numbering validation.
    
    Controls validation of ordered list sequential numbering.
    
    Fields:
        enabled: Whether ordered list validation is enabled
        enforce_sequential: Require sequential numbering (1,2,3...) not lazy (1,1,1...)
        auto_fix_enabled: Whether auto-fixing is enabled for list numbering
    """
    enabled: bool = True
    enforce_sequential: bool = True  # Enforce sequential numbering by default
    auto_fix_enabled: bool = True
    
    model_config = ConfigDict(extra="ignore")


class CodeBlockFormatRules(BaseModel):
    """Rules for code block format validation.
    
    Controls validation of code block language specifiers.
    
    Fields:
        enabled: Whether code block format validation is enabled
        require_language: Require language specifier for all code blocks
        detect_language: Attempt to detect language using pygments
        auto_fix_enabled: Whether auto-fixing is enabled (adds detected language)
    """
    enabled: bool = True
    require_language: bool = True
    detect_language: bool = True
    auto_fix_enabled: bool = True
    
    model_config = ConfigDict(extra="ignore")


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
    strict_sections: StrictSectionRules = Field(default_factory=StrictSectionRules)
    emoji_format: EmojiFormatRules = Field(default_factory=EmojiFormatRules)
    ordered_lists: OrderedListRules = Field(default_factory=OrderedListRules)
    code_block_format: CodeBlockFormatRules = Field(default_factory=CodeBlockFormatRules)
    
    @classmethod
    def default(cls) -> "ValidationRules":
        """Default validation rules (repository.template base)."""
        return cls(
            headers=HeaderRules(
                require_emoji_prefix=True,
                check_hierarchy=True,
                check_duplicates=True,
                approved_emojis=[],
                max_depth=6,
                require_single_h1=True,
            ),
            links=LinkRules(
                require_emoji_prefix=True,
                check_external=False,
            ),
            toc=TOCRules(
                enabled=True,
                require_toc=True,
                check_completeness=True,
                check_links=True,
                max_depth=6,
                position="after_h1",
                auto_generate=True,
            ),
            markdown=MarkdownRules(
                enabled=True,
                check_list_spacing=True,
                check_trailing_whitespace=True,
                check_list_markers=True,
                max_line_length=0,
            ),
            template_files=TemplateFileRules(
                enabled=True,
                check_required_files=True,
                require_settings=False,
                required_files=["README.md", ".chimera-lab/meta.json"],
            ),
            submodules=SubmoduleRules(
                enabled=False,
                require_submodules_section=False,
                validate_intro=False,
                auto_generate_section=False,
                skip_template_submodules=True,
                intro_source="first_paragraph",
                heading_level=2,
            ),
            emoji_format=EmojiFormatRules(
                enabled=True,
                enforce_shortcodes=True,
                auto_fix_enabled=True,
            ),
            ordered_lists=OrderedListRules(
                enabled=True,
                enforce_sequential=True,
                auto_fix_enabled=True,
            ),
            code_block_format=CodeBlockFormatRules(
                enabled=True,
                require_language=True,
                detect_language=True,
                auto_fix_enabled=True,
            ),
        )
    
    @classmethod
    def for_topic_template(cls) -> "ValidationRules":
        """Validation rules for topic.template."""
        rules = cls.default()
        rules.submodules.enabled = True
        rules.submodules.require_submodules_section = True
        rules.submodules.validate_intro = True
        rules.submodules.auto_generate_section = True
        rules.toc.require_toc = True
        return rules
    
    @classmethod
    def for_app_template(cls) -> "ValidationRules":
        """Validation rules for app.template."""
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
                "approved_emojis": self.headers.approved_emojis,
                "max_depth": self.headers.max_depth,
                "require_single_h1": self.headers.require_single_h1,
            },
            "links": {
                "enabled": self.links.enabled,
                "require_emoji_prefix": self.links.require_emoji_prefix,
                "check_external": self.links.check_external,
                "emoji_prefixes": self.links.emoji_prefixes,
            },
            "toc": {
                "enabled": self.toc.enabled,
                "require_toc": self.toc.require_toc,
                "check_completeness": self.toc.check_completeness,
                "check_links": self.toc.check_links,
                "max_depth": self.toc.max_depth,
                "position": self.toc.position,
                "auto_generate": self.toc.auto_generate,
            },
            "markdown": {
                "enabled": self.markdown.enabled,
                "check_list_spacing": self.markdown.check_list_spacing,
                "check_trailing_whitespace": self.markdown.check_trailing_whitespace,
                "check_list_markers": self.markdown.check_list_markers,
                "max_line_length": self.markdown.max_line_length,
            },
            "template_files": {
                "enabled": self.template_files.enabled,
                "check_required_files": self.template_files.check_required_files,
                "require_settings": self.template_files.require_settings,
                "required_files": self.template_files.required_files,
            },
            "submodules": {
                "enabled": self.submodules.enabled,
                "require_submodules_section": self.submodules.require_submodules_section,
                "validate_intro": self.submodules.validate_intro,
                "auto_generate_section": self.submodules.auto_generate_section,
                "skip_template_submodules": self.submodules.skip_template_submodules,
                "intro_source": self.submodules.intro_source,
                "heading_level": self.submodules.heading_level,
            },
            "strict_sections": {
                "enabled": self.strict_sections.enabled,
                "require_h1_file_folder_emoji": self.strict_sections.require_h1_file_folder_emoji,
                "validate_files_section": self.strict_sections.validate_files_section,
                "validate_references_section": self.strict_sections.validate_references_section,
                "links_only_sections": self.strict_sections.links_only_sections,
            },
        }
    
    model_config = ConfigDict(extra="ignore")
