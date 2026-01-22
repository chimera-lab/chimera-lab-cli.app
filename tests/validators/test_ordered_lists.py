"""Tests for ordered list validation."""

import pytest
from pathlib import Path
from cmrlab.validators.ordered_lists import OrderedListValidator
from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.validation import ValidationSeverity


@pytest.fixture
def temp_repo(tmp_path):
    """Create temporary repository for testing."""
    return tmp_path


@pytest.fixture
def validator(temp_repo):
    """Create OrderedListValidator instance."""
    config = TemplateConfig(temp_repo)
    return OrderedListValidator(temp_repo, config)


def test_valid_sequential_list(validator, temp_repo):
    """Test that valid sequential list passes."""
    content = """# Test
    
1. First item
2. Second item
3. Third item
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) == 0


def test_valid_lazy_list(validator, temp_repo):
    """Test that valid lazy numbering (all 1s) passes."""
    content = """# Test
    
1. First item
1. Second item
1. Third item
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) == 0


def test_list_not_starting_at_one(validator, temp_repo):
    """Test detection of list not starting at 1."""
    content = """# Test
    
2. First item
3. Second item
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) >= 1
    assert any("should start at 1" in issue.message for issue in issues)
    assert issues[0].severity == ValidationSeverity.WARNING


def test_non_sequential_numbering(validator, temp_repo):
    """Test detection of non-sequential numbering."""
    content = """# Test
    
1. First item
3. Second item (should be 2)
2. Third item (should be 3)
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) >= 2
    assert any("should be 2" in issue.message for issue in issues)


def test_multiple_lists_separated(validator, temp_repo):
    """Test multiple lists separated by blank lines."""
    content = """# Test
    
1. First list item 1
2. First list item 2

1. Second list item 1
2. Second list item 2
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) == 0


def test_second_list_not_restarting_at_one(validator, temp_repo):
    """Test detection of second list not restarting at 1."""
    content = """# Test
    
1. First list item 1
2. First list item 2

3. Second list item 1 (should be 1)
4. Second list item 2 (should be 2)
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert len(issues) >= 1
    assert any("should start at 1" in issue.message for issue in issues)


def test_nested_lists_different_indentation(validator, temp_repo):
    """Test nested lists with different indentation."""
    content = """# Test
    
1. Parent item 1
   1. Child item 1
   2. Child item 2
2. Parent item 2
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    # Each indentation level is a separate list
    assert len(issues) == 0


def test_fixable_issues_marked(validator, temp_repo):
    """Test that issues are marked as fixable."""
    content = """# Test
    
1. First item
3. Second item (wrong number)
"""
    md_file = temp_repo / "test.md"
    md_file.write_text(content)
    
    issues = validator._validate_file_lists(md_file, content)
    assert all(issue.fixable for issue in issues)
