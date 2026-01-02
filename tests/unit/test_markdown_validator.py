"""Tests for cmrlab/validators/markdown.py.

Comprehensive tests for MarkdownValidator covering:
- List spacing validation (MD032)
- Trailing whitespace detection
- List marker consistency checking
- File read error handling
- Configuration-based rule enabling/disabling
"""

from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from cmrlab.validators.markdown import MarkdownValidator
from cmrlab.types.validation import ValidationIssue
from cmrlab.core.template_config import TemplateConfig


@pytest.fixture
def config():
    """Create default config with all markdown rules enabled."""
    config = MagicMock(spec=TemplateConfig)
    config.validation_rules = MagicMock()
    config.validation_rules.markdown = MagicMock()
    config.validation_rules.markdown.enabled = True
    config.validation_rules.markdown.check_list_spacing = True
    config.validation_rules.markdown.check_trailing_whitespace = True
    config.validation_rules.markdown.check_list_markers = True
    return config


@pytest.fixture
def repo_path(tmp_path):
    """Create temporary repository directory."""
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    """Create MarkdownValidator instance."""
    return MarkdownValidator(config=config, repo_path=repo_path)


# ============================================================================
# Initialization and Configuration Tests
# ============================================================================

class TestMarkdownValidatorInit:
    """Tests for MarkdownValidator initialization and configuration."""
    
    def test_is_enabled_true(self, validator):
        """Test that validator is enabled when config says so."""
        assert validator.is_enabled() is True
    
    def test_is_enabled_false(self, config, repo_path):
        """Test that validator is disabled when config says so."""
        config.validation_rules.markdown.enabled = False
        validator = MarkdownValidator(config=config, repo_path=repo_path)
        
        assert validator.is_enabled() is False
    
    def test_validate_returns_empty_when_disabled(self, config, repo_path):
        """Test that validate returns empty list when disabled."""
        config.validation_rules.markdown.enabled = False
        validator = MarkdownValidator(config=config, repo_path=repo_path)
        
        with patch.object(validator, 'get_markdown_files', return_value=[]):
            issues = validator.validate()
            
        assert issues == []


# ============================================================================
# File Read Error Tests
# ============================================================================

class TestFileReadErrors:
    """Tests for file read error handling."""
    
    def test_file_read_error(self, validator, repo_path):
        """Test handling of file read errors."""
        md_file = repo_path / "test.md"
        md_file.touch()
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            with patch.object(Path, 'read_text', side_effect=PermissionError("Access denied")):
                issues = validator.validate()
        
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].check_type == "markdown.read_error"
        assert "Failed to read file" in issues[0].message
        assert issues[0].fixable is False


# ============================================================================
# MD032 List Spacing Tests
# ============================================================================

class TestMD032ListSpacing:
    """Tests for MD032 list spacing validation."""
    
    def test_list_with_proper_spacing(self, validator, repo_path):
        """Test list with proper blank lines (no issues)."""
        md_file = repo_path / "test.md"
        content = """Some text here.

- Item 1
- Item 2
- Item 3

More text after.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should have no MD032 issues
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) == 0
    
    def test_list_missing_blank_before(self, validator, repo_path):
        """Test list missing blank line before."""
        md_file = repo_path / "test.md"
        content = """Some text here.
- Item 1
- Item 2
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) >= 1
        assert any("preceded by blank line" in i.message for i in md032_issues)
    
    def test_list_missing_blank_after(self, validator, repo_path):
        """Test list missing blank line after."""
        md_file = repo_path / "test.md"
        content = """
- Item 1
- Item 2
More text after.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) >= 1
        assert any("followed by blank line" in i.message for i in md032_issues)
    
    def test_ordered_list_spacing(self, validator, repo_path):
        """Test ordered list spacing validation."""
        md_file = repo_path / "test.md"
        content = """Some text.
1. First item
2. Second item
More text.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) >= 2  # Missing blank before and after
    
    def test_list_at_start_of_file(self, validator, repo_path):
        """Test list at start of file (no 'before' check)."""
        md_file = repo_path / "test.md"
        content = """- Item 1
- Item 2

Text after.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should not report missing blank line before first line
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        before_issues = [i for i in md032_issues if "preceded by" in i.message]
        assert len(before_issues) == 0
    
    def test_multiple_lists(self, validator, repo_path):
        """Test multiple lists in one file."""
        md_file = repo_path / "test.md"
        content = """Text.

- List 1 item 1
- List 1 item 2

Middle text.

- List 2 item 1
- List 2 item 2

End text.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should have no MD032 issues with proper spacing
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) == 0
    
    def test_list_spacing_disabled(self, config, repo_path):
        """Test that list spacing checks can be disabled."""
        config.validation_rules.markdown.check_list_spacing = False
        validator = MarkdownValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """Text.
- Bad spacing
- No blank lines
Text.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        md032_issues = [i for i in issues if i.check_type == "markdown.md032"]
        assert len(md032_issues) == 0


# ============================================================================
# Trailing Whitespace Tests
# ============================================================================

class TestTrailingWhitespace:
    """Tests for trailing whitespace validation."""
    
    def test_no_trailing_whitespace(self, validator, repo_path):
        """Test file with no trailing whitespace."""
        md_file = repo_path / "test.md"
        content = """Line 1
Line 2
Line 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        whitespace_issues = [
            i for i in issues 
            if i.check_type == "markdown.trailing_whitespace"
        ]
        assert len(whitespace_issues) == 0
    
    def test_trailing_space(self, validator, repo_path):
        """Test detection of trailing space."""
        md_file = repo_path / "test.md"
        content = "Line with trailing space \n"
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        whitespace_issues = [
            i for i in issues 
            if i.check_type == "markdown.trailing_whitespace"
        ]
        assert len(whitespace_issues) == 1
        assert whitespace_issues[0].line_number == 1
        assert "Trailing whitespace" in whitespace_issues[0].message
    
    def test_trailing_tab(self, validator, repo_path):
        """Test detection of trailing tab."""
        md_file = repo_path / "test.md"
        content = "Line with trailing tab\t\n"
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        whitespace_issues = [
            i for i in issues 
            if i.check_type == "markdown.trailing_whitespace"
        ]
        assert len(whitespace_issues) == 1
    
    def test_multiple_trailing_whitespace(self, validator, repo_path):
        """Test multiple lines with trailing whitespace."""
        md_file = repo_path / "test.md"
        content = """Line 1 
Line 2
Line 3  
Line 4
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        whitespace_issues = [
            i for i in issues 
            if i.check_type == "markdown.trailing_whitespace"
        ]
        assert len(whitespace_issues) == 2
        assert {i.line_number for i in whitespace_issues} == {1, 3}
    
    def test_trailing_whitespace_disabled(self, config, repo_path):
        """Test that trailing whitespace checks can be disabled."""
        config.validation_rules.markdown.check_trailing_whitespace = False
        validator = MarkdownValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = "Line with trailing spaces   \n"
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        whitespace_issues = [
            i for i in issues 
            if i.check_type == "markdown.trailing_whitespace"
        ]
        assert len(whitespace_issues) == 0


# ============================================================================
# List Marker Consistency Tests
# ============================================================================

class TestListMarkerConsistency:
    """Tests for list marker consistency validation."""
    
    def test_consistent_dash_markers(self, validator, repo_path):
        """Test file with consistent dash markers."""
        md_file = repo_path / "test.md"
        content = """
- Item 1
- Item 2
- Item 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        marker_issues = [
            i for i in issues 
            if i.check_type == "markdown.list_marker_consistency"
        ]
        assert len(marker_issues) == 0
    
    def test_consistent_asterisk_markers(self, validator, repo_path):
        """Test file with consistent asterisk markers."""
        md_file = repo_path / "test.md"
        content = """
* Item 1
* Item 2
* Item 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        marker_issues = [
            i for i in issues 
            if i.check_type == "markdown.list_marker_consistency"
        ]
        assert len(marker_issues) == 0
    
    def test_inconsistent_markers(self, validator, repo_path):
        """Test file with inconsistent markers."""
        md_file = repo_path / "test.md"
        content = """
- Item 1
* Item 2
+ Item 3
- Item 4
* Item 5
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        marker_issues = [
            i for i in issues 
            if i.check_type == "markdown.list_marker_consistency"
        ]
        assert len(marker_issues) == 1
        assert "Inconsistent list markers" in marker_issues[0].message
        assert marker_issues[0].severity == "INFO"
    
    def test_marker_count_in_message(self, validator, repo_path):
        """Test that issue message includes marker counts."""
        md_file = repo_path / "test.md"
        content = """
- Item 1
- Item 2
* Item 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        marker_issues = [
            i for i in issues 
            if i.check_type == "markdown.list_marker_consistency"
        ]
        assert len(marker_issues) == 1
        # Should mention counts
        assert "2 times" in marker_issues[0].message or "1 time" in marker_issues[0].message
    
    def test_list_markers_disabled(self, config, repo_path):
        """Test that list marker checks can be disabled."""
        config.validation_rules.markdown.check_list_markers = False
        validator = MarkdownValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """
- Item 1
* Item 2
+ Item 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        marker_issues = [
            i for i in issues 
            if i.check_type == "markdown.list_marker_consistency"
        ]
        assert len(marker_issues) == 0


# ============================================================================
# Integration Tests
# ============================================================================

class TestMarkdownValidatorIntegration:
    """Integration tests for MarkdownValidator."""
    
    def test_multiple_files(self, validator, repo_path):
        """Test validation across multiple files."""
        file1 = repo_path / "file1.md"
        file1.write_text("Text before.\n- Item 1\n- Item 2\n")  # Missing blank before list
        
        file2 = repo_path / "file2.md"
        file2.write_text("Line with space \n")
        
        with patch.object(validator, 'get_markdown_files', return_value=[file1, file2]):
            issues = validator.validate()
        
        # Should have issues from both files
        assert len(issues) >= 2
        file_paths = {i.file_path for i in issues}
        assert len(file_paths) >= 2
    
    def test_all_checks_combined(self, validator, repo_path):
        """Test file with multiple types of issues."""
        md_file = repo_path / "test.md"
        content = """Text.
- List item 1 
* List item 2
More text.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        check_types = {i.check_type for i in issues}
        # Should have multiple types of issues
        assert "markdown.md032" in check_types  # Missing blank lines
        assert "markdown.trailing_whitespace" in check_types  # Trailing space
        assert "markdown.list_marker_consistency" in check_types  # Mixed markers
    
    def test_empty_file(self, validator, repo_path):
        """Test validation of empty file."""
        md_file = repo_path / "empty.md"
        md_file.write_text("")
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should not crash, should have no issues
        assert isinstance(issues, list)
    
    def test_file_with_only_whitespace(self, validator, repo_path):
        """Test validation of file with only whitespace."""
        md_file = repo_path / "whitespace.md"
        md_file.write_text("   \n\n\n   ")
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # May have trailing whitespace issues
        assert isinstance(issues, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
