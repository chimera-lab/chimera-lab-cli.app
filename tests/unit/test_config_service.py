"""Tests for cmrlab/services/config_service.py.

Comprehensive tests for ConfigService covering:
- Organization configuration (load, save, validate)
- Repository configuration (load, save, validate)
- Effective configuration merging
- Organization-wide labels, milestones, issues
- Hierarchical repository configuration
- Root path detection
- Error handling and validation
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch
import pytest

pytest.skip("legacy functionality removed", allow_module_level=True)
import pytest

from cmrlab.services.config_service import (
    ConfigService,
    ConfigLoadError,
    ConfigSaveError,
    ConfigValidationError,
)
from cmrlab.types.config import (
    OrgConfig,
    RepoConfig,
    EffectiveConfig,
    OrgWideLabels,
    OrgWideMilestones,
    OrgWideIssues,
    HierarchicalRepoConfig,
    MergedRepoConfig,
)


class TestConfigServiceInit:
    """Tests for ConfigService initialization."""
    
    def test_instantiate(self):
        """Test creating ConfigService instance."""
        service = ConfigService()
        assert isinstance(service, ConfigService)


# ============================================================================
# Root Path Detection Tests
# ============================================================================

class TestFindOrgRoot:
    """Tests for find_org_root method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_find_org_root_success(self, service, tmp_path):
        """Test finding organization root with valid structure."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        chimera_lab_dir = org_dir / ".chimera-lab"
        chimera_lab_dir.mkdir()
        
        with patch('cmrlab.services.config_service.SettingsLoader.resolve_org_root') as mock_resolve:
            mock_resolve.return_value = org_dir
            result = service.find_org_root(org_dir)
        
        assert result == org_dir
    
    def test_find_org_root_not_found(self, service, tmp_path):
        """Test when org root is not found."""
        search_dir = tmp_path / "search"
        search_dir.mkdir()
        
        with patch('cmrlab.services.config_service.SettingsLoader.resolve_org_root') as mock_resolve:
            mock_resolve.return_value = search_dir
            result = service.find_org_root(search_dir)
        
        assert result is None
    
    def test_find_org_root_default_cwd(self, service):
        """Test finding org root from current working directory."""
        with patch('pathlib.Path.cwd') as mock_cwd:
            mock_cwd.return_value = Path("/home/user")
            with patch('cmrlab.services.config_service.SettingsLoader.resolve_org_root') as mock_resolve:
                mock_resolve.return_value = Path("/home")
                with patch('pathlib.Path.exists', return_value=True):
                    result = service.find_org_root()
                    assert result is not None


class TestFindRepoRoot:
    """Tests for find_repo_root method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_find_repo_root_success(self, service, tmp_path):
        """Test finding repository root with .git directory."""
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        git_dir = repo_dir / ".git"
        git_dir.mkdir()
        
        result = service.find_repo_root(repo_dir)
        
        assert result == repo_dir
    
    def test_find_repo_root_parent_directory(self, service, tmp_path):
        """Test finding repo root in parent directory."""
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        git_dir = repo_dir / ".git"
        git_dir.mkdir()
        
        subdir = repo_dir / "subdir"
        subdir.mkdir()
        
        result = service.find_repo_root(subdir)
        
        assert result == repo_dir
    
    def test_find_repo_root_not_found(self, service, tmp_path):
        """Test when repo root is not found."""
        result = service.find_repo_root(tmp_path)
        assert result is None


# ============================================================================
# Organization Configuration Tests
# ============================================================================

class TestLoadOrgConfig:
    """Tests for load_org_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_org_config_success(self, service, tmp_path):
        """Test successfully loading org config."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        config_dir = org_dir / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        config_file = config_dir / "settings.json"
        config_data = {"org_name": "Test Org", "github_org": "test-org"}
        config_file.write_text(json.dumps(config_data))
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = config_file
            with patch('cmrlab.types.config.OrgConfig.model_validate') as mock_validate:
                mock_config = MagicMock()
                mock_validate.return_value = mock_config
                
                result = service.load_org_config(org_dir)
                
                assert result == mock_config
    
    def test_load_org_config_not_found(self, service, tmp_path):
        """Test loading org config when file doesn't exist."""
        org_dir = tmp_path / "org"
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = org_dir / "nonexistent.json"
            
            with pytest.raises(ConfigLoadError):
                service.load_org_config(org_dir)
    
    def test_load_org_config_invalid_json(self, service, tmp_path):
        """Test loading org config with invalid JSON."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        
        config_file = org_dir / "settings.json"
        config_file.write_text("{ invalid json")
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = config_file
            
            with pytest.raises(ConfigLoadError):
                service.load_org_config(org_dir)


class TestSaveOrgConfig:
    """Tests for save_org_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_org_config_success(self, service, tmp_path):
        """Test successfully saving org config."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        config_dir = org_dir / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        config_file = config_dir / "settings.json"
        
        mock_config = MagicMock()
        mock_config.model_dump.return_value = {"org_name": "Test Org", "github_org": "test-org"}
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = config_file
            
            result = service.save_org_config(org_dir, mock_config)
        
        assert result == config_file
        assert config_file.exists()
        mock_config.touch.assert_called_once()
    
    def test_save_org_config_creates_directory(self, service, tmp_path):
        """Test that save_org_config creates directory if needed."""
        org_dir = tmp_path / "org"
        config_file = org_dir / ".chimera-lab" / "config" / "settings.json"
        
        mock_config = MagicMock()
        mock_config.model_dump.return_value = {}
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = config_file
            
            result = service.save_org_config(org_dir, mock_config)
        
        assert result.parent.exists()


class TestValidateOrgConfig:
    """Tests for validate_org_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_validate_org_config_valid(self, service):
        """Test validation of valid org config."""
        config = MagicMock()
        config.org_name = "Test Org"
        config.github_org = "test-org"
        
        # Should not raise
        service.validate_org_config(config)
    
    def test_validate_org_config_missing_name(self, service):
        """Test validation fails without org name."""
        config = MagicMock()
        config.org_name = None
        config.github_org = "test-org"
        
        with pytest.raises(ConfigValidationError):
            service.validate_org_config(config)
    
    def test_validate_org_config_missing_github_org(self, service):
        """Test validation fails without github_org."""
        config = MagicMock()
        config.org_name = "Test Org"
        config.github_org = None
        
        with pytest.raises(ConfigValidationError):
            service.validate_org_config(config)


# ============================================================================
# Repository Configuration Tests
# ============================================================================

class TestLoadRepoConfig:
    """Tests for load_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_repo_config_success(self, service, tmp_path):
        """Test successfully loading repo config."""
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        
        config_file = repo_dir / ".github" / "settings.json"
        config_file.parent.mkdir(parents=True)
        
        config_data = {"repo_name": "test-repo"}
        config_file.write_text(json.dumps(config_data))
        
        with patch('cmrlab.services.config_service.get_repo_config_path') as mock_path:
            mock_path.return_value = config_file
            with patch('cmrlab.types.config.RepoConfig.model_validate') as mock_validate:
                mock_config = MagicMock()
                mock_validate.return_value = mock_config
                
                result = service.load_repo_config(repo_dir)
                
                assert result == mock_config
    
    def test_load_repo_config_not_found(self, service, tmp_path):
        """Test loading repo config when file doesn't exist."""
        repo_dir = tmp_path / "repo"
        
        with patch('cmrlab.services.config_service.get_repo_config_path') as mock_path:
            mock_path.return_value = repo_dir / "nonexistent.json"
            
            with pytest.raises(ConfigLoadError):
                service.load_repo_config(repo_dir)


class TestSaveRepoConfig:
    """Tests for save_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_repo_config_success(self, service, tmp_path):
        """Test successfully saving repo config."""
        repo_dir = tmp_path / "repo"
        config_file = repo_dir / ".github" / "settings.json"
        
        mock_config = MagicMock()
        mock_config.model_dump.return_value = {"repo_name": "test-repo"}
        
        with patch('cmrlab.services.config_service.get_repo_config_path') as mock_path:
            mock_path.return_value = config_file
            
            result = service.save_repo_config(repo_dir, mock_config)
        
        assert result == config_file


class TestValidateRepoConfig:
    """Tests for validate_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_validate_repo_config_valid(self, service):
        """Test validation of valid repo config."""
        config = MagicMock()
        config.repo_name = "test-repo"
        
        # Should not raise
        service.validate_repo_config(config)
    
    def test_validate_repo_config_missing_name(self, service):
        """Test validation fails without repo name."""
        config = MagicMock()
        config.repo_name = None
        
        with pytest.raises(ConfigValidationError):
            service.validate_repo_config(config)


# ============================================================================
# Effective Configuration Tests
# ============================================================================

class TestGetEffectiveConfig:
    """Tests for get_effective_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_get_effective_config_with_both(self, service, tmp_path):
        """Test merging org and repo configs."""
        org_root = tmp_path / "org"
        repo_root = tmp_path / "repo"
        org_root.mkdir()
        repo_root.mkdir()
        
        mock_org_config = MagicMock()
        mock_repo_config = MagicMock()
        mock_effective = MagicMock()
        
        with patch.object(service, 'load_org_config') as mock_load_org:
            with patch.object(service, 'load_repo_config') as mock_load_repo:
                with patch('cmrlab.types.config.EffectiveConfig.from_configs') as mock_from:
                    mock_load_org.return_value = mock_org_config
                    mock_load_repo.return_value = mock_repo_config
                    mock_from.return_value = mock_effective
                    
                    result = service.get_effective_config(org_root, repo_root)
                    
                    assert result == mock_effective
                    mock_from.assert_called_once_with(mock_org_config, mock_repo_config)
    
    def test_get_effective_config_only_org(self, service, tmp_path):
        """Test when only org config exists."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        mock_org_config = MagicMock()
        mock_effective = MagicMock()
        
        with patch.object(service, 'load_org_config') as mock_load_org:
            with patch.object(service, 'find_repo_root', return_value=None):
                with patch('cmrlab.types.config.EffectiveConfig.from_configs') as mock_from:
                    mock_load_org.return_value = mock_org_config
                    mock_from.return_value = mock_effective
                    
                    result = service.get_effective_config(org_root=org_root)
                    
                    assert result == mock_effective
                    mock_from.assert_called_once_with(mock_org_config, None)


# ============================================================================
# Organization-Wide Labels/Milestones/Issues Tests
# ============================================================================

class TestLoadOrgLabels:
    """Tests for load_org_labels method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_org_labels_from_settings_loader(self, service, tmp_path):
        """Test loading org labels via SettingsLoader."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        
        mock_labels = MagicMock()
        mock_labels.groups = {"bug": [], "feature": []}
        
        with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_labels') as mock_to_labels:
            mock_to_labels.return_value = mock_labels
            
            result = service.load_org_labels(org_root)
        
        assert result == mock_labels
    
    def test_load_org_labels_file_not_found(self, service, tmp_path):
        """Test loading org labels when file doesn't exist."""
        org_root = tmp_path / "org"
        
        with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_labels') as mock_to:
            mock_to.side_effect = Exception("Not found")
            with patch('cmrlab.services.config_service.get_org_labels_path') as mock_path:
                mock_path.return_value = org_root / "labels.json"
                
                result = service.load_org_labels(org_root)
                
                assert isinstance(result, OrgWideLabels)
                assert result.groups == {}


class TestLoadOrgMilestones:
    """Tests for load_org_milestones method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_org_milestones_success(self, service, tmp_path):
        """Test loading org milestones."""
        org_root = tmp_path / "org"
        
        mock_milestones = MagicMock()
        mock_milestones.groups = {"v1.0": [], "v2.0": []}
        
        with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_milestones') as mock_to:
            mock_to.return_value = mock_milestones
            
            result = service.load_org_milestones(org_root)
        
        assert result == mock_milestones


class TestLoadOrgIssues:
    """Tests for load_org_issues method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_org_issues_success(self, service, tmp_path):
        """Test loading org issues."""
        org_root = tmp_path / "org"
        
        mock_issues = MagicMock()
        mock_issues.groups = {"bug": [], "enhancement": []}
        
        with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_issues') as mock_to:
            mock_to.return_value = mock_issues
            
            result = service.load_org_issues(org_root)
        
        assert result == mock_issues


# ============================================================================
# Save Organization-Wide Configs Tests
# ============================================================================

class TestSaveOrgLabels:
    """Tests for save_org_labels method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_org_labels_success(self, service, tmp_path):
        """Test saving org labels."""
        org_root = tmp_path / "org"
        labels_file = org_root / "labels.json"
        
        labels = OrgWideLabels(groups={"bug": [], "feature": []})
        
        with patch('cmrlab.services.config_service.get_org_labels_path') as mock_path:
            mock_path.return_value = labels_file
            
            result = service.save_org_labels(org_root, labels)
        
        assert result == labels_file


class TestSaveOrgMilestones:
    """Tests for save_org_milestones method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_org_milestones_success(self, service, tmp_path):
        """Test saving org milestones."""
        org_root = tmp_path / "org"
        milestones_file = org_root / "milestones.json"
        
        milestones = OrgWideMilestones(groups={"v1.0": []})
        
        with patch('cmrlab.services.config_service.get_org_milestones_path') as mock_path:
            mock_path.return_value = milestones_file
            
            result = service.save_org_milestones(org_root, milestones)
        
        assert result == milestones_file


class TestSaveOrgIssues:
    """Tests for save_org_issues method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_org_issues_success(self, service, tmp_path):
        """Test saving org issues."""
        org_root = tmp_path / "org"
        issues_file = org_root / "issues.json"
        
        issues = OrgWideIssues(groups={"bug": []})
        
        with patch('cmrlab.services.config_service.get_org_issues_path') as mock_path:
            mock_path.return_value = issues_file
            
            result = service.save_org_issues(org_root, issues)
        
        assert result == issues_file


# ============================================================================
# Hierarchical Repository Configuration Tests
# ============================================================================

class TestLoadHierarchicalRepoConfig:
    """Tests for load_hierarchical_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_load_hierarchical_repo_config_success(self, service, tmp_path):
        """Test loading hierarchical repo config."""
        repo_root = tmp_path / "repo"
        repo_root.mkdir()
        
        config_file = repo_root / ".github" / "hierarchical.json"
        config_file.parent.mkdir(parents=True)
        config_file.write_text(json.dumps({"labels": {}}))
        
        with patch('cmrlab.services.config_service.get_repo_hierarchical_config_path') as mock_path:
            mock_path.return_value = config_file
            with patch('cmrlab.types.config.HierarchicalRepoConfig.model_validate') as mock_validate:
                mock_config = MagicMock()
                mock_validate.return_value = mock_config
                
                result = service.load_hierarchical_repo_config(repo_root)
                
                assert result == mock_config
    
    def test_load_hierarchical_repo_config_not_found(self, service, tmp_path):
        """Test loading hierarchical config when file doesn't exist."""
        repo_root = tmp_path / "repo"
        
        with patch('cmrlab.services.config_service.get_repo_hierarchical_config_path') as mock_path:
            mock_path.return_value = repo_root / "hierarchical.json"
            
            result = service.load_hierarchical_repo_config(repo_root)
            
            assert isinstance(result, HierarchicalRepoConfig)


class TestSaveHierarchicalRepoConfig:
    """Tests for save_hierarchical_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_save_hierarchical_repo_config_success(self, service, tmp_path):
        """Test saving hierarchical repo config."""
        repo_root = tmp_path / "repo"
        config_file = repo_root / ".github" / "hierarchical.json"
        
        config = MagicMock()
        config.model_dump.return_value = {"labels": {}}
        
        with patch('cmrlab.services.config_service.get_repo_hierarchical_config_path') as mock_path:
            mock_path.return_value = config_file
            
            result = service.save_hierarchical_repo_config(repo_root, config)
        
        assert result == config_file


# ============================================================================
# Merge Repository Config Tests
# ============================================================================

class TestMergeRepoConfig:
    """Tests for merge_repo_config method."""
    
    @pytest.fixture
    def service(self):
        """Create ConfigService instance."""
        return ConfigService()
    
    def test_merge_repo_config_success(self, service, tmp_path):
        """Test merging repo config with org configs."""
        org_root = tmp_path / "org"
        repo_root = tmp_path / "repo"
        org_root.mkdir()
        repo_root.mkdir()
        
        mock_merged = MagicMock()
        
        with patch.object(service, 'find_org_root', return_value=org_root):
            with patch('cmrlab.services.config_service.SettingsLoader.load_settings') as mock_load:
                mock_load.side_effect = Exception("Not found")
                with patch.object(service, 'load_org_labels') as mock_labels:
                    with patch.object(service, 'load_org_milestones') as mock_milestones:
                        with patch.object(service, 'load_org_issues') as mock_issues:
                            with patch.object(service, 'load_hierarchical_repo_config') as mock_repo:
                                with patch('cmrlab.types.config.MergedRepoConfig.from_hierarchical') as mock_from:
                                    mock_labels.return_value = OrgWideLabels(groups={})
                                    mock_milestones.return_value = OrgWideMilestones(groups={})
                                    mock_issues.return_value = OrgWideIssues(groups={})
                                    mock_repo.return_value = HierarchicalRepoConfig()
                                    mock_from.return_value = mock_merged
                                    
                                    result = service.merge_repo_config(repo_root)
                                    
                                    assert result == mock_merged
    
    def test_merge_repo_config_no_org_root(self, service, tmp_path):
        """Test merging repo config when org root not found."""
        repo_root = tmp_path / "repo"
        
        with patch.object(service, 'find_org_root', return_value=None):
            with pytest.raises(ConfigLoadError):
                service.merge_repo_config(repo_root)
    
    def test_merge_repo_config_with_settings_loader(self, service, tmp_path):
        """Test merging using SettingsLoader method."""
        org_root = tmp_path / "org"
        repo_root = tmp_path / "repo"
        org_root.mkdir()
        repo_root.mkdir()
        
        mock_settings = MagicMock()
        mock_merged = MagicMock()
        
        with patch.object(service, 'find_org_root', return_value=org_root):
            with patch('cmrlab.services.config_service.SettingsLoader.load_settings') as mock_load:
                with patch('cmrlab.services.config_service.SettingsLoader.to_hierarchical_repo_config'):
                    with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_labels'):
                        with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_milestones'):
                            with patch('cmrlab.services.config_service.SettingsLoader.to_org_wide_issues'):
                                with patch('cmrlab.types.config.MergedRepoConfig.from_hierarchical') as mock_from:
                                    mock_load.return_value = mock_settings
                                    mock_from.return_value = mock_merged
                                    
                                    result = service.merge_repo_config(repo_root)
                                    
                                    assert result == mock_merged


# ============================================================================
# Static Method Tests
# ============================================================================

class TestStaticMethods:
    """Tests for static methods."""
    
    def test_get_repo_hierarchical_config_path(self, tmp_path):
        """Test getting repo hierarchical config path."""
        repo_root = tmp_path / "repo"
        
        with patch('cmrlab.services.config_service.get_repo_hierarchical_config_path') as mock_get:
            mock_get.return_value = repo_root / ".github" / "hierarchical.json"
            
            result = ConfigService.get_repo_hierarchical_config_path(repo_root)
            
            assert result == repo_root / ".github" / "hierarchical.json"


# ============================================================================
# Integration Tests
# ============================================================================

class TestConfigServiceIntegration:
    """Integration tests for ConfigService."""
    
    def test_save_and_load_org_config(self, tmp_path):
        """Test saving and loading org config."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        config_file = config_dir / "settings.json"
        config_data = {"org_name": "Test", "github_org": "test"}
        config_file.write_text(json.dumps(config_data))
        
        service = ConfigService()
        
        with patch('cmrlab.services.config_service.get_org_config_path') as mock_path:
            mock_path.return_value = config_file
            with patch('cmrlab.types.config.OrgConfig.model_validate') as mock_validate:
                mock_config = MagicMock()
                mock_config.org_name = "Test"
                mock_config.github_org = "test"
                mock_config.model_dump.return_value = config_data
                mock_validate.return_value = mock_config
                
                # Load
                loaded = service.load_org_config(org_root)
                assert loaded.org_name == "Test"
                
                # Validate
                service.validate_org_config(loaded)
                
                # Save
                saved_path = service.save_org_config(org_root, loaded)
                assert saved_path == config_file


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
