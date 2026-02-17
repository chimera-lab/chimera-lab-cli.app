"""Rule factory for creating document processing rules.

Provides functions to create and configure rules for the DocumentProcessor
based on template configuration and command options.

Note: Rule class imports are done lazily inside create_all_rules() to improve
CLI startup time. This avoids loading pymarkdown (~150ms) and other heavy
dependencies until validation/fix commands are actually invoked.
"""

from pathlib import Path
from typing import List, Optional, Set, TYPE_CHECKING

from cmrlab.core.document_rule import DocumentRule
from cmrlab.core.template_config import TemplateConfig

# Type hints only - not imported at runtime
if TYPE_CHECKING:
    pass


def create_all_rules(config: TemplateConfig) -> List[DocumentRule]:
    """Create all available rules.

    Args:
        config: Template configuration

    Returns:
        List of all document rules
    
    Note:
        Imports are done inside this function to enable lazy loading.
        This improves CLI startup time by ~200ms.
    """
    # Lazy imports - only loaded when validation/fix is actually run
    from cmrlab.rules.header_emoji import HeaderEmojiRule
    from cmrlab.rules.link_format import LinkFormatRule
    from cmrlab.rules.ordered_list import OrderedListRule
    from cmrlab.rules.code_block import CodeBlockFormatRule
    from cmrlab.rules.header_hierarchy import HeaderHierarchyRule
    from cmrlab.rules.toc import TOCRule
    from cmrlab.rules.mdformat import MdformatRule
    from cmrlab.rules.pymarkdown_lint import PymarkdownLintRule
    from cmrlab.rules.table_format import TableFormatRule
    from cmrlab.rules.typed_header_content import TypedHeaderContentRule
    from cmrlab.rules.header_inheritance import HeaderInheritanceRule
    from cmrlab.rules.broken_link import BrokenLinkRule

    return [
        HeaderEmojiRule(config),
        TypedHeaderContentRule(config),
        HeaderInheritanceRule(config),
        LinkFormatRule(config),
        BrokenLinkRule(config),
        OrderedListRule(config),
        CodeBlockFormatRule(config),
        HeaderHierarchyRule(config),
        TOCRule(config),
        TableFormatRule(config),
        MdformatRule(config),
        PymarkdownLintRule(config),
    ]


def create_rules_by_name(
    config: TemplateConfig,
    rule_names: Optional[Set[str]] = None
) -> List[DocumentRule]:
    """Create specific rules by name.

    Args:
        config: Template configuration
        rule_names: Set of rule IDs to include (None = all rules)

    Returns:
        List of requested document rules
    """
    all_rules = create_all_rules(config)

    if rule_names is None:
        return all_rules

    # Filter by rule_id
    return [r for r in all_rules if r.rule_id in rule_names]


def get_rule_categories() -> dict:
    """Get mapping of rule categories to rule IDs.

    Returns:
        Dictionary mapping category names to rule ID sets
    """
    return {
        'headers': {'header-emoji-prefix', 'header-hierarchy', 'typed-header-content', 'header-inheritance'},
        'links': {'link-format', 'broken-link'},
        'lists': {'ordered-list-numbering'},
        'code': {'code-block-language'},
        'toc': {'toc-generation'},
        'tables': {'table-format'},
        'formatting': {'mdformat', 'pymarkdownlnt'},
        'all': {
            'header-emoji-prefix',
            'header-hierarchy',
            'typed-header-content',
            'header-inheritance',
            'link-format',
            'broken-link',
            'ordered-list-numbering',
            'code-block-language',
            'toc-generation',
            'table-format',
            'mdformat',
            'pymarkdownlnt',
        }
    }


def create_rules_by_category(
    config: TemplateConfig,
    categories: Optional[Set[str]] = None
) -> List[DocumentRule]:
    """Create rules filtered by category.

    Args:
        config: Template configuration
        categories: Set of category names (None = all categories)

    Returns:
        List of document rules from specified categories
    """
    if categories is None or 'all' in categories:
        return create_all_rules(config)

    rule_categories = get_rule_categories()

    # Collect all rule IDs from requested categories
    rule_ids = set()
    for category in categories:
        if category in rule_categories:
            rule_ids.update(rule_categories[category])

    return create_rules_by_name(config, rule_ids)


def list_available_rules() -> List[tuple]:
    """Get list of available rules with metadata.

    Returns:
        List of (rule_id, category, description) tuples
    """
    return [
        ('header-emoji-prefix', 'headers', 'Ensure headers have emoji prefixes'),
        ('header-hierarchy', 'headers', 'Validate header level progression (H1→H2→H3)'),
        ('typed-header-content', 'headers', 'Validate H2 headers against typed registry'),
        ('header-inheritance', 'headers', 'H3+ inherit parent emoji; Step only under Guides'),
        ('link-format', 'links', 'Enforce emoji prefixes on markdown links'),
        ('broken-link', 'links', 'Detect broken file references'),
        ('ordered-list-numbering', 'lists', 'Fix incorrect list numbering'),
        ('code-block-language', 'code', 'Add language specifiers to code blocks'),
        ('toc-generation', 'toc', 'Generate/update Table of Contents'),
        ('table-format', 'tables', 'Validate GFM table structure (MD060)'),
        ('mdformat', 'formatting', 'Standard markdown formatting (mdformat)'),
        ('pymarkdownlnt', 'formatting', 'Comprehensive markdown linting (47+ rules)'),
    ]
