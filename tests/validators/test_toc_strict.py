"""Test TOC strict validation with new format checking.

Tests for enhanced TOC validation in strict mode:
- Sync check with ERROR severity
- Format validation (header, blank line, link format)
- Configurable header format
"""

import pytest
from pathlib import Path
from cmrlab.validators.toc import TOCValidator
from cmrlab.core.template_config import TemplateConfig


def test_toc_strict_mode_out_of_sync_error(tmp_path):
    """Test that out-of-sync TOC produces ERROR in strict mode."""
    # Create test markdown with out-of-sync TOC
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## :book: Table of Contents

- [Old Header](#old-header)

## :wrench: New Header

Content here.
""")
    
    # Create validator with strict mode enabled
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = True
    config.validation_rules.toc.check_sync = True
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should have ERROR severity for out-of-sync TOC
    toc_issues = [i for i in issues if i.check_type == "toc.out_of_sync"]
    assert len(toc_issues) == 1
    assert toc_issues[0].severity == "ERROR"
    assert "out of sync" in toc_issues[0].message.lower()
    assert toc_issues[0].fixable is True


def test_toc_format_validation_invalid_header(tmp_path):
    """Test format validation catches invalid TOC header when TOC is in sync."""
    # Create test markdown with wrong TOC header BUT in-sync content
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## Table of Contents

- [:file\\_folder: Test](#file_folder-test)
  - [Table of Contents](#table-of-contents)
  - [:wrench: Config](#wrench-config)

## :wrench: Config

Content.
""")
    
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = True
    config.validation_rules.toc.check_format = True
    config.validation_rules.toc.check_sync = False  # Disable sync to test format
    config.validation_rules.toc.header_format = "## :book: Table of Contents"
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should catch invalid header format
    header_issues = [i for i in issues if i.check_type == "toc.invalid_header"]
    assert len(header_issues) == 1
    assert header_issues[0].severity == "ERROR"  # strict mode
    assert "## :book: Table of Contents" in header_issues[0].message


def test_toc_format_validation_missing_blank_line(tmp_path):
    """Test format validation catches missing blank line after header when in sync."""
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## :book: Table of Contents
- [:file\\_folder: Test](#file_folder-test)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:wrench: Config](#wrench-config)

## :wrench: Config

Content.
""")
    
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = True
    config.validation_rules.toc.check_format = True
    config.validation_rules.toc.check_sync = False  # Disable sync to test format
    config.validation_rules.toc.require_blank_line_after_header = True
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should catch missing blank line
    blank_issues = [i for i in issues if i.check_type == "toc.missing_blank_line"]
    assert len(blank_issues) == 1
    assert blank_issues[0].severity == "ERROR"  # strict mode


def test_toc_format_validation_invalid_link_format(tmp_path):
    """Test format validation catches invalid link format when in sync."""
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## :book: Table of Contents

- Config without link
- [:wrench: Config](#wrench-config)

## :wrench: Config

Content.
""")
    
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = True
    config.validation_rules.toc.check_format = True
    config.validation_rules.toc.check_sync = False  # Disable sync to test format
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should catch invalid link format
    link_issues = [i for i in issues if i.check_type == "toc.invalid_link_format"]
    assert len(link_issues) >= 1
    assert link_issues[0].severity == "ERROR"  # strict mode
    assert "invalid" in link_issues[0].message.lower()


def test_toc_non_strict_mode_uses_warning(tmp_path):
    """Test that non-strict mode uses WARNING severity."""
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## :book: Table of Contents

- [Old Header](#old-header)

## :wrench: New Header

Content.
""")
    
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = False  # Non-strict
    config.validation_rules.toc.check_sync = True
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should use WARNING in non-strict mode
    toc_issues = [i for i in issues if i.check_type == "toc.out_of_sync"]
    assert len(toc_issues) == 1
    assert toc_issues[0].severity == "WARNING"  # Not ERROR


def test_toc_valid_format_passes(tmp_path):
    """Test that properly formatted TOC passes all checks."""
    md_file = tmp_path / "test.md"
    md_file.write_text("""# :file_folder: Test

## :book: Table of Contents

- [:file\\_folder: Test](#file_folder-test)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:wrench: Config](#wrench-config)

## :wrench: Config

Content.
""")
    
    config = TemplateConfig(tmp_path)
    config.validation_rules.toc.strict_mode = True
    config.validation_rules.toc.check_sync = True
    config.validation_rules.toc.check_format = True
    
    validator = TOCValidator(tmp_path, config)
    issues = validator.validate()
    
    # Should have no TOC issues
    toc_issues = [i for i in issues if "toc" in i.check_type]
    assert len(toc_issues) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
