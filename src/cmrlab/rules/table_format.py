"""Table format rule (MD060) - validates GFM table structure.

Uses element-level dispatch for table validation.
"""

from typing import List

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import Table


class TableFormatRule(DocumentRule):
    """Validates GFM table formatting and structure.
    
    Element-level rule:
    - Checks consistent column counts across all rows
    - Validates separator row format
    - Reports issues per table
    """
    
    @property
    def rule_id(self) -> str:
        return "table-format"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.ERROR
    
    def test_table(self, table: Table, ctx: DocumentContext) -> List[Issue]:
        """Test a single table for formatting issues.
        
        Args:
            table: Table element from AST
            ctx: Document context
            
        Returns:
            List of issues found in this table
        """
        issues: List[Issue] = []
        
        if len(table.rows) < 2:
            # Not enough rows for a valid table
            return issues
        
        # Check separator row (second row)
        if len(table.rows) > 1:
            sep_row = table.rows[1]
            if not sep_row.is_separator:
                issues.append(Issue(
                    rule_id=self.rule_id,
                    severity=self.severity,
                    line=sep_row.line,
                    column=1,
                    message="Table separator row must contain at least 3 dashes per column (e.g., | --- |)",
                    fix_available=False,
                    context={'row_content': sep_row.cells}
                ))
                return issues  # Can't validate further without proper separator
        
        # Check consistent column counts
        expected_cols = table.column_count
        for row in table.rows:
            if row.column_count != expected_cols:
                issues.append(Issue(
                    rule_id=self.rule_id,
                    severity=self.severity,
                    line=row.line,
                    column=1,
                    message=f"Inconsistent column count: expected {expected_cols}, got {row.column_count}",
                    fix_available=False,
                    context={
                        'expected_cols': expected_cols,
                        'actual_cols': row.column_count,
                        'row_cells': row.cells
                    }
                ))
        
        return issues
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Table format issues cannot be auto-fixed (require manual correction)."""
        return content
