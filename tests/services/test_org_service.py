"""Tests for OrgService.

Tests organization-level operations including:
- Repository discovery and filtering
- Statistics generation
- Hierarchy sorting and grouping
- Metadata operations

Target: OrgService 0% → 50%+ coverage (~15-25 tests)
"""

from pathlib import Path
from typing import Dict, List, Any
from unittest.mock import Mock, patch, MagicMock

import pytest

from cmrlab.services.org_service import OrgService
from cmrlab.types.repository import RepoModel
from cmrlab.types.service_models import OrgStatsResult


@pytest.fixture
def org_service():
    """Create OrgService instance."""
    return OrgService()


@pytest.fixture
def mock_repos():
    """Create mock repository data for testing."""
    return [
        RepoModel(
            name="chimera-lab-cli.app",
            path="/org/original.topic/chimera-lab-cli.app",
            template="app.template",
            level=2,
            parent="original.topic",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="original.topic",
            path="/org/original.topic",
            template="topic.template",
            level=1,
            parent="",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="app.template",
            path="/org/template.topic/app.template",
            template="",
            level=2,
            parent="template.topic",
            is_template=True,
            is_planned=False
        ),
        RepoModel(
            name="topic.template",
            path="/org/template.topic/topic.template",
            template="",
            level=2,
            parent="template.topic",
            is_template=True,
            is_planned=False
        ),
        RepoModel(
            name="future.topic",
            path="/org/future.topic",
            template="topic.template",
            level=1,
            parent="",
            is_template=False,
            is_planned=True
        )
    ]


# =============================================================================
# Repository Discovery Tests
# =============================================================================

class TestRepositoryDiscovery:
    """Test repository discovery methods."""

    def test_get_org_path_returns_path_resolver_path(self, org_service):
        """Test gets organization path from PathResolver."""
        with patch('cmrlab.services.org_service.PathResolver.get_org_path') as mock_get_path:
            mock_get_path.return_value = "/path/to/org"
            
            result = org_service.get_org_path()
            
            assert result == "/path/to/org"
            mock_get_path.assert_called_once()

    def test_get_org_path_returns_none_when_not_found(self, org_service):
        """Test returns None when organization not found."""
        with patch('cmrlab.services.org_service.PathResolver.get_org_path') as mock_get_path:
            mock_get_path.return_value = None
            
            result = org_service.get_org_path()
            
            assert result is None

    def test_get_all_repos_returns_path_resolver_repos(self, org_service, mock_repos):
        """Test gets all repositories from PathResolver."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_all_repos()
            
            assert result == mock_repos
            assert len(result) == 5
            mock_get_repos.assert_called_once()

    def test_get_repos_by_filter_without_pattern(self, org_service, mock_repos):
        """Test gets all repos when no pattern provided."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_repos_by_filter()
            
            assert result == mock_repos
            assert len(result) == 5

    def test_get_repos_by_filter_with_pattern(self, org_service, mock_repos):
        """Test filters repositories by pattern."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            with patch('cmrlab.services.org_service.filter_repos_by_pattern') as mock_filter:
                mock_get_repos.return_value = mock_repos
                filtered_repos = [mock_repos[0], mock_repos[1]]  # First 2 repos
                mock_filter.return_value = filtered_repos
                
                result = org_service.get_repos_by_filter(".topic")
                
                assert result == filtered_repos
                assert len(result) == 2
                mock_filter.assert_called_once_with(mock_repos, ".topic")

    def test_get_topic_repos_filters_by_suffix(self, org_service, mock_repos):
        """Test gets only repositories with .topic suffix."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_topic_repos()
            
            # Filter the topic repos manually from mock data
            topic_repos = [r for r in mock_repos if r.name.endswith(".topic")]
            assert len(result) == len(topic_repos)  # Should have 3: original, future, topic.template
            assert all(r.name.endswith(".topic") for r in result)

    def test_get_repos_by_template_filters_correctly(self, org_service, mock_repos):
        """Test gets repositories using specific template."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_repos_by_template("topic.template")
            
            assert len(result) == 2  # original.topic and future.topic
            assert all(r.template == "topic.template" for r in result)

    def test_get_template_repos_filters_by_is_template(self, org_service, mock_repos):
        """Test gets only template repositories."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_template_repos()
            
            assert len(result) == 2  # app.template and topic.template
            assert all(r.is_template for r in result)


# =============================================================================
# Statistics Tests
# =============================================================================

class TestStatistics:
    """Test organization statistics generation."""

    def test_get_org_stats_calculates_correctly(self, org_service, mock_repos):
        """Test calculates organization statistics correctly."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            result = org_service.get_org_stats()
            
            assert isinstance(result, OrgStatsResult)
            assert result.total_repos == 5
            
            # Check template counts
            expected_by_template = {
                "app.template": 1,
                "topic.template": 2,
                "unknown": 2  # The two templates without templates
            }
            assert result.by_template == expected_by_template
            
            # Check level counts
            expected_by_level = {1: 2, 2: 3}  # 2 at level 1, 3 at level 2
            assert result.by_level == expected_by_level
            
            # Check special counts
            assert result.template_repos == 2
            assert result.planned_repos == 1

    def test_get_org_stats_handles_empty_repos(self, org_service):
        """Test handles empty repository list."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = []
            
            result = org_service.get_org_stats()
            
            assert result.total_repos == 0
            assert result.by_template == {}
            assert result.by_level == {}
            assert result.template_repos == 0
            assert result.planned_repos == 0

    def test_get_org_stats_handles_none_template(self, org_service):
        """Test handles repositories with None template."""
        repos_with_none = [
            RepoModel(
                name="test.repo",
                path="/org/test.repo",
                template="",
                level=1,
                parent="",
                is_template=False,
                is_planned=False
            )
        ]
        
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = repos_with_none
            
            result = org_service.get_org_stats()
            
            assert result.by_template["unknown"] == 1


# =============================================================================
# Metadata Operations Tests
# =============================================================================

class TestMetadataOperations:
    """Test metadata loading operations."""

    def test_load_repo_metadata_calls_core_function(self, org_service):
        """Test delegates to core metadata loading function."""
        repo_path = Path("/path/to/repo")
        expected_metadata = {"name": "test-repo", "version": "1.0"}
        
        with patch('cmrlab.services.org_service._load_repo_metadata') as mock_load:
            mock_load.return_value = expected_metadata
            
            result = org_service.load_repo_metadata(repo_path)
            
            assert result == expected_metadata
            mock_load.assert_called_once_with(repo_path, strict=False)

    def test_load_repo_metadata_returns_none_when_not_found(self, org_service):
        """Test returns None when metadata file not found."""
        repo_path = Path("/path/to/repo")
        
        with patch('cmrlab.services.org_service._load_repo_metadata') as mock_load:
            mock_load.return_value = None
            
            result = org_service.load_repo_metadata(repo_path)
            
            assert result is None


# =============================================================================
# Sorting and Organization Tests
# =============================================================================

class TestSortingAndOrganization:
    """Test repository sorting and grouping methods."""

    def test_sort_repos_by_hierarchy_sorts_correctly(self, org_service, mock_repos):
        """Test sorts repositories by level then name."""
        result = org_service.sort_repos_by_hierarchy(mock_repos)
        
        # Should be sorted by level first, then name
        assert result[0].name == "future.topic"  # Level 1
        assert result[1].name == "original.topic"  # Level 1
        assert result[2].name == "app.template"  # Level 2
        assert result[3].name == "chimera-lab-cli.app"  # Level 2
        assert result[4].name == "topic.template"  # Level 2

    def test_sort_repos_by_hierarchy_handles_empty_list(self, org_service):
        """Test handles empty repository list."""
        result = org_service.sort_repos_by_hierarchy([])
        assert result == []

    def test_group_repos_by_parent_groups_correctly(self, org_service, mock_repos):
        """Test groups repositories by parent."""
        result = org_service.group_repos_by_parent(mock_repos)
        
        assert "root" in result  # Repos with no parent
        assert "original.topic" in result
        assert "template.topic" in result
        
        # Check grouping
        assert len(result["root"]) == 2  # original.topic and future.topic
        assert len(result["original.topic"]) == 1  # chimera-lab-cli.app
        assert len(result["template.topic"]) == 2  # app.template and topic.template

    def test_group_repos_by_parent_handles_empty_list(self, org_service):
        """Test handles empty repository list."""
        result = org_service.group_repos_by_parent([])
        assert result == {}

    def test_group_repos_by_parent_handles_all_root_repos(self, org_service):
        """Test handles repositories all at root level."""
        root_repos = [
            RepoModel(
                name="repo1",
                path="/org/repo1",
                template="",
                level=1,
                parent="",
                is_template=False,
                is_planned=False
            ),
            RepoModel(
                name="repo2",
                path="/org/repo2",
                template="",
                level=1,
                parent="",
                is_template=False,
                is_planned=False
            )
        ]
        
        result = org_service.group_repos_by_parent(root_repos)
        
        assert len(result) == 1
        assert "root" in result
        assert len(result["root"]) == 2


# =============================================================================
# Integration Tests
# =============================================================================

class TestOrgServiceIntegration:
    """Test OrgService integration scenarios."""

    def test_complete_workflow_with_real_data(self, org_service, mock_repos):
        """Test complete workflow from discovery to statistics."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            # Discovery
            all_repos = org_service.get_all_repos()
            assert len(all_repos) == 5
            
            # Filtering - only 2 repos end with .topic: original.topic and future.topic
            topic_repos = org_service.get_topic_repos()
            assert len(topic_repos) == 2
            
            # Statistics
            stats = org_service.get_org_stats()
            assert stats.total_repos == 5
            assert stats.template_repos == 2
            
            # Sorting
            sorted_repos = org_service.sort_repos_by_hierarchy(all_repos)
            assert sorted_repos[0].level <= sorted_repos[-1].level
            
            # Grouping
            grouped = org_service.group_repos_by_parent(all_repos)
            assert len(grouped) == 3  # root, original.topic, template.topic

    def test_handles_path_resolver_exceptions_gracefully(self, org_service):
        """Test handles PathResolver exceptions gracefully."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.side_effect = Exception("PathResolver error")
            
            with pytest.raises(Exception):
                org_service.get_all_repos()

    def test_service_initialization_is_lightweight(self):
        """Test service can be initialized quickly."""
        service = OrgService()
        assert service is not None
        # Service should not perform heavy operations on init

    def test_service_methods_are_independent(self, org_service, mock_repos):
        """Test service methods can be called independently."""
        with patch('cmrlab.services.org_service.PathResolver.get_repos') as mock_get_repos:
            mock_get_repos.return_value = mock_repos
            
            # Each method should work independently
            path = org_service.get_org_path()
            stats = org_service.get_org_stats()
            topics = org_service.get_topic_repos()
            
            # Methods should not interfere with each other
            assert mock_get_repos.call_count >= 2  # stats and topics both call it
