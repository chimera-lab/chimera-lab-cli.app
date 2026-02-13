"""Single-pass document rule system with AST-based dispatch.

Unifies validation and fixing into one rule interface.
Rules receive pre-parsed AST elements for type-safe, efficient processing.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pathlib import Path
from enum import Enum

from cmrlab.types.markdown import (
    Header, Link, CodeBlock, ListItem, Table, ParsedDocument
)


class IssueSeverity(Enum):
    """Issue severity levels."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Issue:
    """Represents a documentation issue found by a rule."""
    
    rule_id: str  # e.g., "header-emoji", "link-format"
    severity: IssueSeverity
    line: int
    column: int
    message: str
    fix_available: bool
    context: Dict[str, Any]  # Additional context for fixing
    
    def __str__(self) -> str:
        return f"[{self.severity.value}] Line {self.line}: {self.message} ({self.rule_id})"


@dataclass
class RuleResult:
    """Result of processing a file with a rule."""
    
    rule_id: str
    issues_found: int
    issues_fixed: int
    error: Optional[str] = None


@dataclass
class DocumentContext:
    """Shared context passed to rules during processing."""
    
    file_path: Path
    config: Any  # TemplateConfig
    cache: Dict[str, Any]  # Shared cache across rules
    document: Optional['ParsedDocument'] = None  # Pre-parsed document
    
    def __init__(self, file_path: Path, config: Any = None, document: Optional['ParsedDocument'] = None):
        self.file_path = file_path
        self.config = config
        self.cache = {}
        self.document = document


class DocumentRule(ABC):
    """Base class for AST-based validation + fixing rules.
    
    Rules can implement either:
    - Element-level methods (test_header, test_link, etc.) for per-element checks
    - Document-level method (test_document) for whole-document checks
    - Both for hybrid rules
    
    The processor calls element methods for each element, then document method once.
    """
    
    def __init__(self, config: Any):
        self.config = config
        self._enabled = True
    
    @property
    @abstractmethod
    def rule_id(self) -> str:
        """Unique rule identifier (e.g., 'header-emoji-prefix')."""
        pass
    
    @property
    @abstractmethod
    def severity(self) -> IssueSeverity:
        """Default severity for issues from this rule."""
        pass
    
    # =========================================================================
    # Element-level methods (called per-element, return single issue or None)
    # =========================================================================
    
    def test_header(self, header: Header, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single header for issues.
        
        Override this for per-header checks (e.g., emoji prefix).
        
        Args:
            header: Header element from AST
            ctx: Document context with config and cache
            
        Returns:
            Issue if found, None otherwise
        """
        return None
    
    def test_link(self, link: Link, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single link for issues.
        
        Override this for per-link checks (e.g., emoji prefix).
        
        Args:
            link: Link element from AST
            ctx: Document context
            
        Returns:
            Issue if found, None otherwise
        """
        return None
    
    def test_code_block(self, block: CodeBlock, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single code block for issues.
        
        Override this for per-block checks (e.g., language specifier).
        
        Args:
            block: CodeBlock element from AST
            ctx: Document context
            
        Returns:
            Issue if found, None otherwise
        """
        return None
    
    def test_list_item(self, item: ListItem, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single list item for issues.
        
        Override this for per-item checks.
        
        Args:
            item: ListItem element from AST
            ctx: Document context
            
        Returns:
            Issue if found, None otherwise
        """
        return None
    
    def test_table(self, table: Table, ctx: DocumentContext) -> List[Issue]:
        """Test a single table for issues.
        
        Override this for per-table checks (e.g., column consistency).
        Tables can return multiple issues (one per row with problems).
        
        Args:
            table: Table element from AST
            ctx: Document context
            
        Returns:
            List of issues found (empty if none)
        """
        return []
    
    # =========================================================================
    # Document-level method (called once with full AST)
    # =========================================================================
    
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Test entire document for issues requiring full context.
        
        Override this for document-level checks (e.g., TOC, single-H1, hierarchy).
        
        Args:
            doc: ParsedDocument with all elements
            ctx: Document context
            
        Returns:
            List of issues found (empty if none)
        """
        return []
    
    # =========================================================================
    # Fix methods
    # =========================================================================
    
    @abstractmethod
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Fix a single issue and return modified content.
        
        Args:
            content: Current content
            issue: Issue to fix
            ctx: Document context
            
        Returns:
            Modified content with issue fixed
        """
        pass
    
    # =========================================================================
    # Rule management
    # =========================================================================
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled."""
        return self._enabled
    
    def disable(self):
        """Disable this rule."""
        self._enabled = False
    
    def enable(self):
        """Enable this rule."""
        self._enabled = True
    
    def uses_element_dispatch(self) -> bool:
        """Check if rule uses element-level dispatch.
        
        Returns True if any element method is overridden.
        """
        # Check if any element method is overridden from base
        base_methods = {
            'test_header': DocumentRule.test_header,
            'test_link': DocumentRule.test_link,
            'test_code_block': DocumentRule.test_code_block,
            'test_list_item': DocumentRule.test_list_item,
            'test_table': DocumentRule.test_table,
        }
        for method_name, base_method in base_methods.items():
            if getattr(type(self), method_name) != base_method:
                return True
        return False
    
    def uses_document_dispatch(self) -> bool:
        """Check if rule uses document-level dispatch.
        
        Returns True if test_document is overridden.
        """
        return type(self).test_document != DocumentRule.test_document


class BatchDocumentRule(DocumentRule):
    """Base class for rules that process entire content externally.
    
    Use for external tools (mdformat, pymarkdownlnt) that don't use AST.
    """
    
    @abstractmethod
    def test_document(self, doc: ParsedDocument, ctx: DocumentContext) -> List[Issue]:
        """Test document using external tool.
        
        Args:
            doc: ParsedDocument (use doc.content for raw content)
            ctx: Document context
            
        Returns:
            List of issues from external tool
        """
        pass
    
    @abstractmethod
    def fix_all(self, content: str, issues: List[Issue], ctx: DocumentContext) -> str:
        """Fix all issues at once using external tool.
        
        Args:
            content: Current content
            issues: All issues from test_document()
            ctx: Document context
            
        Returns:
            Modified content with all issues fixed
        """
        pass
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Not implemented for batch rules - use fix_all() instead."""
        raise NotImplementedError(f"{self.rule_id} is a batch rule - use fix_all()")
