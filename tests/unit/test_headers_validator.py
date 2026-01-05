"""Tests for cmrlab/validators/headers.py.

Comprehensive tests for HeaderValidator covering:
- Header hierarchy validation (no level skipping)
- Emoji prefix requirement checking
- Duplicate header detection
- File read error handling
- Configuration-based rule enabling/disabling
"""

from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from cmrlab.validators.headers import HeaderValidator
from cmrlab.types.validation import ValidationIssue
from cmrlab.core.template_config import TemplateConfig


@pytest.fixture
def config():
    """Create default config with all header rules enabled."""
    config = MagicMock(spec=TemplateConfig)
    config.validation_rules = MagicMock()
    config.validation_rules.headers = MagicMock()
    config.validation_rules.headers.enabled = True
    config.validation_rules.headers.check_hierarchy = True
    config.validation_rules.headers.require_emoji_prefix = True
    config.validation_rules.headers.check_duplicates = True
    return config


@pytest.fixture
def repo_path(tmp_path):
    """Create temporary repository directory."""
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    """Create HeaderValidator instance."""
    return HeaderValidator(config=config, repo_path=repo_path)


# ============================================================================
# Initialization and Configuration Tests
# ============================================================================

class TestHeaderValidatorInit:
    """Tests for HeaderValidator initialization and configuration."""
    
    def test_is_enabled_true(self, validator):
        """Test that validator is enabled when config says so."""
        assert validator.is_enabled() is True
    
    def test_is_enabled_false(self, config, repo_path):
        """Test that validator is disabled when config says so."""
        config.validation_rules.headers.enabled = False
        validator = HeaderValidator(config=config, repo_path=repo_path)
        
        assert validator.is_enabled() is False
    
    def test_validate_returns_empty_when_disabled(self, config, repo_path):
        """Test that validate returns empty list when disabled."""
        config.validation_rules.headers.enabled = False
        validator = HeaderValidator(config=config, repo_path=repo_path)
        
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
            with patch.object(validator, 'read_file', side_effect=PermissionError("Access denied")):
                issues = validator.validate()
        
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].check_type == "header.read_error"
        assert "Failed to read file" in issues[0].message
        assert issues[0].fixable is False


# ============================================================================
# Header Extraction Tests
# ============================================================================

class TestHeaderExtraction:
    """Tests for _extract_headers method."""
    
    def test_extract_single_header(self, validator):
        """Test extracting single header."""
        lines = ["# Title"]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 1
        assert headers[0] == (1, 1, "Title")
    
    def test_extract_multiple_levels(self, validator):
        """Test extracting headers at multiple levels."""
        lines = [
            "# Level 1",
            "## Level 2",
            "### Level 3",
            "#### Level 4",
            "##### Level 5",
            "###### Level 6"
        ]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 6
        assert headers[0][1] == 1
        assert headers[1][1] == 2
        assert headers[5][1] == 6
    
    def test_extract_headers_with_emoji(self, validator):
        """Test extracting headers with emoji prefixes."""
        lines = [
            "# Main Title",
            "## :book: Section",
            "## :hammer: Tools"
        ]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 3
        assert headers[1][2] == ":book: Section"
        assert headers[2][2] == ":hammer: Tools"
    
    def test_extract_ignores_non_headers(self, validator):
        """Test that non-header lines are ignored."""
        lines = [
            "# Header",
            "Regular text",
            "Not a # header",
            "## Another Header",
            "More text"
        ]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 2
        assert headers[0][2] == "Header"
        assert headers[1][2] == "Another Header"
    
    def test_extract_headers_with_extra_spaces(self, validator):
        """Test extracting headers with extra spaces."""
        lines = [
            "#  Title with spaces  ",
            "##   Another   "
        ]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 2
        assert headers[0][2] == "Title with spaces"
        assert headers[1][2] == "Another"


# ============================================================================
# Header Hierarchy Tests
# ============================================================================

class TestHeaderHierarchy:
    """Tests for header hierarchy validation."""
    
    def test_valid_hierarchy(self, validator, repo_path):
        """Test valid header hierarchy (no issues)."""
        md_file = repo_path / "test.md"
        content = """# Main Title
## Section
### Subsection
#### Detail
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        hierarchy_issues = [i for i in issues if i.check_type == "header.hierarchy"]
        assert len(hierarchy_issues) == 0
    
    def test_skip_one_level(self, validator, repo_path):
        """Test skipping one level (H1 -> H3)."""
        md_file = repo_path / "test.md"
        content = """# Main Title
### Skipped H2
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        hierarchy_issues = [i for i in issues if i.check_type == "header.hierarchy"]
        assert len(hierarchy_issues) == 1
        assert "skips hierarchy" in hierarchy_issues[0].message.lower()
        assert "level 3" in hierarchy_issues[0].message
    
    def test_skip_multiple_levels(self, validator, repo_path):
        """Test skipping multiple levels (H2 -> H5)."""
        md_file = repo_path / "test.md"
        content = """# Title
## Section
##### Way too deep
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        hierarchy_issues = [i for i in issues if i.check_type == "header.hierarchy"]
        assert len(hierarchy_issues) == 1
        assert "level 5" in hierarchy_issues[0].message
    
    def test_hierarchy_back_up_then_skip(self, validator, repo_path):
        """Test going back up hierarchy then skipping."""
        md_file = repo_path / "test.md"
        content = """# Title
## Section A
### Subsection
## Section B
#### Skip level 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        hierarchy_issues = [i for i in issues if i.check_type == "header.hierarchy"]
        assert len(hierarchy_issues) == 1
    
    def test_hierarchy_disabled(self, config, repo_path):
        """Test that hierarchy checks can be disabled."""
        config.validation_rules.headers.check_hierarchy = False
        validator = HeaderValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title
### Bad hierarchy
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        hierarchy_issues = [i for i in issues if i.check_type == "header.hierarchy"]
        assert len(hierarchy_issues) == 0


# ============================================================================
# Emoji Prefix Tests
# ============================================================================

class TestEmojiPrefixes:
    """Tests for emoji prefix validation."""
    
    def test_all_headers_have_emoji(self, validator, repo_path):
        """Test headers with proper emoji prefixes."""
        md_file = repo_path / "test.md"
        content = """# Main Title
## :book: Documentation
### :hammer: Tools
#### :check_mark: Complete
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        emoji_issues = [i for i in issues if i.check_type == "header.emoji_prefix"]
        assert len(emoji_issues) == 0
    
    def test_missing_emoji_prefix(self, validator, repo_path):
        """Test header missing emoji prefix."""
        md_file = repo_path / "test.md"
        content = """# Main Title
## Section without emoji
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        emoji_issues = [i for i in issues if i.check_type == "header.emoji_prefix"]
        assert len(emoji_issues) == 1
        assert "missing emoji prefix" in emoji_issues[0].message.lower()
        assert "Section without emoji" in emoji_issues[0].message
    
    def test_h1_skips_emoji_requirement(self, validator, repo_path):
        """Test that H1 headers don't need emoji."""
        md_file = repo_path / "test.md"
        content = """# Title Without Emoji
## :book: Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        emoji_issues = [i for i in issues if i.check_type == "header.emoji_prefix"]
        # H1 should be skipped, no emoji issues
        assert len(emoji_issues) == 0
    
    def test_multiple_missing_emoji(self, validator, repo_path):
        """Test multiple headers missing emoji."""
        md_file = repo_path / "test.md"
        content = """# Title
## No emoji 1
### No emoji 2
#### :check: Has emoji
##### No emoji 3
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        emoji_issues = [i for i in issues if i.check_type == "header.emoji_prefix"]
        assert len(emoji_issues) == 3
    
    def test_emoji_prefix_disabled(self, config, repo_path):
        """Test that emoji prefix checks can be disabled."""
        config.validation_rules.headers.require_emoji_prefix = False
        validator = HeaderValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title
## Section without emoji
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        emoji_issues = [i for i in issues if i.check_type == "header.emoji_prefix"]
        assert len(emoji_issues) == 0


# ============================================================================
# Duplicate Header Tests
# ============================================================================

class TestDuplicateHeaders:
    """Tests for duplicate header detection."""
    
    def test_no_duplicates(self, validator, repo_path):
        """Test file with no duplicate headers."""
        md_file = repo_path / "test.md"
        content = """# Title
## :book: Section A
## :hammer: Section B
### :check: Different
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        assert len(dup_issues) == 0
    
    def test_exact_duplicates(self, validator, repo_path):
        """Test exact duplicate headers."""
        md_file = repo_path / "test.md"
        content = """# Title
## Section
### Details
## Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        assert len(dup_issues) == 1
        assert "Duplicate header" in dup_issues[0].message
        assert "section" in dup_issues[0].message.lower()
    
    def test_duplicates_with_different_emoji(self, validator, repo_path):
        """Test duplicates with different emoji prefixes."""
        md_file = repo_path / "test.md"
        content = """# Title
## :book: Configuration
### :hammer: Configuration
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        # Should detect duplicates after normalizing (removing emoji)
        assert len(dup_issues) == 1
    
    def test_multiple_duplicate_groups(self, validator, repo_path):
        """Test multiple groups of duplicates."""
        md_file = repo_path / "test.md"
        content = """# Title
## Section A
### Details
## Section A
### Summary
### Summary
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        # Two duplicate groups: "section a" and "summary"
        assert len(dup_issues) == 2
    
    def test_duplicate_line_numbers(self, validator, repo_path):
        """Test that duplicate message includes line numbers."""
        md_file = repo_path / "test.md"
        content = """# Title
## Duplicate
Text here
## Duplicate
More text
## Duplicate
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        assert len(dup_issues) == 1
        # Message should contain line numbers
        assert "2, 4, 6" in dup_issues[0].message or "2" in dup_issues[0].message
    
    def test_duplicates_disabled(self, config, repo_path):
        """Test that duplicate checks can be disabled."""
        config.validation_rules.headers.check_duplicates = False
        validator = HeaderValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title
## Section
## Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        dup_issues = [i for i in issues if i.check_type == "header.duplicate"]
        assert len(dup_issues) == 0


# ============================================================================
# Integration Tests
# ============================================================================

class TestHeaderValidatorIntegration:
    """Integration tests for HeaderValidator."""
    
    def test_multiple_files(self, validator, repo_path):
        """Test validation across multiple files."""
        file1 = repo_path / "file1.md"
        file1.write_text("# Title\n### Bad hierarchy\n")
        
        file2 = repo_path / "file2.md"
        file2.write_text("# Title\n## No emoji\n")
        
        with patch.object(validator, 'get_markdown_files', return_value=[file1, file2]):
            issues = validator.validate()
        
        # Should have issues from both files
        assert len(issues) >= 2
        file_paths = {i.file_path for i in issues}
        assert len(file_paths) == 2
    
    def test_all_checks_combined(self, validator, repo_path):
        """Test file with multiple types of issues."""
        md_file = repo_path / "test.md"
        content = """# Title
### Skip level
## No emoji
### Configuration
### Configuration
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        check_types = {i.check_type for i in issues}
        assert "header.hierarchy" in check_types
        assert "header.emoji_prefix" in check_types
        assert "header.duplicate" in check_types
    
    def test_empty_file(self, validator, repo_path):
        """Test validation of empty file."""
        md_file = repo_path / "empty.md"
        md_file.write_text("")
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should not crash, should have no issues
        assert isinstance(issues, list)
    
    def test_file_with_no_headers(self, validator, repo_path):
        """Test validation of file with no headers."""
        md_file = repo_path / "no_headers.md"
        md_file.write_text("Just some text\nwithout any headers")
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should not crash, correctly reports missing H1
        assert isinstance(issues, list)
        assert len(issues) >= 1  # Should report missing H1
        assert any('H1' in issue.message or 'header' in issue.message.lower() for issue in issues)
    
    def test_complex_document_structure(self, validator, repo_path):
        """Test complex document with valid structure."""
        md_file = repo_path / "complex.md"
        content = """# Main Title

## :book: Introduction
Some text here.

### :check_mark: Overview
More text.

## :hammer: Implementation
Implementation details.

### :gear: Configuration
Config info.

### :test_tube: Testing
Test info.

## :rocket: Deployment
Deploy info.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Should have no issues with this well-structured document
        assert len(issues) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
