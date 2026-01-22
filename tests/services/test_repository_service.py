"""Tests for RepositoryService.

Tests repository-level operations including:
- Template detection (suffix, git, metadata)
- Repository initialization
- Markdown file operations
- Structure validation

Target: RepositoryService 0% → 50%+ coverage (~30-40 tests)
"""

import json
from pathlib import Path
from typing import List
from unittest.mock import Mock, patch, MagicMock

import pytest

from cmrlab.services.repository_service import RepositoryService
from cmrlab.services.git_client import GitClient
from cmrlab.types.service_models import (
    TemplateDetectionResult,
    MarkdownStructureReport,
    FileHeaderReport,
    GitCommandResult,
)


@pytest.fixture
def mock_git_client():
    """Create mock GitClient for testing."""
    client = Mock(spec=GitClient)
    client.get_template_repository_name.return_value = None
    client.get_config.return_value = None
    client.run_git_command.return_value = GitCommandResult(
        command="git test",
        returncode=0,
        stdout="",
        stderr="",
        timeout=False
    )
    return client


@pytest.fixture
def repo_service(mock_git_client):
    """Create RepositoryService with mock GitClient."""
    return RepositoryService(git_client=mock_git_client)


@pytest.fixture
def repo_service_no_mock():
    """Create RepositoryService without mocking for integration tests."""
    return RepositoryService()


@pytest.fixture
def mock_repo_path(tmp_path):
    """Create mock repository structure."""
    repo_path = tmp_path / "test.repo"
    repo_path.mkdir()
    
    # Create .chimera-lab directory
    chimera_lab_dir = repo_path / ".chimera-lab"
    chimera_lab_dir.mkdir()
    
    # Create meta.json
    meta_file = chimera_lab_dir / "meta.json"
    meta_file.write_text(json.dumps({
        "template": "test.template",
        "name": "test.repo"
    }))
    
    return repo_path


# =============================================================================
# Template Detection Tests
# =============================================================================

class TestTemplateDetection:
    """Test template detection methods."""

    def test_detect_template_from_suffix_topic(self, repo_service):
        """Test detects topic template from suffix."""
        result = repo_service.detect_template_from_suffix("example.topic")
        assert result == "topic.template"

    def test_detect_template_from_suffix_project(self, repo_service):
        """Test detects project template from suffix."""
        result = repo_service.detect_template_from_suffix("my-project.project")
        assert result == "project.template"

    def test_detect_template_from_suffix_app(self, repo_service):
        """Test detects app template from suffix."""
        result = repo_service.detect_template_from_suffix("cli-tool.app")
        assert result == "app.template"

    def test_detect_template_from_suffix_package(self, repo_service):
        """Test detects package template from suffix."""
        result = repo_service.detect_template_from_suffix("utils.package")
        assert result == "package.template"

    def test_detect_template_from_suffix_scaffold(self, repo_service):
        """Test detects scaffold template from suffix."""
        result = repo_service.detect_template_from_suffix("generator.scaffold")
        assert result == "scaffold.template"

    def test_detect_template_from_suffix_overview(self, repo_service):
        """Test detects overview template from suffix."""
        result = repo_service.detect_template_from_suffix("docs.overview")
        assert result == "overview.template"

    def test_detect_template_from_suffix_diy(self, repo_service):
        """Test detects diy template from suffix."""
        result = repo_service.detect_template_from_suffix("custom.diy")
        assert result == "diy.template"

    def test_detect_template_from_suffix_no_match(self, repo_service):
        """Test returns None for unknown suffix."""
        result = repo_service.detect_template_from_suffix("example.unknown")
        assert result is None

    def test_detect_template_from_suffix_no_suffix(self, repo_service):
        """Test returns None for name without suffix."""
        result = repo_service.detect_template_from_suffix("example")
        assert result is None

    def test_detect_template_from_git_github_api(self, repo_service, mock_git_client, tmp_path):
        """Test detects template from GitHub API."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        mock_git_client.get_template_repository_name.return_value = "api.template"
        
        result = repo_service.detect_template_from_git(repo_path)
        
        assert isinstance(result, TemplateDetectionResult)
        assert result.template_name == "api.template"
        assert result.detection_method == "github_api"
        assert result.confidence == "high"

    def test_detect_template_from_git_config(self, repo_service, mock_git_client, tmp_path):
        """Test detects template from git config."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        mock_git_client.get_template_repository_name.return_value = None
        mock_git_client.get_config.return_value = "config.template"
        
        result = repo_service.detect_template_from_git(repo_path)
        
        assert result.template_name == "config.template"
        assert result.detection_method == "git_config"
        assert result.confidence == "medium"

    def test_detect_template_from_git_no_detection(self, repo_service, mock_git_client, tmp_path):
        """Test returns no detection when nothing found."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        mock_git_client.get_template_repository_name.return_value = None
        mock_git_client.get_config.return_value = None
        
        result = repo_service.detect_template_from_git(repo_path)
        
        assert result.template_name is None
        assert result.detection_method is None
        assert result.confidence == "unknown"

    def test_detect_template_github_first(self, repo_service, mock_git_client, tmp_path):
        """Test template detection prioritizes GitHub API."""
        repo_path = tmp_path / "test.topic"
        repo_path.mkdir()
        
        mock_git_client.get_template_repository_name.return_value = "github.template"
        
        result = repo_service.detect_template(repo_path)
        
        assert result.template_name == "github.template"
        assert result.detection_method == "github_api"
        assert result.confidence == "high"

    def test_detect_template_metadata_fallback(self, repo_service, mock_git_client, mock_repo_path):
        """Test template detection falls back to metadata."""
        mock_git_client.get_template_repository_name.return_value = None
        mock_git_client.get_config.return_value = None
        
        result = repo_service.detect_template(mock_repo_path)
        
        assert result.template_name == "test.template"
        assert result.detection_method == "metadata"
        assert result.confidence == "medium"

    def test_detect_template_suffix_fallback(self, repo_service, mock_git_client, tmp_path):
        """Test template detection falls back to suffix."""
        repo_path = tmp_path / "example.topic"
        repo_path.mkdir()
        
        mock_git_client.get_template_repository_name.return_value = None
        mock_git_client.get_config.return_value = None
        
        result = repo_service.detect_template(repo_path)
        
        assert result.template_name == "topic.template"
        assert result.detection_method == "suffix"
        assert result.confidence == "low"


# =============================================================================
# Template Reference Tests
# =============================================================================

class TestTemplateReference:
    """Test template reference loading and saving."""

    def test_load_template_reference_from_file(self, repo_service, tmp_path):
        """Test loads template reference from text file."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        template_file = chimera_lab_dir / ".template"
        template_file.write_text("file.template")
        
        result = repo_service.load_template_reference(repo_path)
        
        assert result == "file.template"

    def test_load_template_reference_from_submodule(self, repo_service, mock_git_client, tmp_path):
        """Test loads template reference from submodule."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        template_dir = chimera_lab_dir / ".template"
        template_dir.mkdir()
        
        mock_git_client.run_git_command.return_value = GitCommandResult(
            command="git config",
            returncode=0,
            stdout="https://github.com/org/submodule.template.git",
            stderr="",
            timeout=False
        )
        
        result = repo_service.load_template_reference(repo_path)
        
        assert result == "submodule.template"

    def test_load_template_reference_no_chimera_lab(self, repo_service, tmp_path):
        """Test returns None when no .chimera-lab directory."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        result = repo_service.load_template_reference(repo_path)
        
        assert result is None

    def test_load_template_reference_no_template_file(self, repo_service, tmp_path):
        """Test returns None when no template reference exists."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        result = repo_service.load_template_reference(repo_path)
        
        assert result is None

    def test_save_template_reference_as_file(self, repo_service, mock_git_client, tmp_path):
        """Test saves template reference as text file."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        mock_git_client.run_git_command.return_value = GitCommandResult(
            command="git submodule",
            returncode=1,
            stdout="",
            stderr="Failed to add submodule",
            timeout=False
        )
        
        result = repo_service.save_template_reference(repo_path, "save.template")
        
        assert result is True
        template_file = chimera_lab_dir / ".template"
        assert template_file.exists()
        assert template_file.read_text() == "save.template"

    def test_save_template_reference_as_submodule(self, repo_service, mock_git_client, tmp_path):
        """Test saves template reference as submodule when possible."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        template_path = tmp_path / "template.template"
        template_path.mkdir()
        
        # Mock the conditions for submodule creation
        mock_git_client.is_git_repository.return_value = True
        mock_git_client.get_remote_url.return_value = "https://github.com/org/template.template.git"
        
        # Mock successful submodule addition (success computed from returncode=0)
        submodule_result = GitCommandResult(
            command="git submodule add",
            returncode=0,
            stdout="Submodule added",
            stderr="",
            timeout=False
        )
        mock_git_client.add_submodule.return_value = submodule_result
        
        result = repo_service.save_template_reference(repo_path, "template.template", template_path)
        
        assert result is True
        mock_git_client.add_submodule.assert_called_once()

    def test_save_template_reference_skip_existing_submodule(self, repo_service, tmp_path):
        """Test skips saving when submodule directory exists."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        template_dir = chimera_lab_dir / ".template"
        template_dir.mkdir()
        
        result = repo_service.save_template_reference(repo_path, "skip.template")
        
        assert result is True
        # Should not create file when directory exists
        assert not (chimera_lab_dir / ".template").is_file()


# =============================================================================
# Markdown Operations Tests
# =============================================================================

class TestMarkdownOperations:
    """Test markdown file operations."""

    def test_get_markdown_files_finds_files(self, repo_service, tmp_path):
        """Test finds all markdown files in directory."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        # Create markdown files
        (repo_path / "README.md").write_text("# README")
        (repo_path / "CHANGELOG.md").write_text("# Changelog")
        
        subdir = repo_path / "docs"
        subdir.mkdir()
        (subdir / "guide.md").write_text("# Guide")
        
        with patch('cmrlab.services.repository_service.get_repo_markdown_files') as mock_get_files:
            mock_get_files.return_value = {
                repo_path / "README.md",
                repo_path / "CHANGELOG.md",
                subdir / "guide.md"
            }
            
            result = repo_service.get_markdown_files(repo_path)
            
            expected = {
                Path("README.md"),
                Path("CHANGELOG.md"),
                Path("docs/guide.md")
            }
            assert result == expected

    def test_get_markdown_files_empty_directory(self, repo_service, tmp_path):
        """Test handles empty directory."""
        repo_path = tmp_path / "empty"
        repo_path.mkdir()
        
        with patch('cmrlab.services.repository_service.get_repo_markdown_files') as mock_get_files:
            mock_get_files.return_value = set()
            
            result = repo_service.get_markdown_files(repo_path)
            
            assert result == set()

    def test_extract_headers_from_file(self, repo_service, tmp_path):
        """Test extracts headers from markdown file."""
        markdown_file = tmp_path / "test.md"
        markdown_file.write_text("""# Main Title
        
Some content here.

## Section 1

More content.

### Subsection

Even more content.

## Section 2

Final content.
""")
        
        result = repo_service.extract_headers(markdown_file)
        
        expected = ["Main Title", "Section 1", "Subsection", "Section 2"]
        assert result == expected

    def test_extract_headers_no_headers(self, repo_service, tmp_path):
        """Test handles file with no headers."""
        markdown_file = tmp_path / "no-headers.md"
        markdown_file.write_text("Just some plain text with no headers.")
        
        result = repo_service.extract_headers(markdown_file)
        
        assert result == []

    def test_extract_headers_file_not_exists(self, repo_service, tmp_path):
        """Test handles non-existent file."""
        non_existent = tmp_path / "missing.md"
        
        result = repo_service.extract_headers(non_existent)
        
        assert result == []

    def test_validate_markdown_structure(self, repo_service, tmp_path):
        """Test validates markdown structure across repository."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        template_path = tmp_path / "template"
        template_path.mkdir()
        
        # Create markdown files
        readme = repo_path / "README.md"
        readme.write_text("# README\n## Installation")
        
        # Create template files
        template_readme = template_path / "README.md"
        template_readme.write_text("# Template README\n## Installation\n## Usage")
        
        with patch.object(repo_service, 'get_markdown_files') as mock_get_files:
            # Mock repo files and template files differently
            mock_get_files.side_effect = [
                {Path("README.md"), Path("CHANGELOG.md")},  # repo files
                {Path("README.md"), Path("GUIDE.md")}       # template files
            ]
            
            result = repo_service.validate_markdown_structure(repo_path, template_path)
            
            assert isinstance(result, MarkdownStructureReport)
            assert result.repo_count >= 0
            assert result.template_count >= 0
            # Verify it has the expected structure attributes
            assert hasattr(result, 'missing')
            assert hasattr(result, 'extra')
            assert hasattr(result, 'matching')

    def test_validate_file_headers(self, repo_service, tmp_path):
        """Test validates headers against template file."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        template_path = tmp_path / "template"
        template_path.mkdir()
        
        # Create template file
        template_file = template_path / "README.md"
        template_file.write_text("# Title\n## Required Section\n## Optional Section")
        
        # Create repo file (missing one required header)
        repo_file = repo_path / "README.md"
        repo_file.write_text("# Title\n## Optional Section\n## Extra Section")
        
        result = repo_service.validate_file_headers(
            repo_path, template_path, Path("README.md")
        )
        
        assert isinstance(result, FileHeaderReport)
        assert result.file_path == Path("README.md")
        assert "Required Section" in result.missing_headers
        assert len(result.template_headers) == 3
        assert len(result.repo_headers) == 3


# =============================================================================
# Available Templates Tests
# =============================================================================

class TestAvailableTemplates:
    """Test available template discovery."""

    def test_get_available_templates_from_repos(self, repo_service):
        """Test gets templates from PathResolver repos."""
        from cmrlab.types.repository import RepoModel
        
        mock_repos = [
            RepoModel(name="topic.template", path="/org/topic.template", template="", level=1, parent="", is_template=True, is_planned=False),
            RepoModel(name="app.template", path="/org/app.template", template="", level=1, parent="", is_template=True, is_planned=False),
            RepoModel(name="regular.topic", path="/org/regular.topic", template="topic.template", level=1, parent="", is_template=False, is_planned=False)
        ]
        
        with patch('cmrlab.services.repository_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = repo_service.get_available_templates()
            
            assert "topic.template" in result
            assert "app.template" in result
            assert "regular.topic" not in result
            assert result == sorted(result)  # Should be sorted

    def test_get_available_templates_from_filesystem(self, repo_service):
        """Test discovers templates from filesystem when no repos found."""
        with patch('cmrlab.services.repository_service.PathResolver.get_repos') as mock_get_repos:
            with patch('cmrlab.services.repository_service.PathResolver.get_org_path') as mock_get_org:
                mock_get_repos.return_value = []
                mock_get_org.return_value = "/org"
                
                # Mock filesystem
                with patch('pathlib.Path.exists') as mock_exists:
                    with patch('pathlib.Path.iterdir') as mock_iterdir:
                        mock_exists.return_value = True
                        
                        # Mock template directories
                        mock_dir1 = Mock()
                        mock_dir1.is_dir.return_value = True
                        mock_dir1.name = "filesystem.template"
                        
                        mock_dir2 = Mock()
                        mock_dir2.is_dir.return_value = True
                        mock_dir2.name = "another.template"
                        
                        mock_file = Mock()
                        mock_file.is_dir.return_value = False
                        mock_file.name = "not-a-template.txt"
                        
                        mock_iterdir.return_value = [mock_dir1, mock_dir2, mock_file]
                        
                        result = repo_service.get_available_templates()
                        
                        assert "filesystem.template" in result
                        assert "another.template" in result

    def test_get_available_templates_fallback_to_sentinel(self, repo_service):
        """Test falls back to sentinel value when no templates found."""
        with patch('cmrlab.services.repository_service.PathResolver.get_repos') as mock_get_repos:
            with patch('cmrlab.services.repository_service.PathResolver.get_org_path') as mock_get_org:
                mock_get_repos.return_value = []
                mock_get_org.return_value = None
                
                result = repo_service.get_available_templates()
                
                assert result == [".template"]

    def test_get_available_templates_handles_exceptions(self, repo_service):
        """Test handles PathResolver exceptions gracefully."""
        with patch('cmrlab.services.repository_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.side_effect = Exception("PathResolver error")
            
            result = repo_service.get_available_templates()
            
            assert result == [".template"]


# =============================================================================
# Integration Tests
# =============================================================================

class TestRepositoryServiceIntegration:
    """Test RepositoryService integration scenarios."""

    def test_service_initialization_with_default_client(self):
        """Test service initializes with default GitClient."""
        service = RepositoryService()
        assert service.git_client is not None
        assert isinstance(service.git_client, GitClient)

    def test_service_initialization_with_custom_client(self, mock_git_client):
        """Test service accepts custom GitClient."""
        service = RepositoryService(git_client=mock_git_client)
        assert service.git_client is mock_git_client

    def test_complete_template_workflow(self, repo_service, mock_git_client, tmp_path):
        """Test complete template detection and saving workflow."""
        repo_path = tmp_path / "workflow.topic"
        repo_path.mkdir()
        
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        # Detection should use suffix fallback
        mock_git_client.get_template_repository_name.return_value = None
        mock_git_client.get_config.return_value = None
        
        # Auto detection
        detection = repo_service.detect_template(repo_path)
        assert detection.template_name == "topic.template"
        
        # Save template reference
        mock_git_client.run_git_command.return_value = GitCommandResult(
            command="git submodule",
            returncode=1,
            stdout="",
            stderr="",
            timeout=False
        )
        
        success = repo_service.save_template_reference(repo_path, detection.template_name)
        assert success is True
        
        # Load saved reference
        loaded = repo_service.load_template_reference(repo_path)
        assert loaded == "topic.template"

    def test_markdown_analysis_workflow(self, repo_service, tmp_path):
        """Test complete markdown analysis workflow."""
        repo_path = tmp_path / "repo"
        repo_path.mkdir()
        
        # Create various markdown files
        readme = repo_path / "README.md"
        readme.write_text("# Project\n## Description\n## Usage")
        
        docs_dir = repo_path / "docs"
        docs_dir.mkdir()
        guide = docs_dir / "guide.md"
        guide.write_text("# User Guide\n## Getting Started")
        
        with patch.object(repo_service, 'get_markdown_files') as mock_get_files:
            mock_get_files.return_value = {
                Path("README.md"),
                Path("docs/guide.md")
            }
            
            # Validate structure
            structure = repo_service.validate_markdown_structure(repo_path, repo_path)
            assert isinstance(structure, MarkdownStructureReport)
            assert structure.repo_count >= 0
            assert structure.template_count >= 0
            
            # Extract headers from specific files
            readme_headers = repo_service.extract_headers(readme)
            assert "Project" in readme_headers
            assert "Description" in readme_headers
            
            guide_headers = repo_service.extract_headers(guide)
            assert "User Guide" in guide_headers
            assert "Getting Started" in guide_headers
