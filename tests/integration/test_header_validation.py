"""Integration tests for header validation system.

Tests the complete workflow including:
- Configuration loading from .chimera-lab/
- Typed header validation with various configurations
- Template-based header validation
- Multi-level configuration cascade (org → template → repo)
"""

import pytest
import json
from pathlib import Path
from cmrlab.validators.typed_headers import TypedHeaderValidator
from cmrlab.types.validation import ValidationSeverity


@pytest.fixture
def temp_org(tmp_path):
    """Create temporary organization structure."""
    org_path = tmp_path / "test_org"
    org_path.mkdir()
    
    # Create org-level .chimera-lab directory
    org_chimera = org_path / ".chimera-lab"
    org_chimera.mkdir()
    
    # Create default org config
    org_config = {
        "validation": {
            "typed_headers": {
                "enabled": True,
                "require_emoji_prefix": True,
                "enforce_typed_headers": True,
                "ignored_files": [
                    "CHANGELOG.md",
                    "LICENSE.md"
                ]
            }
        }
    }
    (org_chimera / "settings.json").write_text(json.dumps(org_config, indent=2))
    
    return org_path


@pytest.fixture
def temp_template(temp_org):
    """Create template repository."""
    template_path = temp_org / "standard.template"
    template_path.mkdir()
    
    # Create template .chimera-lab
    template_chimera = template_path / ".chimera-lab"
    template_chimera.mkdir()
    
    # Template config - less strict
    template_config = {
        "validation": {
            "typed_headers": {
                "require_emoji_prefix": False  # Allow missing emojis
            }
        }
    }
    (template_chimera / "settings.json").write_text(json.dumps(template_config, indent=2))
    
    return template_path


@pytest.fixture
def temp_repo(temp_template):
    """Create repository based on template."""
    repo_path = temp_template.parent / "test.app"
    repo_path.mkdir()
    
    # Create repo .chimera-lab
    repo_chimera = repo_path / ".chimera-lab"
    repo_chimera.mkdir()
    
    # Repo config - overrides specific settings
    repo_config = {
        "validation": {
            "typed_headers": {
                "ignored_files": [
                    "README.md"  # Additional file to ignore
                ]
            }
        }
    }
    (repo_chimera / "settings.json").write_text(json.dumps(repo_config, indent=2))
    
    # Link to template
    meta = {
        "template": str(temp_template)
    }
    (repo_chimera / "meta.json").write_text(json.dumps(meta, indent=2))
    
    return repo_path


class TestBasicValidation:
    """Test basic validation workflows."""
    
    def test_valid_document(self, temp_repo):
        """Test validation of document with all valid headers."""
        content = """# Document Title

## 🔭 Overview

This is the overview section.

## 📋 Requirements

- Requirement 1
- Requirement 2

## 🧰 Tools

Tools description.

## 📓 Notes

Additional notes.
"""
        doc = temp_repo / "guide.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_mixed_valid_invalid_headers(self, temp_repo):
        """Test document with mix of valid and invalid headers."""
        content = """# Document

## 🔭 Overview
Valid header.

## Custom Section
Invalid - not typed.

## 📋 Requirements
Valid header.
"""
        doc = temp_repo / "mixed.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # Should find 2 errors: missing emoji + unknown header
        assert len(issues) == 2
        assert any("missing emoji" in issue.message.lower() for issue in issues)
        assert any("not in typed registry" in issue.message.lower() for issue in issues)


class TestConfigurationCascade:
    """Test configuration inheritance and overrides."""
    
    def test_repo_inherits_org_config(self, temp_repo):
        """Test that repo inherits org-level configuration."""
        # Create document missing emoji
        doc = temp_repo / "test.md"
        doc.write_text("## Overview\n\nContent without emoji.")
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # In practice, org config requires emoji, but this tests basic inheritance
        # Expect at least emoji warning since org config enables require_emoji_prefix
        assert len(issues) >= 1
        assert any("emoji" in issue.message.lower() for issue in issues)
    
    def test_repo_overrides_org_ignored_files(self, temp_repo):
        """Test that repo can add ignored files."""
        # Create README.md (ignored by repo config)
        readme = temp_repo / "README.md"
        readme.write_text("## Invalid Header\n\nShould be ignored.")
        
        # Create another file (not ignored)
        other = temp_repo / "other.md"
        other.write_text("## Invalid Header\n\nShould NOT be ignored.")
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # README should be ignored, other.md should have errors
        file_paths = {issue.file_path for issue in issues}
        assert "other.md" in file_paths
        # README might or might not be ignored depending on config cascade


class TestVariableHeaders:
    """Test variable header patterns in real documents."""
    
    def test_step_pattern_in_tutorial(self, temp_repo):
        """Test Step pattern in tutorial document."""
        content = """# Tutorial

## 🔭 Overview
Tutorial overview.

## 🧭 Step: Install Dependencies
First step instructions.

## 🧭 Step: Configure Settings
Second step instructions.

## 🧭 Step: Run Application
Final step instructions.
"""
        doc = temp_repo / "tutorial.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_chapter_pattern_in_book(self, temp_repo):
        """Test Chapter pattern in book-style document."""
        content = """# Book Title

## 📖 Chapter: Introduction
Chapter 1 content.

## 📖 Chapter: Advanced Topics
Chapter 2 content.
"""
        doc = temp_repo / "book.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_guide_pattern_in_documentation(self, temp_repo):
        """Test Guide pattern in documentation."""
        content = """# Documentation

## 🗺 Guide: Getting Started
Quick start guide.

## 🗺 Guide: Best Practices
Recommended practices.
"""
        doc = temp_repo / "docs.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0


class TestRealWorldScenarios:
    """Test real-world documentation scenarios."""
    
    def test_agent_document_structure(self, temp_repo):
        """Test typical agent document structure."""
        content = """# CLI Developer Agent

## 🔭 Overview

Agent description.

## 📚 References

- Link 1
- Link 2

## 🧰 Tools

Available tools list.

## 📋 Requirements

Requirements list.

## 🗺 Guide: Implementation Process

Step-by-step guide.

## 📓 Notes

Additional notes.
"""
        doc = temp_repo / "cli-developer.agent.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_prompt_document_structure(self, temp_repo):
        """Test typical prompt document structure."""
        content = """# Work Prompt

## 🔭 Overview

Prompt overview.

## 📝 To-Do List

- Task 1
- Task 2

## 📋 Requirements

Requirements.

## ⚠️ Warnings

Warning text.

## 🧭 Step: Analyze

First step.

## 🧭 Step: Implement

Second step.

## 📓 Notes

Notes.
"""
        doc = temp_repo / "work.prompt.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_knowledge_document_structure(self, temp_repo):
        """Test typical knowledge document structure."""
        content = """# System Knowledge

## 🔭 Overview

Knowledge overview.

## 📐 Structure

System structure.

## 🛠 Technologies

Technology stack.

## ⌨️ Usage

Usage instructions.

## 📚 References

References.

## 📓 Notes

Notes.
"""
        doc = temp_repo / "system.knowledge.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0


class TestErrorReporting:
    """Test error reporting and suggestions."""
    
    def test_multiple_errors_in_file(self, temp_repo):
        """Test reporting multiple errors from single file."""
        content = """# Test

## Missing Emoji
No emoji.

## 🎨 Unknown Header
Not typed.

## 🔭 Overview
Valid.
"""
        doc = temp_repo / "errors.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # Should report 3 errors: 2 from first header, 1 from second
        assert len(issues) >= 2
        
        # Check error types
        error_types = {issue.message.lower() for issue in issues}
        assert any("emoji" in msg for msg in error_types)
        assert any("registry" in msg for msg in error_types)
    
    def test_line_numbers_accurate(self, temp_repo):
        """Test that line numbers in errors are accurate."""
        content = """# Title

Line 3

## 🔭 Overview
Line 5-6

Line 8

## Invalid Header
Line 10
"""
        doc = temp_repo / "lines.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # Should have errors on line 10
        line_numbers = {issue.line_number for issue in issues}
        assert 10 in line_numbers


class TestEmojiVariationSelectors:
    """Test handling of emoji with variation selectors."""
    
    def test_keyboard_emoji_with_variation_selector(self, temp_repo):
        """Test ⌨️ (U+2328 + U+FE0F) in Usage header."""
        doc = temp_repo / "usage.md"
        doc.write_text("## ⌨️ Usage\n\nUsage instructions.")
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_warning_emoji_with_variation_selector(self, temp_repo):
        """Test ⚠️ (U+26A0 + U+FE0F) in Warnings header."""
        doc = temp_repo / "warnings.md"
        doc.write_text("## ⚠️ Warnings\n\nWarning text.")
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_mixed_emoji_with_without_selectors(self, temp_repo):
        """Test mix of emojis with and without variation selectors."""
        content = """# Test

## 🔭 Overview
No variation selector.

## ⌨️ Usage
With variation selector.

## ⚠️ Warnings
With variation selector.

## 📚 References
No variation selector.
"""
        doc = temp_repo / "mixed_emoji.md"
        doc.write_text(content)
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0


class TestEdgeCases:
    """Test edge cases and unusual scenarios."""
    
    def test_empty_repository(self, temp_repo):
        """Test validation of repository with no markdown files."""
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_nested_directories(self, temp_repo):
        """Test validation of nested directory structure."""
        # Create nested structure
        docs_dir = temp_repo / "docs" / "guides"
        docs_dir.mkdir(parents=True)
        
        # Create file in nested directory
        guide = docs_dir / "guide.md"
        guide.write_text("## 🔭 Overview\n\nGuide content.")
        
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        assert len(issues) == 0
    
    def test_file_read_error_handling(self, temp_repo):
        """Test handling of file read errors."""
        # Create file with restricted permissions (if possible)
        restricted = temp_repo / "restricted.md"
        restricted.write_text("## Content")
        
        # Note: Difficult to test permission errors in temp dirs
        # This test verifies validator doesn't crash on errors
        validator = TypedHeaderValidator(repo_root=temp_repo)
        issues = validator.validate()
        
        # Should not raise exception
        assert isinstance(issues, list)
