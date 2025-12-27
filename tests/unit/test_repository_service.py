"""Unit tests for RepositoryService.

Demonstrates testability with mocked GitClient.
"""

from pathlib import Path
from unittest.mock import Mock, MagicMock
import pytest

from cmrlab.services.git_client import GitClient
from cmrlab.services.repository_service import RepositoryService
from cmrlab.types.service_models import (
    TemplateDetectionResult,
    GitCommandResult,
)


def test_detect_template_from_suffix_topic():
    """Test template detection from .topic suffix."""
    service = RepositoryService()
    
    template = service.detect_template_from_suffix("my-project.topic")
    
    assert template == "topic.template"


def test_detect_template_from_suffix_app():
    """Test template detection from .app suffix."""
    service = RepositoryService()
    
    template = service.detect_template_from_suffix("my-cli.app")
    
    assert template == "app.template"


def test_detect_template_from_suffix_no_match():
    """Test template detection with no matching suffix."""
    service = RepositoryService()
    
    template = service.detect_template_from_suffix("random-repo")
    
    assert template is None


def test_detect_template_from_git_github_api():
    """Test template detection from GitHub API."""
    mock_git_client = Mock(spec=GitClient)
    mock_git_client.get_template_repository_name.return_value = "topic.template"
    mock_git_client.get_config.return_value = None
    
    service = RepositoryService(git_client=mock_git_client)
    
    result = service.detect_template_from_git(Path("/tmp/repo"))
    
    assert result.detected
    assert result.template_name == "topic.template"
    assert result.detection_method == "github_api"
    assert result.confidence == "high"


def test_detect_template_from_git_config():
    """Test template detection from git config."""
    mock_git_client = Mock(spec=GitClient)
    mock_git_client.get_template_repository_name.return_value = None
    mock_git_client.get_config.return_value = "app.template"
    
    service = RepositoryService(git_client=mock_git_client)
    
    result = service.detect_template_from_git(Path("/tmp/repo"))
    
    assert result.detected
    assert result.template_name == "app.template"
    assert result.detection_method == "git_config"
    assert result.confidence == "medium"


def test_detect_template_from_git_not_found():
    """Test template detection when no method succeeds."""
    mock_git_client = Mock(spec=GitClient)
    mock_git_client.get_template_repository_name.return_value = None
    mock_git_client.get_config.return_value = None
    
    service = RepositoryService(git_client=mock_git_client)
    
    result = service.detect_template_from_git(Path("/tmp/repo"))
    
    assert not result.detected
    assert result.template_name is None
    assert result.detection_method is None


def test_extract_headers():
    """Test extracting headers from markdown file."""
    import tempfile
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write("# Main Title\n")
        f.write("Some content\n")
        f.write("## Subtitle\n")
        f.write("### Section\n")
        temp_path = Path(f.name)
    
    try:
        service = RepositoryService()
        headers = service.extract_headers(temp_path)
        
        assert len(headers) == 3
        assert "Main Title" in headers
        assert "Subtitle" in headers
        assert "Section" in headers
    finally:
        temp_path.unlink()


def test_extract_headers_nonexistent_file():
    """Test extracting headers from non-existent file."""
    service = RepositoryService()
    
    headers = service.extract_headers(Path("/nonexistent/file.md"))
    
    assert headers == []


def test_get_available_templates_fallback():
    """Test getting available templates with fallback list."""
    service = RepositoryService()
    
    # This will use the fallback list since Walker likely won't work in test
    templates = service.get_available_templates()
    
    assert isinstance(templates, list)
    assert len(templates) > 0
    assert "topic.template" in templates
    assert "app.template" in templates
