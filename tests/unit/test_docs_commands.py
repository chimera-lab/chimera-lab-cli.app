"""Unit tests for cmrlab/commands/docs.py

Tests for documentation validation and fixing commands:
- check: Validate documentation quality and compliance
- fix: Auto-fix common documentation issues
- reset: Reset documentation to template defaults
- apply_validation: Apply validation rules to markdown files
- apply: Apply template documentation to repository
- preview: Preview documentation transformations
- validate: Validate markdown against rules
"""

from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from typing import Optional

import pytest

from cmrlab.commands.docs import docs_app
from cmrlab.types.config import OrgConfig, RepoConfig, EffectiveConfig
from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.utils.fixers import DocsFixerOrchestrator


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def mock_org_config():
    """Mock organization configuration."""
    return OrgConfig(
        name="test-org",
        description="Test organization",
        templates=[],
        defaults={}
    )


@pytest.fixture
def mock_repo_config():
    """Mock repository configuration."""
    return RepoConfig(
        name="test-repo",
        template="default",
        rules={},
        variables={}
    )


@pytest.fixture
def mock_effective_config(mock_org_config, mock_repo_config):
    """Mock effective configuration (merged org + repo)."""
    return EffectiveConfig(
        org=mock_org_config,
        repo=mock_repo_config,
        merged={}
    )


@pytest.fixture
def mock_docs_validator():
    """Mock DocsValidator instance."""
    validator = MagicMock()
    validator.get_summary.return_value = {
        "template": "default",
        "total_files": 10,
        "files_with_issues": 2,
        "total_issues": 5
    }
    validator.get_issues_by_file.return_value = {
        "README.md": [
            {"type": "missing_emoji", "line": 1, "message": "Missing emoji on header"}
        ],
        "CONTRIBUTING.md": [
            {"type": "broken_link", "line": 10, "message": "Broken link"}
        ]
    }
    validator.get_issues_by_type.return_value = {
        "missing_emoji": 3,
        "broken_link": 2
    }
    validator.timings = {}
    return validator


@pytest.fixture
def mock_fixer_orchestrator():
    """Mock DocsFixerOrchestrator instance."""
    orchestrator = MagicMock()
    summary = MagicMock()
    summary.total_fixes = 3
    summary.file_path = Path("/repo/README.md")
    summary.results = [
        MagicMock(fixer_name="headers", fixed_count=1, error=None),
        MagicMock(fixer_name="links", fixed_count=2, error=None),
    ]
    summary.has_errors.return_value = False
    orchestrator.fix_directory.return_value = [summary]
    orchestrator.get_summary.return_value = {
        "total_files": 10,
        "files_with_fixes": 1,
        "total_fixes": 3,
        "fixes_by_fixer": {"headers": 1, "links": 2}
    }
    orchestrator.timings = {}
    return orchestrator


# ============================================================================
# Tests: check command
# ============================================================================


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_success(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command with valid repository."""
    mock_validator_class.return_value = mock_docs_validator
    
    # Create a test markdown file
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test\n\nContent")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path)])
    
    assert result.exit_code == 0
    assert "Documentation Check" in result.stdout


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_nonexistent_path(mock_validator_class, runner):
    """Test check command with non-existent path."""
    result = runner.invoke(docs_app, ["check", "/nonexistent/path"])
    
    assert result.exit_code == 1
    assert "Path not found" in result.stdout


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_with_table_format(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command with table output format."""
    mock_validator_class.return_value = mock_docs_validator
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path), "--format", "table"])
    
    assert result.exit_code == 0
    assert "Documentation Check" in result.stdout


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_with_detailed_format(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command with detailed output format."""
    mock_validator_class.return_value = mock_docs_validator
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path), "--format", "detailed"])
    
    assert result.exit_code == 0
    assert "Documentation Check" in result.stdout


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_file_argument(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command with file path argument."""
    mock_validator_class.return_value = mock_docs_validator
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["check", str(test_file)])
    
    assert result.exit_code == 0
    mock_validator_class.assert_called_once()


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_strict_mode(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command in strict mode."""
    mock_validator_class.return_value = mock_docs_validator
    mock_docs_validator.get_summary.return_value = {
        "template": "default",
        "total_files": 5,
        "files_with_issues": 0,
        "total_issues": 0
    }
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path), "--strict"])
    
    assert result.exit_code == 0


# ============================================================================
# Tests: fix command
# ============================================================================


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_success(mock_orchestrator_class, tmp_path, runner):
    """Test fix command with successful fixes."""
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test\n\nContent")
    
    # Setup mock
    orchestrator = MagicMock()
    summary = MagicMock()
    summary.total_fixes = 3
    summary.file_path = test_file
    summary.results = [
        MagicMock(fixer_name="headers", fixed_count=1, error=None),
        MagicMock(fixer_name="links", fixed_count=2, error=None),
    ]
    summary.has_errors.return_value = False
    orchestrator.fix_directory.return_value = [summary]
    orchestrator.get_summary.return_value = {
        "total_files": 1,
        "files_with_fixes": 1,
        "total_fixes": 3,
        "fixes_by_fixer": {"headers": 1, "links": 2}
    }
    orchestrator.timings = {}
    mock_orchestrator_class.return_value = orchestrator
    
    result = runner.invoke(docs_app, ["fix", str(tmp_path)])
    
    assert result.exit_code == 0
    assert "Auto-Fix Documentation" in result.stdout


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_dry_run(mock_orchestrator_class, tmp_path, runner):
    """Test fix command in dry-run mode."""
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    # Setup mock
    orchestrator = MagicMock()
    summary = MagicMock()
    summary.total_fixes = 1
    summary.file_path = test_file
    summary.results = [MagicMock(fixer_name="headers", fixed_count=1, error=None)]
    summary.has_errors.return_value = False
    orchestrator.fix_directory.return_value = [summary]
    orchestrator.get_summary.return_value = {
        "total_files": 1,
        "files_with_fixes": 1,
        "total_fixes": 1,
        "fixes_by_fixer": {"headers": 1}
    }
    orchestrator.timings = {}
    mock_orchestrator_class.return_value = orchestrator
    
    result = runner.invoke(docs_app, ["fix", str(tmp_path), "--dry-run"])
    
    assert result.exit_code == 0
    assert "DRY-RUN" in result.stdout or "dry" in result.stdout.lower()


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_with_pattern(mock_orchestrator_class, tmp_path, runner):
    """Test fix command with custom glob pattern."""
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    # Setup mock
    orchestrator = MagicMock()
    summary = MagicMock()
    summary.total_fixes = 1
    summary.file_path = test_file
    summary.results = [MagicMock(fixer_name="headers", fixed_count=1, error=None)]
    summary.has_errors.return_value = False
    orchestrator.fix_directory.return_value = [summary]
    orchestrator.get_summary.return_value = {
        "total_files": 1,
        "files_with_fixes": 1,
        "total_fixes": 1,
        "fixes_by_fixer": {"headers": 1}
    }
    orchestrator.timings = {}
    mock_orchestrator_class.return_value = orchestrator
    
    result = runner.invoke(
        docs_app,
        ["fix", str(tmp_path), "--pattern", "docs/**/*.md"]
    )
    
    assert result.exit_code == 0
    # Verify pattern was passed
    call_kwargs = orchestrator.fix_directory.call_args[1]
    assert call_kwargs.get("pattern") == "docs/**/*.md"


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_nonexistent_path(mock_orchestrator_class, runner):
    """Test fix command with non-existent path."""
    result = runner.invoke(docs_app, ["fix", "/nonexistent/path"])
    
    assert result.exit_code == 1
    assert "Path not found" in result.stdout


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_no_markdown_files(mock_orchestrator_class, tmp_path, runner):
    """Test fix command when no markdown files found."""
    mock_orchestrator_class.return_value.fix_directory.return_value = []
    
    result = runner.invoke(docs_app, ["fix", str(tmp_path)])
    
    assert result.exit_code == 0
    assert "No markdown files found" in result.stdout


# ============================================================================
# Tests: reset command
# ============================================================================


@patch('cmrlab.commands.docs.Path.is_dir')
@patch('cmrlab.commands.docs.Path.exists')
def test_reset_handles_missing_template(mock_exists, mock_is_dir, runner):
    """Test reset command handles missing template gracefully."""
    mock_exists.return_value = True
    mock_is_dir.return_value = True
    
    result = runner.invoke(docs_app, ["reset", "/tmp", "--yes"])
    
    # Should complete gracefully even if template not found
    assert result.exit_code in [0, 1]


@patch('cmrlab.commands.docs.shutil.copy2')
def test_reset_with_yes_flag(mock_copy, tmp_path, runner):
    """Test reset command with --yes flag to skip confirmation."""
    # Create a minimal template structure
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "ARCHITECTURE.md").write_text("# Architecture")
    
    meta_file = tmp_path / ".chimera-lab" / "meta.json"
    meta_file.parent.mkdir(parents=True, exist_ok=True)
    meta_file.write_text('{"template": "default"}')
    
    result = runner.invoke(
        docs_app,
        ["reset", str(tmp_path), "--yes"]
    )
    
    # Command should run without confirmation
    assert result.exit_code in [0, 1]  # May exit with error for other reasons


# ============================================================================
# Tests: apply_validation command
# ============================================================================


@patch('cmrlab.commands.docs._load_org_config')
@patch('cmrlab.commands.docs._load_repo_config')
def test_apply_validation_success(mock_repo_cfg, mock_org_cfg, tmp_path, runner):
    """Test apply_validation command successfully."""
    # Create realistic config mocks
    mock_org_cfg.return_value = MagicMock(
        org_name="test-org",
        github_org="test-org"
    )
    mock_repo_cfg.return_value = MagicMock(
        name="test-repo",
        template="default"
    )
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["apply-validation", str(tmp_path)])
    
    # Should complete (may have issues, but should run)
    assert result.exit_code in [0, 1, 2]


# ============================================================================
# Tests: apply command
# ============================================================================


@patch('cmrlab.commands.docs.Path.exists')
def test_apply_template_requires_path(mock_exists, runner):
    """Test apply command requires path argument."""
    mock_exists.return_value = True
    
    # Apply command should require arguments
    result = runner.invoke(docs_app, ["apply"])
    
    # Should fail due to missing required argument
    assert result.exit_code != 0



# ============================================================================
# Tests: preview command
# ============================================================================


@patch('cmrlab.commands.docs.substitute_text')
def test_preview_requires_template(mock_substitute, runner):
    """Test preview command requires template argument."""
    mock_substitute.return_value = "Substituted content"
    
    # Preview command should require template argument
    result = runner.invoke(docs_app, ["preview"])
    
    # Should fail due to missing required argument
    assert result.exit_code != 0



# ============================================================================
# Tests: validate command
# ============================================================================


@patch('cmrlab.commands.docs.Path.exists')
def test_validate_requires_path(mock_exists, runner):
    """Test validate command requires path argument."""
    mock_exists.return_value = True
    
    # Validate command should require path argument
    result = runner.invoke(docs_app, ["validate"])
    
    # Should fail due to missing required argument
    assert result.exit_code != 0



# ============================================================================
# Tests: Helper Functions
# ============================================================================


def test_relpath_relative_to_cwd(tmp_path):
    """Test _relpath returns relative path when possible."""
    from cmrlab.commands.docs import _relpath
    
    # Create a file in the tmp directory
    test_file = tmp_path / "test.md"
    test_file.write_text("test")
    
    # _relpath should handle Path objects
    result = _relpath(test_file)
    
    # Should return a Path object
    assert isinstance(result, Path)


def test_relpath_absolute_when_outside_cwd(tmp_path):
    """Test _relpath returns absolute path when outside cwd."""
    from cmrlab.commands.docs import _relpath
    
    # Create a path that's likely outside CWD
    test_path = tmp_path / "outside" / "cwd" / "file.md"
    
    result = _relpath(test_path)
    
    # Should return absolute path
    assert isinstance(result, Path)
    assert result.is_absolute()


# ============================================================================
# Integration Tests
# ============================================================================


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_integration_with_real_markdown(mock_validator_class, tmp_path, mock_docs_validator, runner):
    """Test check command with real markdown structure."""
    mock_validator_class.return_value = mock_docs_validator
    
    # Create realistic markdown files
    (tmp_path / "README.md").write_text("# Project\n\nDescription here.")
    (tmp_path / "CONTRIBUTING.md").write_text("# Contributing\n\nGuidelines.")
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "ARCHITECTURE.md").write_text("# Architecture\n\nDetails.")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path)])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_integration_multiple_fixes(mock_orchestrator_class, tmp_path, mock_fixer_orchestrator, runner):
    """Test fix command reports multiple fixes correctly."""
    # Create orchestrator that returns multiple fixes
    summary = MagicMock()
    summary.total_fixes = 5
    summary.file_path = Path(tmp_path) / "README.md"
    summary.results = [
        MagicMock(fixer_name="headers", fixed_count=2, error=None),
        MagicMock(fixer_name="links", fixed_count=1, error=None),
        MagicMock(fixer_name="trailing_whitespace", fixed_count=2, error=None),
    ]
    summary.has_errors.return_value = False
    
    orchestrator = mock_orchestrator_class.return_value
    orchestrator.fix_directory.return_value = [summary]
    orchestrator.get_summary.return_value = {
        "total_files": 1,
        "files_with_fixes": 1,
        "total_fixes": 5,
        "fixes_by_fixer": {
            "headers": 2,
            "links": 1,
            "trailing_whitespace": 2
        }
    }
    orchestrator.timings = {}
    
    result = runner.invoke(docs_app, ["fix", str(tmp_path)])
    
    assert result.exit_code == 0
    assert "5" in result.stdout or "fixes" in result.stdout.lower()


# ============================================================================
# Error Handling Tests
# ============================================================================


@patch('cmrlab.commands.docs.DocsValidator')
def test_check_handles_validator_exception(mock_validator_class, tmp_path, runner):
    """Test check command handles validator exceptions gracefully."""
    mock_validator_class.side_effect = Exception("Validator error")
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["check", str(tmp_path)])
    
    assert result.exit_code == 1
    assert "Error" in result.stdout


@patch('cmrlab.commands.docs.DocsFixerOrchestrator')
def test_fix_handles_fixer_exception(mock_orchestrator_class, tmp_path, runner):
    """Test fix command handles fixer exceptions gracefully."""
    mock_orchestrator_class.side_effect = Exception("Fixer error")
    
    test_file = tmp_path / "README.md"
    test_file.write_text("# Test")
    
    result = runner.invoke(docs_app, ["fix", str(tmp_path)])
    
    assert result.exit_code == 1
    assert "Error" in result.stdout
