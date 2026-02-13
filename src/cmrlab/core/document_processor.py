"""Single-pass document processor with AST-based dispatch.

Parses each file once into AST, dispatches to rules by element type.
Streams results as they are found.
"""

from pathlib import Path
from typing import List, Dict, Any, Iterator, Tuple
from dataclasses import dataclass

from cmrlab.core.document_rule import (
    DocumentRule, Issue, RuleResult, BatchDocumentRule, IssueSeverity, DocumentContext
)
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.types.markdown import ParsedDocument


@dataclass
class ProcessingResult:
    """Result of processing a single file."""
    
    file_path: Path
    issues: List[Issue]
    fixes_applied: int
    rules_run: int
    error: str = None
    content_modified: bool = False


class DocumentProcessor:
    """AST-based processor: parse once, dispatch to rules by element type.
    
    Architecture:
    1. Read file ONCE
    2. Parse into AST ONCE (headers, links, code_blocks, tables, etc.)
    3. For each rule:
       - Dispatch to element methods (test_header, test_link, etc.)
       - Dispatch to document method (test_document)
       - Fix issues if mode='fix'
    4. Write file ONCE if modified
    
    Benefits:
    - Single I/O operation per file
    - Single parse operation per file
    - Type-safe AST elements (Header, Link, CodeBlock, Table)
    - No duplicate parsing in rules
    - Streaming results (report as found)
    """
    
    def __init__(self, rules: List[DocumentRule], config: Any = None):
        """Initialize processor with rules.
        
        Args:
            rules: List of rules to apply
            config: Template configuration
        """
        self.rules = [r for r in rules if r.is_enabled()]
        self.config = config
        self.parser = MarkdownASTParser()
    
    def process_file(
        self,
        file_path: Path,
        mode: str = 'validate'
    ) -> Iterator[Tuple[Issue, bool]]:
        """Process a single file with all rules using AST dispatch.
        
        Single-pass design:
        - Read file once
        - Parse into AST once
        - Dispatch to rules by element type
        - Fix issues if mode='fix'
        - Write once if modified
        
        Args:
            file_path: Path to file
            mode: 'validate' (test only) or 'fix' (test + fix)
            
        Yields:
            Tuples of (issue, was_fixed)
        """
        if not file_path.exists():
            error_issue = Issue(
                rule_id="file-check",
                severity=IssueSeverity.ERROR,
                line=0,
                column=0,
                message=f"File not found: {file_path}",
                fix_available=False,
                context={}
            )
            yield (error_issue, False)
            return
        
        # Read and parse ONCE
        try:
            doc = self.parser.parse_file(file_path)
        except Exception as e:
            error_issue = Issue(
                rule_id="file-parse",
                severity=IssueSeverity.ERROR,
                line=0,
                column=0,
                message=f"Failed to parse file: {e}",
                fix_available=False,
                context={}
            )
            yield (error_issue, False)
            return
        
        content = doc.content
        original_content = content
        content_modified = False
        batch_rules: Dict[str, Tuple[BatchDocumentRule, List[Issue]]] = {}
        
        # Create shared context (includes pre-parsed document)
        ctx = DocumentContext(file_path=file_path, config=self.config, document=doc)
        
        # Process each rule
        for rule in self.rules:
            try:
                issues: List[Issue] = []
                
                # Element-level dispatch
                if rule.uses_element_dispatch():
                    # Headers
                    for header in doc.headers:
                        if issue := rule.test_header(header, ctx):
                            issues.append(issue)
                    
                    # Links
                    for link in doc.links:
                        if issue := rule.test_link(link, ctx):
                            issues.append(issue)
                    
                    # Code blocks
                    for block in doc.code_blocks:
                        if issue := rule.test_code_block(block, ctx):
                            issues.append(issue)
                    
                    # List items
                    for item in doc.list_items:
                        if issue := rule.test_list_item(item, ctx):
                            issues.append(issue)
                    
                    # Tables (returns list of issues)
                    for table in doc.tables:
                        table_issues = rule.test_table(table, ctx)
                        issues.extend(table_issues)
                
                # Document-level dispatch
                if rule.uses_document_dispatch():
                    doc_issues = rule.test_document(doc, ctx)
                    issues.extend(doc_issues)
                
                if not issues:
                    continue
                
                # Handle batch rules differently
                if isinstance(rule, BatchDocumentRule):
                    batch_rules[rule.rule_id] = (rule, issues)
                    for issue in issues:
                        yield (issue, False)
                else:
                    # Fix issues one by one
                    for issue in issues:
                        yield (issue, False)
                        
                        if mode == 'fix' and issue.fix_available:
                            try:
                                fixed_content = rule.fix(content, issue, ctx)
                                if fixed_content != content:
                                    content = fixed_content
                                    content_modified = True
                                    yield (issue, True)
                            except Exception:
                                pass
            
            except Exception as e:
                error_issue = Issue(
                    rule_id=rule.rule_id,
                    severity=IssueSeverity.ERROR,
                    line=0,
                    column=0,
                    message=f"Rule failed: {e}",
                    fix_available=False,
                    context={}
                )
                yield (error_issue, False)
        
        # Process batch rules
        if mode == 'fix' and batch_rules:
            for rule_id, (rule, issues) in batch_rules.items():
                try:
                    fixed_content = rule.fix_all(content, issues, ctx)
                    if fixed_content != content:
                        content = fixed_content
                        content_modified = True
                        for issue in issues:
                            yield (issue, True)
                except Exception:
                    pass
        
        # Write ONCE if modified
        if content_modified and content != original_content:
            try:
                file_path.write_text(content, encoding='utf-8')
            except Exception as e:
                error_issue = Issue(
                    rule_id="file-write",
                    severity=IssueSeverity.ERROR,
                    line=0,
                    column=0,
                    message=f"Failed to write file: {e}",
                    fix_available=False,
                    context={}
                )
                yield (error_issue, False)
    
    def get_summary(self, results: List[Tuple[Issue, bool]]) -> Dict[str, int]:
        """Get summary statistics from results.
        
        Args:
            results: List of (issue, was_fixed) tuples
            
        Returns:
            Dictionary with counts
        """
        summary = {
            'total_issues': len(results),
            'errors': sum(1 for i, _ in results if i.severity == IssueSeverity.ERROR),
            'warnings': sum(1 for i, _ in results if i.severity == IssueSeverity.WARNING),
            'info': sum(1 for i, _ in results if i.severity == IssueSeverity.INFO),
            'fixed': sum(1 for _, was_fixed in results if was_fixed),
        }
        return summary
