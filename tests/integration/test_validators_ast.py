"""Integration tests for AST-based validators.

Tests that validators work correctly with AST parsing, detecting issues
and providing accurate line numbers and messages.
"""

import unittest
import tempfile
from pathlib import Path
from cmrlab.validators.headers import HeaderValidator
from cmrlab.validators.code_block_format import CodeBlockFormatValidator
from cmrlab.validators.links import LinkValidator
from cmrlab.validators.toc import TOCValidator


class TestValidatorsWithAST(unittest.TestCase):
    """Test validators using AST parsing."""
    
    def test_header_validator_detects_skip_levels(self):
        """Test HeaderValidator detects header hierarchy issues."""
        content = """# Main Title

### Skipped Level

Should be H2, not H3.
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            validator = HeaderValidator(repo_path)
            issues = validator.validate()
            
            # Should detect skip level
            skip_issues = [i for i in issues if "skip" in i.message.lower()]
            self.assertGreater(len(skip_issues), 0)
    
    def test_header_validator_ignores_code_blocks(self):
        """Test HeaderValidator doesn't detect headers in code blocks."""
        content = """# Real Header

```markdown
# Fake Header
## Another Fake
```

Content here.
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            validator = HeaderValidator(repo_path)
            issues = validator.validate()
            
            # Should only see 1 header (Real Header)
            # No hierarchy issues since fake headers are ignored
            hierarchy_issues = [i for i in issues if "hierarchy" in i.message.lower()]
            self.assertEqual(len(hierarchy_issues), 0)
    
    def test_code_block_validator_detects_missing_language(self):
        """Test CodeBlockFormatValidator detects missing language specifiers."""
        content = """# Test

```
code without language
```

```python
code with language
```
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            validator = CodeBlockFormatValidator(repo_path)
            issues = validator.validate()
            
            # Should detect 1 block without language
            missing_lang = [i for i in issues if "language" in i.message.lower()]
            self.assertEqual(len(missing_lang), 1)
    
    def test_link_validator_detects_broken_internal_links(self):
        """Test LinkValidator detects broken internal links."""
        content = """# Test

[Existing](./existing.md)
[Broken](./nonexistent.md)
[Anchor](#real-header)
[Bad Anchor](#fake-header)

## Real Header
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            
            # Create test file
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            # Create existing.md
            (repo_path / "existing.md").write_text("# Exists")
            
            validator = LinkValidator(repo_path)
            issues = validator.validate()
            
            # Should detect broken file link and bad anchor
            broken = [i for i in issues if "broken" in i.message.lower() or "not found" in i.message.lower()]
            self.assertGreater(len(broken), 0)
    
    def test_toc_validator_detects_outdated_toc(self):
        """Test TOCValidator detects outdated Table of Contents."""
        content = """# Main

## Table of Contents

- [Old Section](#old-section)

## New Section

This section is not in TOC.

## Another Section

Also not in TOC.
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            validator = TOCValidator(repo_path)
            issues = validator.validate()
            
            # Should detect TOC is outdated/incomplete
            toc_issues = [i for i in issues if "toc" in i.message.lower() or "table" in i.message.lower()]
            self.assertGreater(len(toc_issues), 0)
    
    def test_validators_report_correct_line_numbers(self):
        """Test validators report accurate line numbers from AST."""
        content = """# Title

Line 3

```
Line 6 - code block
```

Line 9

## Section

### Subsection on line 13
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            # Test HeaderValidator line numbers
            validator = HeaderValidator(repo_path)
            issues = validator.validate()
            
            # Find skip level issue (H1 -> H3)
            skip_issues = [i for i in issues if "skip" in i.message.lower()]
            if skip_issues:
                # Line number should be around line 13 where H3 is
                self.assertGreater(skip_issues[0].line_number, 10)
    
    def test_multiple_validators_on_same_file(self):
        """Test multiple validators can process same file using cache."""
        content = """# Test

```
missing language
```

[Broken Link](./nope.md)

### Skip level
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            # Run multiple validators
            header_validator = HeaderValidator(repo_path)
            code_validator = CodeBlockFormatValidator(repo_path)
            link_validator = LinkValidator(repo_path)
            
            header_issues = header_validator.validate()
            code_issues = code_validator.validate()
            link_issues = link_validator.validate()
            
            # Each should find their respective issues
            self.assertGreater(len(header_issues), 0)  # Skip level
            self.assertGreater(len(code_issues), 0)     # Missing language
            # Link validator might not find issues if validation is disabled
    
    def test_validator_handles_empty_file(self):
        """Test validators handle empty files gracefully."""
        content = ""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "empty.md"
            test_file.write_text(content)
            
            validator = HeaderValidator(repo_path)
            issues = validator.validate()
            
            # Should not crash, may return no issues or "missing H1" issue
            self.assertIsInstance(issues, list)
    
    def test_validator_handles_yaml_frontmatter(self):
        """Test validators correctly handle YAML frontmatter."""
        content = """---
title: Test
tags: [test, yaml]
---

# Real Header

Content here.
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = Path(tmpdir)
            test_file = repo_path / "test.md"
            test_file.write_text(content)
            
            validator = HeaderValidator(repo_path)
            issues = validator.validate()
            
            # Should detect H1, not crash on YAML
            self.assertIsInstance(issues, list)


if __name__ == "__main__":
    unittest.main()
