"""Test command for new single-pass architecture.

Demonstrates:
- Single file read/write
- Streaming output
- Unified test + fix
- No content comparison
"""

from pathlib import Path
from cmrlab.core.template_config import TemplateConfig
from cmrlab.core.document_processor import DocumentProcessor
from cmrlab.rules.header_emoji import HeaderEmojiRule
from cmrlab.rules.link_format import LinkFormatRule
from cmrlab.rules.ordered_list import OrderedListRule
from cmrlab.rules.code_block import CodeBlockFormatRule
from cmrlab.rules.header_hierarchy import HeaderHierarchyRule
from cmrlab.rules.toc import TOCRule
from cmrlab.rules.mdformat import MdformatRule
from cmrlab.rules.pymarkdown_lint import PymarkdownLintRule
from cmrlab.utils.console import console


def test_new_architecture(file_path: str, mode: str = 'validate'):
    """Test the new single-pass architecture.
    
    Args:
        file_path: Path to markdown file
        mode: 'validate' or 'fix'
    """
    path = Path(file_path).resolve()
    
    if not path.exists():
        console.print(f"[red]File not found:[/red] {file_path}")
        return
    
    # Load config
    repo_path = path.parent
    config = TemplateConfig(repo_path)
    
    # Create rules (all 8 migrated rules)
    rules = [
        HeaderEmojiRule(config),
        LinkFormatRule(config),
        OrderedListRule(config),
        CodeBlockFormatRule(config),
        HeaderHierarchyRule(config),
        TOCRule(config),
        MdformatRule(config),
        PymarkdownLintRule(config),
    ]
    
    # Create processor
    processor = DocumentProcessor(rules)
    
    # Process file (single pass, streaming output)
    console.print(f"\n[bold]Processing:[/bold] {path.name} (mode={mode})\n")
    
    issues_found = []
    fixes_applied = []
    
    for issue, was_fixed in processor.process_file(path, mode=mode):
        issues_found.append(issue)
        
        # Streaming output - report immediately
        status = "✓ FIXED" if was_fixed else "✗ FOUND"
        color = "green" if was_fixed else "yellow"
        console.print(f"[{color}]{status}[/{color}] {issue}")
        
        if was_fixed:
            fixes_applied.append(issue)
    
    # Summary
    console.print(f"\n[bold]Summary:[/bold]")
    console.print(f"  Issues found: {len(issues_found)}")
    console.print(f"  Fixes applied: {len(fixes_applied)}")
    
    if mode == 'validate' and issues_found:
        console.print(f"\n[yellow]Run with mode='fix' to apply fixes[/yellow]")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m cmrlab.rules.test_architecture <file> [validate|fix]")
        sys.exit(1)
    
    file_path = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else 'validate'
    
    test_new_architecture(file_path, mode)
