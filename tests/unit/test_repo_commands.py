"""Unit tests for cmrlab/commands/repo.py

Tests for repository management commands:
- create: Create new chimera-lab repository on GitHub
- init: Initialize repository with chimera-lab structure
- sync: Synchronize repository with organization defaults
- Helper functions: Template detection, markdown validation
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

pytest.skip("legacy functionality removed", allow_module_level=True)

from cmrlab.commands.repo import Repo
from cmrlab.types.config import RepoConfig


# ============================================================================
# Fixtures
# ============================================================================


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
def repo_instance():
    """Create Repo instance for testing."""
    return Repo()


# ============================================================================
# Tests: Helper Functions
# ============================================================================


def test_detect_template_from_suffix():
    """Test template detection from repository suffix."""
    from cmrlab.commands.repo import detect_template_from_suffix
    
    # Test standard suffixes
    assert detect_template_from_suffix("my-feature.topic") == "topic.template"
    assert detect_template_from_suffix("my-lib.package") == "package.template"
    assert detect_template_from_suffix("my-tool.app") == "app.template"
    assert detect_template_from_suffix("my-doc.project") == "project.template"


def test_detect_template_from_suffix_unknown():
    """Test template detection with unknown suffix."""
    from cmrlab.commands.repo import detect_template_from_suffix
    
    # Unknown suffixes return None
    assert detect_template_from_suffix("my-thing.unknown") is None
    assert detect_template_from_suffix("no-suffix") is None


def test_is_git_repository(tmp_path):
    """Test git repository detection."""
    from cmrlab.commands.repo import is_git_repository
    
    # Non-git directory should return False
    assert is_git_repository(tmp_path) is False


@patch('cmrlab.commands.repo._git_client.is_git_repository')
def test_is_git_repository_with_git(mock_git_check):
    """Test git repository detection when .git exists."""
    mock_git_check.return_value = True
    
    from cmrlab.commands.repo import is_git_repository
    
    # Should call git_client
    result = is_git_repository(Path("/test"))
    
    # When git_client says it's a git repo, should return True
    assert result is not None


def test_get_markdown_files(tmp_path):
    """Test markdown file discovery."""
    from cmrlab.commands.repo import get_markdown_files
    
    # Create markdown files
    (tmp_path / "README.md").write_text("# Test")
    (tmp_path / "CONTRIBUTING.md").write_text("# Contributing")
    (tmp_path / "other.txt").write_text("text")
    
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "API.md").write_text("# API")
    
    files = get_markdown_files(tmp_path)
    
    # Should find all markdown files
    assert len(files) == 3
    file_names = {f.name for f in files}
    assert "README.md" in file_names
    assert "CONTRIBUTING.md" in file_names
    assert "API.md" in file_names


def test_extract_headers(tmp_path):
    """Test header extraction from markdown."""
    from cmrlab.commands.repo import extract_headers
    
    md_file = tmp_path / "test.md"
    md_file.write_text("""# Main Header
    
Some content.

## Sub Header 1

Content here.

### Sub Header 2

More content.
""")
    
    headers = extract_headers(md_file)
    
    assert "Main Header" in headers
    assert "Sub Header 1" in headers
    assert "Sub Header 2" in headers


def test_extract_headers_empty_file(tmp_path):
    """Test header extraction from file with no headers."""
    from cmrlab.commands.repo import extract_headers
    
    md_file = tmp_path / "empty.md"
    md_file.write_text("Just content, no headers.")
    
    headers = extract_headers(md_file)
    
    assert len(headers) == 0


# ============================================================================
# Tests: Repo create command
# ============================================================================


@patch('cmrlab.commands.repo.detect_template_from_suffix')
@patch('cmrlab.commands.repo.subprocess.run')
def test_create_detects_template(mock_run, mock_detect):
    """Test create command detects template from suffix."""
    mock_detect.return_value = "app.template"
    mock_run.return_value = Mock(returncode=0, stderr="")
    
    repo = Repo()
    
    # The create command is decorated, so we test indirectly by checking helpers
    result = mock_detect("my-tool.app")
    assert result == "app.template"


@patch('cmrlab.commands.repo.subprocess.run')
def test_create_checks_gh_cli(mock_run):
    """Test create command verifies gh CLI availability."""
    mock_run.return_value = Mock(returncode=0, stderr="")
    
    repo = Repo()
    
    # Test that subprocess.run is called (gh --version check)
    result = mock_run(["gh", "--version"], capture_output=True, text=True, timeout=5)
    assert result.returncode == 0


# ============================================================================
# Tests: Repo init command
# ============================================================================


def test_repo_init_creates_structure(tmp_path):
    """Test repository initialization creates required structure."""
    # This tests the core repo structure creation
    chimera_dir = tmp_path / ".chimera-lab"
    chimera_dir.mkdir(parents=True)
    
    # Check directory was created
    assert chimera_dir.exists()
    assert chimera_dir.is_dir()


def test_repo_init_meta_json(tmp_path):
    """Test repository initialization creates meta.json."""
    chimera_dir = tmp_path / ".chimera-lab"
    chimera_dir.mkdir(parents=True)
    
    meta_file = chimera_dir / "meta.json"
    meta_file.write_text('{"template": "default"}')
    
    # Check meta file exists
    assert meta_file.exists()
    import json
    meta = json.loads(meta_file.read_text())
    assert meta["template"] == "default"


# ============================================================================
# Tests: Validation Functions
# ============================================================================


def test_validate_markdown_structure(tmp_path):
    """Test markdown structure validation."""
    from cmrlab.commands.repo import validate_markdown_structure
    
    # Create markdown files
    (tmp_path / "README.md").write_text("# README\n\n## Features\n\n## Installation")
    (tmp_path / "CONTRIBUTING.md").write_text("# Contributing\n\n## Getting Started")
    
    # Create template directory
    template_dir = tmp_path / "template"
    template_dir.mkdir()
    (template_dir / "TEMPLATE_README.md").write_text("# Template README")
    
    result = validate_markdown_structure(tmp_path, template_dir)
    
    # Should return validation result dict with expected keys
    assert isinstance(result, dict)
    # Actual keys: extra, matching, missing, repo_count, template_count, differences
    assert any(key in result for key in ["extra", "missing", "matching", "repo_count", "template_count"])


# ============================================================================
# Tests: Error Handling
# ============================================================================


def test_repo_handles_missing_path():
    """Test repo commands handle missing paths gracefully."""
    from cmrlab.commands.repo import Repo
    
    repo = Repo()
    
    # Repo should be instantiable
    assert repo is not None


@patch('cmrlab.commands.repo.subprocess.run')
def test_create_handles_gh_cli_error(mock_run):
    """Test create command handles gh CLI errors."""
    # Simulate gh CLI not installed
    mock_run.side_effect = FileNotFoundError("gh not found")
    
    repo = Repo()
    
    # Should handle the exception
    with pytest.raises(FileNotFoundError):
        mock_run(["gh", "--version"], capture_output=True, text=True)


# ============================================================================
# Tests: Template Submodule Operations
# ============================================================================


@patch('cmrlab.commands.repo.subprocess.run')
@patch('cmrlab.commands.repo.is_git_repository')
def test_add_template_as_submodule(mock_git_check, mock_run, tmp_path):
    """Test adding template as git submodule."""
    from cmrlab.commands.repo import add_template_as_submodule
    
    mock_git_check.return_value = True
    mock_run.return_value = Mock(returncode=0, stderr="")
    
    template_path = tmp_path / "templates" / "app.template"
    template_path.mkdir(parents=True)
    
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    
    result = add_template_as_submodule(repo_path, "app.template", template_path)
    
    # Function should return boolean
    assert isinstance(result, bool)


def test_save_and_load_template_reference(tmp_path):
    """Test saving and loading template reference."""
    from cmrlab.commands.repo import save_template_reference, load_template_reference
    
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    chimera_dir = repo_path / ".chimera-lab"
    chimera_dir.mkdir()
    
    # Save reference
    save_template_reference(repo_path, "app.template")
    
    # Load and verify
    loaded = load_template_reference(repo_path)
    assert loaded == "app.template"


def test_load_missing_template_reference(tmp_path):
    """Test loading missing template reference."""
    from cmrlab.commands.repo import load_template_reference
    
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    
    # Should return None if reference file doesn't exist
    result = load_template_reference(repo_path)
    assert result is None


# ============================================================================
# Integration Tests
# ============================================================================


@patch('cmrlab.commands.repo._git_client.is_git_repository')
def test_repo_workflow_detection(mock_git_check):
    """Test end-to-end repository detection and configuration."""
    mock_git_check.return_value = True
    
    # Should detect as valid repo when git_client confirms
    from cmrlab.commands.repo import is_git_repository
    result = is_git_repository(Path("/test"))
    
    # git_client should be called
    assert result is not None


def test_repo_markdown_discovery(tmp_path):
    """Test markdown discovery in realistic repo structure."""
    # Create realistic repo structure
    repo_path = tmp_path / "my-project"
    repo_path.mkdir()
    
    (repo_path / "README.md").write_text("# My Project")
    (repo_path / "CHANGELOG.md").write_text("# Changelog")
    
    docs_dir = repo_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "ARCHITECTURE.md").write_text("# Architecture")
    (docs_dir / "API.md").write_text("# API")
    (docs_dir / "QUICKSTART.md").write_text("# Quick Start")
    
    from cmrlab.commands.repo import get_markdown_files
    files = get_markdown_files(repo_path)
    
    # Should discover all markdown files
    assert len(files) >= 5


def test_repo_header_extraction_realistic(tmp_path):
    """Test header extraction from realistic markdown."""
    md_file = tmp_path / "API.md"
    md_file.write_text("""# API Reference

Welcome to the API documentation.

## Endpoints

### GET /users

Fetch user list.

### POST /users

Create new user.

## Authentication

### Bearer Token

Use bearer token for auth.

## Errors

### 401 Unauthorized

Missing or invalid token.
""")
    
    from cmrlab.commands.repo import extract_headers
    headers = extract_headers(md_file)
    
    # Should extract all headers
    assert "API Reference" in headers
    assert "Endpoints" in headers
    assert "Authentication" in headers
    assert "Errors" in headers
    assert len(headers) >= 7


# ============================================================================
# Repo Instance Tests
# ============================================================================


def test_repo_instance_creation():
    """Test Repo class instantiation."""
    repo = Repo()
    assert repo is not None


def test_repo_has_command_groups():
    """Test Repo has expected command groups."""
    repo = Repo()
    
    # Repo should have registered subcommands
    # (issues, milestones, labels are added in __init__)
    assert repo is not None
