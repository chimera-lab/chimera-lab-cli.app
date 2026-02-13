"""Code block format rule - adds language specifiers to code blocks.

Uses element-level dispatch for code block validation.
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
    """Adds language specifiers to code blocks when language can be detected.
    
    Element-level rule:
    - Only flags blocks without language specifiers
    - Uses pygments to detect language from content
    - Only suggests when detection is confident
    """
    
    @property
    def rule_id(self) -> str:
        return "code-block-language"
    
    @property
    def severity(self) -> IssueSeverity:
        return IssueSeverity.INFO
    
    def test_code_block(self, code_block: CodeBlock, ctx: DocumentContext) -> Optional[Issue]:
        """Test a single code block for missing language.
        
        Args:
            code_block: CodeBlock element from AST
            ctx: Document context
            
        Returns:
            Issue if language missing and detectable, None otherwise
        """
        if not PYGMENTS_AVAILABLE:
            return None  # Cannot detect without pygments
        
        # Skip if already has language
        if code_block.language:
            return None
        
        # Try to detect language from content
        detected_lang = self._detect_language(code_block.content)
        if not detected_lang:
            return None
        
        return Issue(
            rule_id=self.rule_id,
            severity=self.severity,
            line=code_block.start_line,
            column=1,
            message=f"Code block missing language (detected: {detected_lang})",
            fix_available=True,
            context={
                'detected_language': detected_lang,
                'start_line': code_block.start_line,
                'end_line': code_block.end_line
            }
        )
    
    def fix(self, content: str, issue: Issue, ctx: DocumentContext) -> str:
        """Add language specifier to code block."""
        lines = content.split('\n')
        line_idx = issue.line - 1
        
        if line_idx >= len(lines):
            return content
        
        # Add detected language to fence
        detected_lang = issue.context['detected_language']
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
