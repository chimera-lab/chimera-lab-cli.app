"""Tests for PathResolver - Core path discovery functionality.

PathResolver is the CORE of the chimera-lab CLI, responsible for:
- Discovering organization roots (.org directories with .chimera-lab/)
- Finding repository roots (any directory with .chimera-lab/)
- Recursively traversing git submodules to find all repositories
- Caching results for performance

PathResolver provides comprehensive path navigation for the chimera-lab ecosystem.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from git import Repo, InvalidGitRepositoryError

from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.repository import RepoModel
from cmrlab.exceptions import PathNotFoundError


# ============================================================================
# PathResolver Initialization & Basics
# ============================================================================

class TestPathResolverBasics:
    """Test PathResolver class structure and constants."""
    
    def test_path_resolver_has_required_attributes(self):
        """Test PathResolver has all required class attributes."""
        assert hasattr(PathResolver, 'dir')
        assert PathResolver.dir == ".chimera-lab/"
        
        assert hasattr(PathResolver, 'env')
        assert PathResolver.env == "CHIMERA_LAB_CLI_ORG_PATH"
        
        assert hasattr(PathResolver, '_org_path_cache')
        assert hasattr(PathResolver, '_repo_path_cache')
    
    def test_clear_cache_resets_cached_paths(self):
        """Test clear_cache() resets both caches."""
        # Set caches
        PathResolver._org_path_cache = Path("/test/org")
        PathResolver._repo_path_cache = Path("/test/repo")
        
        # Clear
        PathResolver.clear_cache()
        
        # Verify cleared
        assert PathResolver._org_path_cache is None
        assert PathResolver._repo_path_cache is None


# ============================================================================
# get_repo_path() - Repository Root Discovery
# ============================================================================

class TestGetRepoPath:
    """Test get_repo_path() method for finding repository roots."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PathResolver.clear_cache()
    
    def test_get_repo_path_finds_chimera_lab_in_current_dir(self, tmp_path):
        """Test finding .chimera-lab/ in current directory."""
        # Create .chimera-lab/ directory
        chimera_dir = tmp_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            result = PathResolver.get_repo_path()
        
        assert result == tmp_path
        assert PathResolver._repo_path_cache == tmp_path
    
    def test_get_repo_path_searches_parent_directories(self, tmp_path):
        """Test searching parent directories for .chimera-lab/."""
        # Create structure: org/.chimera-lab/ and org/project/subdir/
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        project_dir = org_dir / "project.app"
        project_dir.mkdir()
        subdir = project_dir / "subdir"
        subdir.mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(subdir)):
            result = PathResolver.get_repo_path()
        
        # Should find org_dir (first parent with .chimera-lab/)
        assert result == org_dir
    
    def test_get_repo_path_returns_none_when_not_found(self, tmp_path):
        """Test returns None when no .chimera-lab/ found."""
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                result = PathResolver.get_repo_path()
        
        assert result is None
    
    def test_get_repo_path_fallback_to_env_variable(self, tmp_path):
        """Test fallback to CHIMERA_LAB_CLI_ORG_PATH environment variable."""
        env_org = tmp_path / "env.org"
        env_org.mkdir()
        (env_org / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=str(env_org)):
                result = PathResolver.get_repo_path()
        
        assert result == env_org
    
    def test_get_repo_path_caches_result(self, tmp_path):
        """Test caching behavior - second call returns cached value."""
        chimera_dir = tmp_path / ".chimera-lab"
        chimera_dir.mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            result1 = PathResolver.get_repo_path()
            result2 = PathResolver.get_repo_path()
        
        assert result1 == result2 == tmp_path
        assert PathResolver._repo_path_cache == tmp_path
    
    def test_get_repo_path_stops_at_filesystem_root(self, tmp_path):
        """Test stops searching at filesystem root."""
        # Start deep in filesystem without .chimera-lab/
        deep_path = tmp_path / "a" / "b" / "c" / "d"
        deep_path.mkdir(parents=True)
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(deep_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                result = PathResolver.get_repo_path()
        
        # Should stop and return None (no infinite loop)
        assert result is None


# ============================================================================
# get_org_path() - Organization Root Discovery
# ============================================================================

class TestGetOrgPath:
    """Test get_org_path() method for finding organization roots."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PathResolver.clear_cache()
    
    def test_get_org_path_finds_org_directory_with_chimera_lab(self, tmp_path):
        """Test finding directory ending with .org containing .chimera-lab/."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result = PathResolver.get_org_path()
        
        assert result == org_dir
        assert PathResolver._org_path_cache == org_dir
    
    def test_get_org_path_searches_parent_directories(self, tmp_path):
        """Test searching parent directories for .org with .chimera-lab/."""
        # Create org/.chimera-lab/ and org/project/subdir/
        org_dir = tmp_path / "chimera-lab.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        project_dir = org_dir / "project.app"
        project_dir.mkdir()
        subdir = project_dir / "src"
        subdir.mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(subdir)):
            result = PathResolver.get_org_path()
        
        assert result == org_dir
    
    def test_get_org_path_requires_org_suffix(self, tmp_path):
        """Test directory must end with .org (not just have .chimera-lab/)."""
        # Create directory with .chimera-lab/ but NOT ending with .org
        not_org_dir = tmp_path / "project.app"
        not_org_dir.mkdir()
        (not_org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(not_org_dir)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                result = PathResolver.get_org_path()
        
        # Should not find it (no .org suffix)
        assert result is None
    
    def test_get_org_path_supports_config_subdirectory_new_standard(self, tmp_path):
        """Test new standard: .chimera-lab/config/ in .org directory."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        chimera_dir = org_dir / ".chimera-lab"
        chimera_dir.mkdir()
        (chimera_dir / "config").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result = PathResolver.get_org_path()
        
        assert result == org_dir
    
    def test_get_org_path_fallback_to_env_variable(self, tmp_path):
        """Test fallback to CHIMERA_LAB_CLI_ORG_PATH environment variable."""
        env_org = tmp_path / "env.org"
        env_org.mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=str(env_org)):
                result = PathResolver.get_org_path()
        
        assert result == env_org
    
    def test_get_org_path_caches_result(self, tmp_path):
        """Test caching behavior - second call returns cached value."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result1 = PathResolver.get_org_path()
            result2 = PathResolver.get_org_path()
        
        assert result1 == result2 == org_dir
        assert PathResolver._org_path_cache == org_dir
    
    def test_get_org_path_returns_none_when_not_found(self, tmp_path):
        """Test returns None when no .org directory found."""
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                result = PathResolver.get_org_path()
        
        assert result is None


# ============================================================================
# require_org_path() and require_repo_path() - Mandatory Path Access
# ============================================================================

class TestRequireMethods:
    """Test require_org_path() and require_repo_path() that raise on failure."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PathResolver.clear_cache()
    
    def test_require_org_path_returns_path_when_found(self, tmp_path):
        """Test require_org_path() returns Path when org found."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result = PathResolver.require_org_path()
        
        assert result == org_dir
        assert isinstance(result, Path)
    
    def test_require_org_path_raises_when_not_found(self, tmp_path):
        """Test require_org_path() raises PathNotFoundError when org not found."""
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                with pytest.raises(PathNotFoundError) as exc_info:
                    PathResolver.require_org_path()
        
        assert "Unable to locate organization root" in str(exc_info.value)
        assert "CHIMERA_LAB_CLI_ORG_PATH" in str(exc_info.value)
    
    def test_require_repo_path_returns_path_when_found(self, tmp_path):
        """Test require_repo_path() returns Path when repo found."""
        (tmp_path / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            result = PathResolver.require_repo_path()
        
        assert result == tmp_path
        assert isinstance(result, Path)
    
    def test_require_repo_path_raises_when_not_found(self, tmp_path):
        """Test require_repo_path() raises PathNotFoundError when repo not found."""
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=None):
                with pytest.raises(PathNotFoundError) as exc_info:
                    PathResolver.require_repo_path()
        
        assert "Unable to locate repository root" in str(exc_info.value)
        assert ".chimera-lab/" in str(exc_info.value)


# ============================================================================
# find_org_root() - Non-Caching Organization Discovery
# ============================================================================

class TestFindOrgRoot:
    """Test find_org_root() static method (non-caching variant)."""
    
    def test_find_org_root_from_current_directory(self, tmp_path):
        """Test finding org root from current directory."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result = PathResolver.find_org_root()
        
        assert result == org_dir
    
    def test_find_org_root_with_explicit_start_path(self, tmp_path):
        """Test finding org root from explicit start path."""
        org_dir = tmp_path / "my.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        project_dir = org_dir / "project.app"
        project_dir.mkdir()
        
        result = PathResolver.find_org_root(start_path=project_dir)
        
        assert result == org_dir
    
    def test_find_org_root_with_config_directory_new_standard(self, tmp_path):
        """Test new standard: .chimera-lab/config/ directory."""
        org_dir = tmp_path / "new.org"
        org_dir.mkdir()
        config_dir = org_dir / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        result = PathResolver.find_org_root(start_path=org_dir)
        
        assert result == org_dir
    
    def test_find_org_root_returns_none_when_not_found(self, tmp_path):
        """Test returns None when no org root found."""
        with patch('cmrlab.core.path_resolver.getenv', return_value=None):
            result = PathResolver.find_org_root(start_path=tmp_path)
        
        assert result is None
    
    def test_find_org_root_fallback_to_environment_variable(self, tmp_path):
        """Test fallback to CHIMERA_LAB_CLI_ORG_PATH environment variable."""
        env_org = tmp_path / "env.org"
        env_org.mkdir()
        
        with patch('cmrlab.core.path_resolver.getenv', return_value=str(env_org)):
            result = PathResolver.find_org_root(start_path=tmp_path)
        
        assert result == env_org
    
    def test_find_org_root_stops_at_max_levels(self, tmp_path):
        """Test stops after 20 levels to prevent infinite loops."""
        # Create deep directory structure
        deep_path = tmp_path
        for i in range(25):
            deep_path = deep_path / f"level{i}"
        deep_path.mkdir(parents=True)
        
        with patch('cmrlab.core.path_resolver.getenv', return_value=None):
            result = PathResolver.find_org_root(start_path=deep_path)
        
        # Should stop after max_levels
        assert result is None


# ============================================================================
# get_repos() - Repository Discovery via Git Submodules
# ============================================================================

class TestGetRepos:
    """Test get_repos() method for discovering repositories."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PathResolver.clear_cache()
    
    def test_get_repos_returns_empty_when_no_org_path(self):
        """Test returns empty list when org path not found."""
        with patch.object(PathResolver, 'get_org_path', return_value=None):
            result = PathResolver.get_repos()
        
        assert result == []
        assert isinstance(result, list)
    
    def test_get_repos_discovers_single_repository(self, tmp_path):
        """Test discovering single repository (org root)."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        (org_dir / ".git").mkdir()
        
        # Mock Repo to avoid real git operations
        mock_repo = Mock(spec=Repo)
        mock_repo.working_dir = str(org_dir)
        mock_repo.submodules = []
        
        with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
            with patch('cmrlab.core.path_resolver.Repo', return_value=mock_repo):
                repos = PathResolver.get_repos()
        
        assert len(repos) == 1
        assert repos[0].name == "test.org"
        assert repos[0].path == str(org_dir)
        assert repos[0].level == 0
        assert repos[0].parent == ""
    
    def test_get_repos_discovers_repositories_with_submodules(self, tmp_path):
        """Test discovering repositories with git submodules."""
        org_dir = tmp_path / "org.org"
        org_dir.mkdir()
        (org_dir / ".git").mkdir()
        
        project_dir = org_dir / "project.app"
        project_dir.mkdir()
        (project_dir / ".git").mkdir()
        
        # Mock org repo with submodule
        mock_org = Mock(spec=Repo)
        mock_org.working_dir = str(org_dir)
        
        mock_submodule = Mock()
        mock_submodule.path = "project.app"
        mock_org.submodules = [mock_submodule]
        
        # Mock project repo (no submodules)
        mock_project = Mock(spec=Repo)
        mock_project.working_dir = str(project_dir)
        mock_project.submodules = []
        
        def repo_factory(path):
            if "org.org" in str(path) and "project" not in str(path):
                return mock_org
            else:
                return mock_project
        
        with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
            with patch('cmrlab.core.path_resolver.Repo', side_effect=repo_factory):
                repos = PathResolver.get_repos()
        
        assert len(repos) == 2
        # Org repo
        assert repos[0].name == "org.org"
        assert repos[0].level == 0
        # Project repo
        assert repos[1].name == "project.app"
        assert repos[1].level == 1
        assert repos[1].parent == "org.org"
    
    def test_get_repos_handles_invalid_git_repositories(self, tmp_path):
        """Test skips invalid git repositories gracefully."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        
        # Mock org with submodule that raises InvalidGitRepositoryError
        mock_org = Mock(spec=Repo)
        mock_org.working_dir = str(org_dir)
        
        mock_submodule = Mock()
        mock_submodule.path = "invalid_submodule"
        mock_org.submodules = [mock_submodule]
        
        def repo_factory(path):
            if "invalid_submodule" in str(path):
                raise InvalidGitRepositoryError()
            return mock_org
        
        with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
            with patch('cmrlab.core.path_resolver.Repo', side_effect=repo_factory):
                repos = PathResolver.get_repos()
        
        # Should only have org repo (submodule skipped)
        assert len(repos) == 1
        assert repos[0].name == "test.org"
    
    def test_get_repos_resolves_template_types_correctly(self, tmp_path):
        """Test resolves template types from repository names."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        
        # Mock repos with different suffixes
        repos_data = [
            ("project.topic", "topic.template", False),
            ("app.app", "app.template", False),
            ("lib.package", "package.template", False),
            ("repository.template", "repository.template", True),
            ("my.scaffold", "scaffold.template", False),
            ("overview.overview", "overview.template", False),
        ]
        
        mock_repos = []
        for name, expected_template, is_template in repos_data:
            repo = Mock(spec=Repo)
            repo.working_dir = str(org_dir / name)
            repo.submodules = []
            mock_repos.append((repo, expected_template, is_template))
        
        # Test each repo individually
        for mock_repo, expected_template, expected_is_template in mock_repos:
            with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
                with patch('cmrlab.core.path_resolver.Repo', return_value=mock_repo):
                    repos = PathResolver.get_repos()
            
            assert len(repos) == 1
            assert repos[0].template == expected_template
            assert repos[0].is_template == expected_is_template
    
    def test_get_repos_handles_exception_gracefully(self, tmp_path):
        """Test returns empty list on exception."""
        with patch.object(PathResolver, 'get_org_path', return_value=tmp_path):
            with patch('cmrlab.core.path_resolver.Repo', side_effect=Exception("Git error")):
                repos = PathResolver.get_repos()
        
        assert repos == []
    
    def test_get_repos_deduplicates_repositories_by_level(self, tmp_path):
        """Test deduplication: keeps repo with lowest level."""
        org_dir = tmp_path / "org.org"
        org_dir.mkdir()
        
        # Create scenario where same repo appears at different levels
        # (e.g., via multiple submodule paths)
        mock_org = Mock(spec=Repo)
        mock_org.working_dir = str(org_dir)
        mock_org.submodules = []
        
        with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
            with patch('cmrlab.core.path_resolver.Repo', return_value=mock_org):
                repos = PathResolver.get_repos()
        
        # Verify no duplicates
        repo_names = [r.name for r in repos]
        assert len(repo_names) == len(set(repo_names))


# ============================================================================
# Edge Cases and Error Handling
# ============================================================================

class TestEdgeCases:
    """Test edge cases and error scenarios."""
    
    def setup_method(self):
        """Clear cache before each test."""
        PathResolver.clear_cache()
    
    def test_get_repo_path_with_symlinks(self, tmp_path):
        """Test handling symbolic links in path traversal."""
        real_dir = tmp_path / "real.org"
        real_dir.mkdir()
        (real_dir / ".chimera-lab").mkdir()
        
        link_dir = tmp_path / "link"
        link_dir.symlink_to(real_dir)
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(link_dir)):
            result = PathResolver.get_repo_path()
        
        # Should resolve to linked directory
        assert result is not None
        assert (result / ".chimera-lab").exists()
    
    def test_environment_variable_with_nonexistent_path(self, tmp_path):
        """Test env variable pointing to nonexistent path."""
        nonexistent = tmp_path / "does_not_exist"
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(tmp_path)):
            with patch('cmrlab.core.path_resolver.getenv', return_value=str(nonexistent)):
                result = PathResolver.get_repo_path()
        
        # Should return None (env path doesn't exist)
        assert result is None
    
    def test_get_repos_with_deeply_nested_submodules(self, tmp_path):
        """Test handling deeply nested submodule hierarchies."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        
        # Create 3-level deep submodule structure
        level0 = Mock(spec=Repo)
        level0.working_dir = str(org_dir)
        
        level1_sub = Mock()
        level1_sub.path = "level1"
        level0.submodules = [level1_sub]
        
        level1 = Mock(spec=Repo)
        level1.working_dir = str(org_dir / "level1")
        
        level2_sub = Mock()
        level2_sub.path = "level2"
        level1.submodules = [level2_sub]
        
        level2 = Mock(spec=Repo)
        level2.working_dir = str(org_dir / "level1" / "level2")
        level2.submodules = []
        
        def repo_factory(path):
            path_str = str(path)
            if "level2" in path_str:
                return level2
            elif "level1" in path_str:
                return level1
            else:
                return level0
        
        with patch.object(PathResolver, 'get_org_path', return_value=org_dir):
            with patch('cmrlab.core.path_resolver.Repo', side_effect=repo_factory):
                repos = PathResolver.get_repos()
        
        # Should have all 3 levels
        assert len(repos) == 3
        assert repos[0].level == 0
        assert repos[1].level == 1
        assert repos[2].level == 2
    
    def test_cache_persists_across_calls_with_different_levels(self, tmp_path):
        """Test cache persists even when called with different level parameters."""
        org_dir = tmp_path / "test.org"
        org_dir.mkdir()
        (org_dir / ".chimera-lab").mkdir()
        
        with patch('cmrlab.core.path_resolver.getcwd', return_value=str(org_dir)):
            result1 = PathResolver.get_org_path(level=1)
            result2 = PathResolver.get_org_path(level=5)
        
        # Both should return same cached value
        assert result1 == result2 == org_dir
        assert PathResolver._org_path_cache == org_dir
