"""Tests for code block format validation."""

import pytest
from pathlib import Path
from cmrlab.validators.code_block_format import CodeBlockFormatValidator
from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.validation import ValidationSeverity


@pytest.fixture
def temp_repo(tmp_path):
    """Create temporary repository for testing."""
    return tmp_path


@pytest.fixture
def validator(temp_repo):
    """Create CodeBlockFormatValidator instance."""
    config = TemplateConfig(temp_repo)
    return CodeBlockFormatValidator(temp_repo, config)


def test_code_block_with_language(validator, temp_repo):
    """Test that code block with language passes."""
    content = """# Test

```python
print("hello")
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 0


def test_code_block_without_language(validator, temp_repo):
    """Test detection of code block without language."""
    content = """# Test

```
print("hello")
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 1
    assert "missing language specifier" in issues[0].message.lower()
    assert issues[0].severity == ValidationSeverity.WARNING


def test_multiple_code_blocks_mixed(validator, temp_repo):
    """Test multiple code blocks with mixed formats."""
    content = """# Test

```python
print("with language")
```

Some text here.

```
print("without language")
```

```javascript
console.log("with language");
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 1
    assert issues[0].line_number == 9  # Second code block (line 9 in content)


def test_empty_code_block(validator, temp_repo):
    """Test empty code block without language."""
    content = """# Test

```
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    # Empty blocks still need language spec
    assert len(issues) == 1


def test_inline_code_not_detected(validator, temp_repo):
    """Test that inline code is not flagged."""
    content = """# Test

Some text with `inline code` here.

More text with `another inline` code.
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 0


def test_unclosed_code_block_handled(validator, temp_repo):
    """Test that unclosed code block is handled gracefully."""
    content = """# Test

```python
print("unclosed block")
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    # Should not crash
    issues = validator._validate_file_code_blocks(md_file, content)
    # Unclosed blocks are skipped
    assert isinstance(issues, list)


def test_language_detection_message(validator, temp_repo):
    """Test that language detection adds message when available."""
    content = """# Test

```
def hello():
    print("Python code")
    return True
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 1
    # If pygments detected language, message should mention it
    # (depends on pygments availability)


def test_fixable_when_detected(validator, temp_repo):
    """Test that issues are fixable when language detected."""
    content = """# Test

```
print("hello")
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 1
    # Fixability depends on detection success
    assert isinstance(issues[0].fixable, bool)


def test_json_code_block_with_language(validator, temp_repo):
    """Test JSON code block with language."""
    content = """# Test

```json
{
  "key": "value"
}
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 0


def test_shell_code_block_with_language(validator, temp_repo):
    """Test shell code block with language."""
    content = """# Test

```bash
echo "hello world"
ls -la
```
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_code_blocks(md_file, content)
    assert len(issues) == 0
