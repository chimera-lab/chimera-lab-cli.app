"""Unit tests for OrgService.

Demonstrates testability with mocked PathResolver.
"""

from unittest.mock import patch

from cmrlab.services.org_service import OrgService
from cmrlab.types.repository import RepoModel


def test_org_service_get_all_repos():
    """Test getting all repositories."""
    service = OrgService()
    
    mock_repos = [
        RepoModel(
            name="project1.topic",
            path="/org/project1.topic",
            template="topic.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="app1.app",
            path="/org/app1.app",
            template="app.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
    ]
    
    with patch('cmrlab.services.org_service.PathResolver.get_repos', return_value=mock_repos):
        repos = service.get_all_repos()
        
        assert len(repos) == 2
        assert repos[0].name == "project1.topic"
        assert repos[1].name == "app1.app"


def test_org_service_get_topic_repos():
    """Test getting only topic repositories."""
    service = OrgService()
    
    mock_repos = [
        RepoModel(
            name="project1.topic",
            path="/org/project1.topic",
            template="topic.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="app1.app",
            path="/org/app1.app",
            template="app.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
    ]
    
    with patch('cmrlab.services.org_service.PathResolver.get_repos', return_value=mock_repos):
        topic_repos = service.get_topic_repos()
        
        assert len(topic_repos) == 1
        assert topic_repos[0].name == "project1.topic"


def test_org_service_get_template_repos():
    """Test getting only template repositories."""
    service = OrgService()
    
    mock_repos = [
        RepoModel(
            name="topic.template",
            path="/org/topic.template",
            template="repository.template",
            level=0,
            parent="",
            is_template=True,
            is_planned=False
        ),
        RepoModel(
            name="app1.app",
            path="/org/app1.app",
            template="app.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
    ]
    
    with patch('cmrlab.services.org_service.PathResolver.get_repos', return_value=mock_repos):
        template_repos = service.get_template_repos()
        
        assert len(template_repos) == 1
        assert template_repos[0].name == "topic.template"
        assert template_repos[0].is_template


def test_org_service_get_org_stats():
    """Test getting organization statistics."""
    service = OrgService()
    
    mock_repos = [
        RepoModel(
            name="project1.topic",
            path="/org/project1.topic",
            template="topic.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="project2.topic",
            path="/org/project2.topic",
            template="topic.template",
            level=1,
            parent="project1.topic",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="app1.app",
            path="/org/app1.app",
            template="app.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
    ]
    
    with patch('cmrlab.services.org_service.PathResolver.get_repos', return_value=mock_repos):
        stats = service.get_org_stats()
        
        assert stats.total_repos == 3
        assert stats.by_template["topic.template"] == 2
        assert stats.by_template["app.template"] == 1
        assert stats.by_level[0] == 2
        assert stats.by_level[1] == 1
        assert stats.template_repos == 0
        assert stats.planned_repos == 0


def test_org_service_sort_repos_by_hierarchy():
    """Test sorting repositories by hierarchy."""
    service = OrgService()
    
    repos = [
        RepoModel(
            name="z-repo",
            path="/org/z-repo",
            template="topic.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="a-child",
            path="/org/a-child",
            template="topic.template",
            level=1,
            parent="z-repo",
            is_template=False,
            is_planned=False
        ),
        RepoModel(
            name="a-repo",
            path="/org/a-repo",
            template="topic.template",
            level=0,
            parent="",
            is_template=False,
            is_planned=False
        ),
    ]
    
    sorted_repos = service.sort_repos_by_hierarchy(repos)
    
    assert sorted_repos[0].name == "a-repo"
    assert sorted_repos[1].name == "z-repo"
    assert sorted_repos[2].name == "a-child"
