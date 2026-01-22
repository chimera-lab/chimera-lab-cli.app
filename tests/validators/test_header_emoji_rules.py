"""Tests for header emoji rules validator with variable header support."""

import pytest
from cmrlab.validators.header_emoji_rules import HeaderEmojiRulesValidator


@pytest.fixture
def validator(tmp_path):
    """Create a validator instance for testing."""
    # Create mock config
    config = {}
    return HeaderEmojiRulesValidator(repo_path=tmp_path, config=config)


@pytest.fixture
def temp_md_file(tmp_path):
    """Create a temporary markdown file for testing."""
    file_path = tmp_path / "test.md"
    return file_path


class TestVariableHeaders:
    """Test variable header validation (Guide, Chapter, Step)."""

    def test_guide_header_with_custom_text(self, validator, temp_md_file):
        """Variable Guide headers with different texts should be valid."""
        content = """# Test
## :world_map: Issue Analysis
Content here
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        # Should have no header_emoji_rules errors
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_guide_header_multiple_instances(self, validator, temp_md_file):
        """Multiple Guide headers with different names should be valid."""
        content = """# Test
## :world_map: Issue Analysis
Content
## :world_map: Task Planning
Content
## :world_map: Output
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_step_header_with_custom_text(self, validator, temp_md_file):
        """Variable Step headers should accept custom text."""
        content = """# Test
## :world_map: Guide
### :compass: Fetch Issues
Content
### :compass: Analyze Each
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_chapter_header_with_custom_text(self, validator, temp_md_file):
        """Variable Chapter headers should accept custom text."""
        content = """# Test
## :book: Background
Content
## :book: Implementation
Content
## :book: Conclusion
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0


class TestVariableHeaderInheritance:
    """Test H3+ inheritance from variable parents."""

    def test_h3_inherits_from_guide_parent(self, validator, temp_md_file):
        """H3 should inherit :world_map: emoji from Guide parent."""
        content = """# Test
## :world_map: Issue Analysis
### :world_map: Fetch Issues
### :world_map: Analyze Each
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_h3_inherits_from_step_parent(self, validator, temp_md_file):
        """H3 should inherit :compass: emoji from Step parent."""
        content = """# Test
## :compass: Setup Process
### :compass: Install Dependencies
### :compass: Configure Settings
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_h3_inherits_from_chapter_parent(self, validator, temp_md_file):
        """H3 should inherit :book: emoji from Chapter parent."""
        content = """# Test
## :book: Background
### :book: Historical Context
### :book: Current State
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_wrong_emoji_on_h3_under_variable_parent(self, validator, temp_md_file):
        """H3 with wrong emoji under variable parent should pass (non-typed H3)."""
        content = """# Test
## :world_map: Issue Analysis
### :gear: Wrong Emoji
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        # This is now valid: H3 can be non-typed if not matching parent
        # Only typed H3 or H3 that should inherit need to match parent
        assert len(header_errors) == 0


class TestFixedHeaders:
    """Test fixed header validation (exact text match required)."""

    def test_fixed_header_exact_match(self, validator, temp_md_file):
        """Fixed headers with exact text should be valid."""
        content = """# Test
## :telescope: Overview
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_fixed_header_wrong_text(self, validator, temp_md_file):
        """Fixed headers with wrong text but valid emoji should pass (treated as non-typed H2)."""
        content = """# Test
## :telescope: Wrong Text
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        # No error: :telescope: with different text is just a non-typed H2
        assert len(header_errors) == 0


class TestTypedHeadersDictionary:
    """Test TYPED_HEADERS data structure."""

    def test_typed_headers_structure(self):
        """TYPED_HEADERS should have (emoji, is_variable) tuples."""
        for name, value in HeaderEmojiRulesValidator.TYPED_HEADERS.items():
            assert isinstance(value, tuple), f"{name} should have tuple value"
            assert len(value) == 2, f"{name} tuple should have 2 elements"
            emoji, is_variable = value
            assert isinstance(emoji, str), f"{name} emoji should be string"
            assert isinstance(is_variable, bool), f"{name} is_variable should be bool"

    def test_variable_headers_identified(self):
        """Variable headers should have is_variable=True."""
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["guide"][1] is True
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["step"][1] is True
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["chapter"][1] is True

    def test_fixed_headers_identified(self):
        """Fixed headers should have is_variable=False."""
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["overview"][1] is False
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["requirements"][1] is False
        assert HeaderEmojiRulesValidator.TYPED_HEADERS["configuration"][1] is False

    def test_variable_header_emojis_lookup(self):
        """VARIABLE_HEADER_EMOJIS should map emojis to header names."""
        assert HeaderEmojiRulesValidator.VARIABLE_HEADER_EMOJIS[":world_map:"] == "guide"
        assert HeaderEmojiRulesValidator.VARIABLE_HEADER_EMOJIS[":compass:"] == "step"
        assert HeaderEmojiRulesValidator.VARIABLE_HEADER_EMOJIS[":book:"] == "chapter"
        assert len(HeaderEmojiRulesValidator.VARIABLE_HEADER_EMOJIS) == 3


class TestComplexScenarios:
    """Test complex real-world scenarios."""

    def test_prompt_file_structure(self, validator, temp_md_file):
        """Test typical prompt file with multiple Guide sections."""
        content = """# Prompt File
## :book: Table of Contents
## :world_map: Issue Analysis
### :world_map: Fetch Issues
Content
### :world_map: Analyze Each
Content
## :world_map: Task Planning
### :world_map: Create Task List
Content
## :world_map: Output
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

    def test_mixed_variable_and_fixed_headers(self, validator, temp_md_file):
        """Test file with both variable and fixed headers."""
        content = """# Test
## :telescope: Overview
Content
## :clipboard: Requirements
Content
## :world_map: Implementation Guide
### :world_map: Step One
### :world_map: Step Two
## :warning: Warnings
Content
"""
        temp_md_file.write_text(content)
        issues = validator.validate_file(temp_md_file)
        
        header_errors = [e for e in issues if e.check_type == "header_emoji_rules"]
        assert len(header_errors) == 0

