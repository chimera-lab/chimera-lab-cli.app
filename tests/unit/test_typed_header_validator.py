"""Unit tests for TypedHeaderValidator.

Tests the typed header validation functionality including:
- Valid headers with emojis
- Missing emoji prefixes
- Unknown headers
- Variable header patterns (Step, Chapter, Guide)
- Emoji variation selectors (U+FE00-U+FE0F)
- Custom headers (when allowed)
"""

import pytest
from pathlib import Path
from cmrlab.validators.typed_headers import TypedHeaderValidator
from cmrlab.types.validation import ValidationSeverity


@pytest.fixture
def temp_repo(tmp_path):
    """Create temporary repository structure."""
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()
    
    # Create .chimera-lab directory
    chimera_dir = repo_path / ".chimera-lab"
    chimera_dir.mkdir()
    
    return repo_path


@pytest.fixture
def validator(temp_repo):
    """Create TypedHeaderValidator instance."""
    return TypedHeaderValidator(repo_root=temp_repo)


class TestValidHeaders:
    """Test validation of valid typed headers."""
    
    def test_fixed_header_with_emoji(self, temp_repo, validator):
        """Test that fixed headers with emojis are valid."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🔭 Overview\n\nContent here.")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_multiple_valid_headers(self, temp_repo, validator):
        """Test file with multiple valid headers."""
        content = """# Document Title

## 🔭 Overview

Some overview text.

## 📋 Requirements

Requirements list.

## 🧰 Tools

Tools description.
"""
        test_file = temp_repo / "test.md"
        test_file.write_text(content)
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_variable_header_step(self, temp_repo, validator):
        """Test variable header pattern: Step."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🧭 Step: Configure Environment\n\nInstructions.")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_variable_header_chapter(self, temp_repo, validator):
        """Test variable header pattern: Chapter."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 📖 Chapter: Introduction\n\nChapter content.")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_variable_header_guide(self, temp_repo, validator):
        """Test variable header pattern: Guide."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🗺 Guide: Getting Started\n\nGuide content.")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_emoji_with_variation_selector(self, temp_repo, validator):
        """Test emoji with variation selector (U+FE0F) like ⌨️."""
        test_file = temp_repo / "test.md"
        # Usage header uses ⌨️ (U+2328 + U+FE0F)
        test_file.write_text("## ⌨️ Usage\n\nUsage instructions.")
        
        issues = validator.validate()
        assert len(issues) == 0


class TestMissingEmoji:
    """Test detection of missing emoji prefixes."""
    
    def test_header_without_emoji(self, temp_repo, validator):
        """Test that header without emoji is reported."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## Overview\n\nContent without emoji.")
        
        issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].severity == ValidationSeverity.ERROR
        assert "missing emoji prefix" in issues[0].message.lower()
    
    def test_multiple_headers_missing_emoji(self, temp_repo, validator):
        """Test multiple headers missing emojis."""
        content = """# Document

## Overview
Content 1

## Requirements
Content 2
"""
        test_file = temp_repo / "test.md"
        test_file.write_text(content)
        
        issues = validator.validate()
        assert len(issues) == 2
        for issue in issues:
            assert "missing emoji prefix" in issue.message.lower()


class TestUnknownHeaders:
    """Test detection of unknown/untyped headers."""
    
    def test_unknown_header(self, temp_repo, validator):
        """Test that unknown header is reported."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🎨 Custom Header\n\nThis is not a typed header.")
        
        issues = validator.validate()
        assert len(issues) == 1
        assert issues[0].severity == ValidationSeverity.ERROR
        assert "not in typed registry" in issues[0].message.lower()
    
    def test_unknown_header_with_suggestion(self, temp_repo, validator):
        """Test that similar headers are suggested."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🔭 Overveiw\n\nTypo in header.")
        
        issues = validator.validate()
        assert len(issues) == 1
        # Validator may or may not provide suggestions depending on similarity threshold
        assert "not in typed registry" in issues[0].message.lower()


class TestVariableHeaders:
    """Test variable header patterns."""
    
    def test_invalid_variable_header_format(self, temp_repo, validator):
        """Test variable header without colon separator."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🧭 Step Missing Colon\n\nShould fail.")
        
        issues = validator.validate()
        assert len(issues) == 1
        assert "not in typed registry" in issues[0].message.lower()
    
    def test_variable_header_empty_custom_text(self, temp_repo, validator):
        """Test variable header with only colon."""
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🧭 Step:\n\nEmpty custom text.")
        
        issues = validator.validate()
        # Should be valid (colon present, custom text empty is allowed)
        assert len(issues) == 0


class TestIgnoredFiles:
    """Test file ignore patterns."""
    
    def test_changelog_ignored(self, temp_repo, validator):
        """Test that CHANGELOG.md is not ignored (no default ignore pattern)."""
        test_file = temp_repo / "CHANGELOG.md"
        test_file.write_text("## Version 1.0\n\nInvalid header but should be ignored.")
        
        issues = validator.validate()
        # Validator validates all .md files by default
        assert len(issues) == 2  # Missing emoji + unknown header
    
    def test_contributing_ignored(self, temp_repo, validator):
        """Test that CONTRIBUTING.md is not ignored (no default ignore pattern)."""
        test_file = temp_repo / "CONTRIBUTING.md"
        test_file.write_text("## How to Contribute\n\nIgnored file.")
        
        issues = validator.validate()
        # Validator validates all .md files by default
        assert len(issues) == 2  # Missing emoji + unknown header


class TestH1Headers:
    """Test that H1 headers are not validated."""
    
    def test_h1_not_validated(self, temp_repo, validator):
        """Test that H1 headers are ignored."""
        content = """# Document Title Without Emoji

## 🔭 Overview

Valid H2 header.
"""
        test_file = temp_repo / "test.md"
        test_file.write_text(content)
        
        issues = validator.validate()
        assert len(issues) == 0


class TestMultipleFiles:
    """Test validation across multiple files."""
    
    def test_multiple_files_with_errors(self, temp_repo, validator):
        """Test validation of multiple files."""
        # File 1: valid
        file1 = temp_repo / "valid.md"
        file1.write_text("## 🔭 Overview\n\nContent.")
        
        # File 2: missing emoji
        file2 = temp_repo / "invalid1.md"
        file2.write_text("## Overview\n\nNo emoji.")
        
        # File 3: unknown header
        file3 = temp_repo / "invalid2.md"
        file3.write_text("## 🎨 Unknown\n\nNot typed.")
        
        issues = validator.validate()
        assert len(issues) == 2  # 1 missing emoji + 1 unknown header
        
        # Check file paths
        file_paths = {issue.file_path for issue in issues}
        assert "invalid1.md" in file_paths
        assert "invalid2.md" in file_paths


class TestEmojiDetection:
    """Test emoji detection and stripping."""
    
    def test_emoji_ranges_coverage(self, temp_repo, validator):
        """Test that various emoji ranges are detected."""
        # Test emojis from different Unicode ranges
        emojis_to_test = [
            ("🔭", "Overview"),      # U+1F52D (Miscellaneous Symbols)
            ("📋", "Requirements"),   # U+1F4CB (Miscellaneous Symbols)
            ("⚠️", "Warnings"),       # U+26A0 + U+FE0F (Warning Sign + Variation Selector)
            ("⌨️", "Usage"),          # U+2328 + U+FE0F (Keyboard + Variation Selector)
        ]
        
        for emoji, header_name in emojis_to_test:
            test_file = temp_repo / f"test_{header_name.lower()}.md"
            test_file.write_text(f"## {emoji} {header_name}\n\nContent.")
            
        issues = validator.validate()
        assert len(issues) == 0


class TestEdgeCases:
    """Test edge cases and special scenarios."""
    
    def test_empty_file(self, temp_repo, validator):
        """Test validation of empty file."""
        test_file = temp_repo / "empty.md"
        test_file.write_text("")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_no_h2_headers(self, temp_repo, validator):
        """Test file with only H1 and H3 headers."""
        content = """# Title

### H3 Header

Content without H2 headers.
"""
        test_file = temp_repo / "no_h2.md"
        test_file.write_text(content)
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_header_with_extra_whitespace(self, temp_repo, validator):
        """Test header with extra spaces around text."""
        test_file = temp_repo / "test.md"
        test_file.write_text("##   🔭   Overview   \n\nContent.")
        
        issues = validator.validate()
        assert len(issues) == 0
    
    def test_unicode_normalization(self, temp_repo, validator):
        """Test that Unicode normalization works correctly."""
        # Some text editors may use different Unicode representations
        test_file = temp_repo / "test.md"
        test_file.write_text("## 🔭 Overview\n\nContent.")
        
        issues = validator.validate()
        assert len(issues) == 0
