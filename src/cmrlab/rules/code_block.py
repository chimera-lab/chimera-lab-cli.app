"""Code block format rule - validates language specifiers on code blocks.

Uses element-level dispatch for code block validation.
Reports all code blocks without language specifiers and uses Pygments
to suggest the likely language when detection is possible.
"""

from typing import Optional

from cmrlab.core.document_rule import DocumentRule, Issue, IssueSeverity, DocumentContext
from cmrlab.types.markdown import CodeBlock

# Optional: Try to import pygments for language detection
try:
    from pygments.lexers import guess_lexer
    from pygments.util import ClassNotFound
    PYGMENTS_AVAILABLE = True
except ImportError:
    PYGMENTS_AVAILABLE = False


class CodeBlockFormatRule(DocumentRule):
    """Validates that code blocks have language specifiers.
    
    Element-level rule:
    - Flags ALL blocks without language specifiers (warning)
    - Uses pygments to detect and suggest language from content
    - Provides auto-fix when language is detected
    """
    
    @property
    def rule_id(self) -> str:
        return "code-block-language"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.WARNING
    
    def test_code_block(self, code_block: CodeBlock, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single code block for missing language.
        
        Args:
            code_block: CodeBlock element from AST
            ctx: Document context
            
        Returns:
            Issue if language missing, None otherwise
        """
        # Skip if already has language
        if code_block.language:
            return None
        
        # Try to detect language from content using Pygments
        detected_lang = self._detect_language(code_block.content)
        
        if detected_lang:
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=code_block.start_line,
                column=1,
                message=f"Code block missing language specifier (detected: {detected_lang})",
                fix_available=True,
                context={
                    'detected_language': detected_lang,
                    'start_line': code_block.start_line,
                    'end_line': code_block.end_line
                }
            )
        else:
            # Report missing language even if we can't detect it
            return Issue(
                rule_id=self.rule_id,
                severity=self.severity,
                line=code_block.start_line,
                column=1,
                message="Code block missing language specifier",
                fix_available=False,
                context={
                    'detected_language': None,
                    'start_line': code_block.start_line,
                    'end_line': code_block.end_line
                }
            )
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Add language specifier to code block."""
        # Only fix if we have a detected language
        detected_lang = issue.context.get('detected_language')
        if not detected_lang:
            return content
        
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        # Add detected language to fence
        lines[line_idx] = f'```{detected_lang}'
        
        return '\n'.join(lines)
    
    def _detect_language(self, code: str) -> Optional[str]:
        """Detect code language using pygments."""
        if not PYGMENTS_AVAILABLE or not code.strip():
            return None
        
        try:
            lexer = guess_lexer(code.strip())
            
            # Reject generic "Text only" matches
            if lexer.name.lower() in ['text only', 'text']:
                return None
            
            # Return primary alias
            if lexer.aliases:
                return lexer.aliases[0]
            
            return None
        except (ClassNotFound, Exception):
            return None
    
    def is_enabled(self) -> bool:
        """Check if rule is enabled."""
        try:
            return (
                hasattr(self.config, 'validation_rules') and
                hasattr(self.config.validation_rules, 'code_block_format') and
                self.config.validation_rules.code_block_format.enabled
            )
        except AttributeError:
            return True
