"""Tests for cmrlab/validators/toc.py.

Comprehensive tests for TOCValidator covering:
- TOC presence detection
- TOC section finding (various patterns)
- TOC completeness checking
- TOC link validation
- Header anchor generation
- File read error handling
- Configuration-based rule enabling/disabling
"""

from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from cmrlab.validators.toc import TOCValidator
from cmrlab.types.validation import ValidationIssue
from cmrlab.core.template_config import TemplateConfig


@pytest.fixture
def config():
    """Create default config with all TOC rules enabled."""
    config = MagicMock(spec=TemplateConfig)
    config.validation_rules = MagicMock()
    config.validation_rules.toc = MagicMock()
    config.validation_rules.toc.enabled = True
    config.validation_rules.toc.require_toc = True
    config.validation_rules.toc.check_completeness = True
    config.validation_rules.toc.check_links = True
    return config


@pytest.fixture
def repo_path(tmp_path):
    """Create temporary repository directory."""
    return tmp_path


@pytest.fixture
def validator(config, repo_path):
    """Create TOCValidator instance."""
    return TOCValidator(config=config, repo_path=repo_path)


# ============================================================================
# Initialization and Configuration Tests
# ============================================================================

class TestTOCValidatorInit:
    """Tests for TOCValidator initialization and configuration."""
    
    def test_is_enabled_true(self, validator):
        """Test that validator is enabled when config says so."""
        assert validator.is_enabled() is True
    
    def test_is_enabled_false(self, config, repo_path):
        """Test that validator is disabled when config says so."""
        config.validation_rules.toc.enabled = False
        validator = TOCValidator(config=config, repo_path=repo_path)
        
        assert validator.is_enabled() is False
    
    def test_validate_returns_empty_when_disabled(self, config, repo_path):
        """Test that validate returns empty list when disabled."""
        config.validation_rules.toc.enabled = False
        validator = TOCValidator(config=config, repo_path=repo_path)
        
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
        assert issues[0].check_type == "toc.read_error"
        assert "Failed to read file" in issues[0].message
        assert issues[0].fixable is False


# ============================================================================
# TOC Finding Tests
# ============================================================================

class TestFindTOCSection:
    """Tests for _find_toc_section method."""
    
    def test_find_standard_toc(self, validator):
        """Test finding standard Table of Contents header."""
        lines = [
            "# Main Title",
            "",
            "## :book: Table of Contents",
            "",
            "- [Section](#section)",
            "",
            "## Section"
        ]
        start, end = validator._find_toc_section(lines)
        
        assert start == 2
        assert end == 6
    
    def test_find_toc_without_emoji(self, validator):
        """Test finding TOC without emoji."""
        lines = [
            "# Title",
            "## Table of Contents",
            "- [Link](#link)",
            "## Next"
        ]
        start, end = validator._find_toc_section(lines)
        
        assert start == 1
        assert end == 3
    
    def test_find_toc_spanish(self, validator):
        """Test finding Spanish TOC (Índice)."""
        lines = [
            "# Título",
            "## :book: Índice",
            "- [Sección](#seccion)",
            "## Sección"
        ]
        start, end = validator._find_toc_section(lines)
        
        assert start == 1
    
    def test_toc_not_found(self, validator):
        """Test when TOC is not found."""
        lines = [
            "# Title",
            "## Section",
            "Content"
        ]
        start, end = validator._find_toc_section(lines)
        
        assert start == -1
        assert end == -1
    
    def test_toc_at_end_of_file(self, validator):
        """Test TOC at end of file."""
        lines = [
            "# Title",
            "## Content",
            "## Table of Contents",
            "- [Link](#link)"
        ]
        start, end = validator._find_toc_section(lines)
        
        assert start == 2
        assert end == 4


# ============================================================================
# Anchor Generation Tests
# ============================================================================

class TestGenerateAnchor:
    """Tests for _generate_anchor method."""
    
    def test_simple_text(self, validator):
        """Test anchor generation for simple text."""
        anchor = validator._generate_anchor("Introduction")
        assert anchor == "introduction"
    
    def test_with_spaces(self, validator):
        """Test anchor with spaces converted to hyphens."""
        anchor = validator._generate_anchor("Getting Started")
        assert anchor == "getting-started"
    
    def test_with_emoji_shortcode(self, validator):
        """Test anchor with emoji shortcode."""
        anchor = validator._generate_anchor(":book: Documentation")
        assert anchor == "book-documentation"
    
    def test_with_special_characters(self, validator):
        """Test anchor with special characters removed."""
        anchor = validator._generate_anchor("What's New?")
        assert anchor == "whats-new"
    
    def test_with_multiple_spaces(self, validator):
        """Test anchor with multiple spaces normalized."""
        anchor = validator._generate_anchor("Very   Long    Title")
        assert anchor == "very-long-title"
    
    def test_mixed_case(self, validator):
        """Test anchor converted to lowercase."""
        anchor = validator._generate_anchor("MixedCase Title")
        assert anchor == "mixedcase-title"


# ============================================================================
# TOC Entry Extraction Tests
# ============================================================================

class TestExtractTOCEntries:
    """Tests for _extract_toc_entries method."""
    
    def test_extract_simple_entries(self, validator):
        """Test extracting simple TOC entries."""
        toc_lines = [
            "## Table of Contents",
            "",
            "- [Introduction](#introduction)",
            "- [Getting Started](#getting-started)"
        ]
        entries = validator._extract_toc_entries(toc_lines)
        
        assert len(entries) == 2
        assert entries[0] == (0, "Introduction", "#introduction")
        assert entries[1] == (0, "Getting Started", "#getting-started")
    
    def test_extract_nested_entries(self, validator):
        """Test extracting nested TOC entries."""
        toc_lines = [
            "- [Section](#section)",
            "  - [Subsection](#subsection)",
            "    - [Detail](#detail)"
        ]
        entries = validator._extract_toc_entries(toc_lines)
        
        assert len(entries) == 3
        assert entries[0][0] == 0  # No indent
        assert entries[1][0] == 2  # 2 spaces indent
        assert entries[2][0] == 4  # 4 spaces indent
    
    def test_extract_ignores_non_links(self, validator):
        """Test that non-link lines are ignored."""
        toc_lines = [
            "## Table of Contents",
            "Some text",
            "- [Link](#link)",
            "More text"
        ]
        entries = validator._extract_toc_entries(toc_lines)
        
        assert len(entries) == 1


# ============================================================================
# Header Extraction Tests
# ============================================================================

class TestExtractHeaders:
    """Tests for _extract_headers method."""
    
    def test_extract_headers_with_anchors(self, validator):
        """Test extracting headers with generated anchors."""
        lines = [
            "# Main Title",
            "## :book: Section",
            "### Details"
        ]
        headers = validator._extract_headers(lines)
        
        assert len(headers) == 3
        assert headers[0] == (1, 1, "Main Title", "main-title")
        assert headers[1] == (2, 2, ":book: Section", "book-section")
        assert headers[2] == (3, 3, "Details", "details")


# ============================================================================
# Missing TOC Tests
# ============================================================================

class TestMissingTOC:
    """Tests for missing TOC detection."""
    
    def test_missing_toc_required(self, validator, repo_path):
        """Test missing TOC when required."""
        md_file = repo_path / "test.md"
        content = """# Title
## Section
Content here.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        missing_issues = [i for i in issues if i.check_type == "toc.missing"]
        assert len(missing_issues) == 1
        assert "not found" in missing_issues[0].message.lower()
    
    def test_missing_toc_not_required(self, config, repo_path):
        """Test missing TOC when not required."""
        config.validation_rules.toc.require_toc = False
        validator = TOCValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title
## Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        missing_issues = [i for i in issues if i.check_type == "toc.missing"]
        assert len(missing_issues) == 0


# ============================================================================
# TOC Completeness Tests
# ============================================================================

class TestTOCCompleteness:
    """Tests for TOC completeness validation."""
    
    def test_complete_toc(self, validator, repo_path):
        """Test TOC with all headers included."""
        md_file = repo_path / "test.md"
        content = """# Main Title

Intro paragraph.

## :book: Table of Contents

- [:book: Table of Contents](#book-table-of-contents)
- [Introduction](#introduction)
- [Getting Started](#getting-started)

## Introduction
Content here.

## Getting Started
More content.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        incomplete_issues = [i for i in issues if i.check_type == "toc.incomplete"]
        assert len(incomplete_issues) == 0
    
    def test_incomplete_toc_missing_header(self, validator, repo_path):
        """Test TOC missing a header."""
        md_file = repo_path / "test.md"
        content = """# Title

Intro text.

## :book: Table of Contents

- [:book: Table of Contents](#book-table-of-contents)
- [Section A](#section-a)

## Section A
Content.

## Section B
This header is missing from TOC.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        incomplete_issues = [i for i in issues if i.check_type == "toc.incomplete"]
        assert len(incomplete_issues) == 1
        assert "Section B" in incomplete_issues[0].message
    
    def test_toc_skips_h1_headers(self, validator, repo_path):
        """Test that H1 headers are not required in TOC."""
        md_file = repo_path / "test.md"
        content = """# Main Title

Intro text.

## Table of Contents

- [Table of Contents](#table-of-contents)
- [Section](#section)

## Section
Content.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # H1 not in TOC should not create issue
        incomplete_issues = [i for i in issues if i.check_type == "toc.incomplete"]
        assert len(incomplete_issues) == 0
    
    def test_completeness_disabled(self, config, repo_path):
        """Test that completeness checks can be disabled."""
        config.validation_rules.toc.check_completeness = False
        validator = TOCValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [Section A](#section-a)

## Section A
## Section B
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        incomplete_issues = [i for i in issues if i.check_type == "toc.incomplete"]
        assert len(incomplete_issues) == 0


# ============================================================================
# TOC Link Validation Tests
# ============================================================================

class TestTOCLinks:
    """Tests for TOC link validation."""
    
    def test_all_links_valid(self, validator, repo_path):
        """Test TOC with all valid links."""
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [Section A](#section-a)
- [Section B](#section-b)

## Section A
## Section B
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        broken_link_issues = [i for i in issues if i.check_type == "toc.broken_link"]
        assert len(broken_link_issues) == 0
    
    def test_broken_link(self, validator, repo_path):
        """Test TOC with broken link."""
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [Section](#section)
- [Missing](#missing-section)

## Section
Content.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        broken_link_issues = [i for i in issues if i.check_type == "toc.broken_link"]
        assert len(broken_link_issues) == 1
        assert "broken" in broken_link_issues[0].message.lower()
        assert "missing-section" in broken_link_issues[0].message
    
    def test_external_links_ignored(self, validator, repo_path):
        """Test that external links are ignored."""
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [External](https://example.com)
- [Section](#section)

## Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # External link should not cause broken link issue
        broken_link_issues = [i for i in issues if i.check_type == "toc.broken_link"]
        assert len(broken_link_issues) == 0
    
    def test_link_validation_disabled(self, config, repo_path):
        """Test that link validation can be disabled."""
        config.validation_rules.toc.check_links = False
        validator = TOCValidator(config=config, repo_path=repo_path)
        
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [Missing](#missing)

## Section
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        broken_link_issues = [i for i in issues if i.check_type == "toc.broken_link"]
        assert len(broken_link_issues) == 0


# ============================================================================
# Integration Tests
# ============================================================================

class TestTOCValidatorIntegration:
    """Integration tests for TOCValidator."""
    
    def test_multiple_files(self, validator, repo_path):
        """Test validation across multiple files."""
        file1 = repo_path / "file1.md"
        file1.write_text("# Title\n## Section\n")  # Missing TOC
        
        file2 = repo_path / "file2.md"
        file2.write_text("# Title\n## Table of Contents\n- [Bad](#bad)\n## Section\n")  # Broken link
        
        with patch.object(validator, 'get_markdown_files', return_value=[file1, file2]):
            issues = validator.validate()
        
        # Should have issues from both files
        assert len(issues) >= 2
        check_types = {i.check_type for i in issues}
        assert "toc.missing" in check_types or "toc.broken_link" in check_types
    
    def test_perfect_toc(self, validator, repo_path):
        """Test perfectly structured TOC."""
        md_file = repo_path / "test.md"
        content = """# Project Documentation

Welcome paragraph before TOC.

## :book: Table of Contents

- [:book: Table of Contents](#book-table-of-contents)
- [Introduction](#introduction)
- [Installation](#installation)
  - [Prerequisites](#prerequisites)
  - [Steps](#steps)
- [Usage](#usage)
- [Contributing](#contributing)

## Introduction
Welcome to the project.

## Installation
How to install.

### Prerequisites
What you need.

### Steps
Installation steps.

## Usage
How to use it.

## Contributing
How to contribute.
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        # Perfect TOC should have no issues
        assert len(issues) == 0
    
    def test_all_checks_combined(self, validator, repo_path):
        """Test file with multiple TOC issues."""
        md_file = repo_path / "test.md"
        content = """# Title

## Table of Contents

- [Section A](#section-a)
- [Missing](#missing-link)

## Section A
## Section B
"""
        md_file.write_text(content)
        
        with patch.object(validator, 'get_markdown_files', return_value=[md_file]):
            issues = validator.validate()
        
        check_types = {i.check_type for i in issues}
        # Should have both incomplete (Section B missing) and broken link
        assert "toc.incomplete" in check_types
        assert "toc.broken_link" in check_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
