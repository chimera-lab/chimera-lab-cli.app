"""Simple test for MarkdownFixer functionality.

This is a quick validation test for the AST-based fixer.
Run with: python3 tests/test_fixer_simple.py
"""

from pathlib import Path
import tempfile
from cmrlab.fixers.markdown_fixer import MarkdownFixer


def test_fix_missing_language():
    """Test adding language specifiers to code blocks."""
    content = """# Test Document

Some text.

```
def hello():
    print("world")
```

More text.

```python
print("already has language")
```
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(content)
        temp_path = Path(f.name)
    
    try:
        fixer = MarkdownFixer()
        result = fixer.fix_missing_language(temp_path, default_language="python")
        
        assert result.success
        assert result.changes_made == 1  # Only one block missing language
        
        # Verify content
        fixed_content = temp_path.read_text()
        assert "```python\ndef hello():" in fixed_content
        
        print("✅ test_fix_missing_language PASSED")
        return True
    finally:
        temp_path.unlink()


def test_fix_header_hierarchy():
    """Test fixing header hierarchy skip levels."""
    content = """# Main Title

### Skipped H2

Should be H2, not H3.

#### This should be H3
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(content)
        temp_path = Path(f.name)
    
    try:
        fixer = MarkdownFixer()
        result = fixer.fix_header_hierarchy(temp_path)
        
        assert result.success
        assert result.changes_made == 2  # Both headers corrected
        
        # Verify content
        fixed_content = temp_path.read_text()
        assert "## Skipped H2" in fixed_content
        assert "### This should be H3" in fixed_content
        
        print("✅ test_fix_header_hierarchy PASSED")
        return True
    finally:
        temp_path.unlink()


def test_regenerate_toc():
    """Test regenerating Table of Contents."""
    content = """# :file_folder: Test Document

## :telescope: Introduction

Some intro text.

## :gear: Configuration

Config details.

### :wrench: Settings

Nested section.

## :books: References

Links here.
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(content)
        temp_path = Path(f.name)
    
    try:
        fixer = MarkdownFixer()
        result = fixer.regenerate_toc(temp_path)
        
        assert result.success
        assert result.changes_made > 0  # TOC entries created
        
        # Verify TOC was created
        fixed_content = temp_path.read_text()
        print(f"\nGenerated TOC content:\n{fixed_content}\n")
        assert "## :book: Table of Contents" in fixed_content
        assert "[Introduction](#introduction)" in fixed_content or ":telescope: Introduction" in fixed_content
        assert "[Configuration](#configuration)" in fixed_content or ":gear: Configuration" in fixed_content
        assert "[References](#references)" in fixed_content or ":books: References" in fixed_content
        
        print("✅ test_regenerate_toc PASSED")
        return True
    finally:
        temp_path.unlink()


def test_dry_run():
    """Test dry-run mode doesn't modify files."""
    content = """# Test

```
code without language
```
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(content)
        temp_path = Path(f.name)
    
    try:
        fixer = MarkdownFixer()
        result = fixer.fix_missing_language(temp_path, dry_run=True)
        
        assert result.success
        assert result.changes_made == 1
        
        # Verify file NOT modified
        unchanged_content = temp_path.read_text()
        assert unchanged_content == content
        
        print("✅ test_dry_run PASSED")
        return True
    finally:
        temp_path.unlink()


if __name__ == "__main__":
    print("\n🧪 Testing MarkdownFixer...\n")
    
    tests = [
        test_fix_missing_language,
        test_fix_header_hierarchy,
        test_regenerate_toc,
        test_dry_run,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__} FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
        except Exception as e:
            print(f"❌ {test.__name__} ERROR: {e}")
            failed += 1
    
    print(f"\n{'='*50}")
    print(f"Results: {passed} passed, {failed} failed")
    print(f"{'='*50}\n")
    
    exit(0 if failed == 0 else 1)
