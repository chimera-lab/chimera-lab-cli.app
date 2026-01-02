"""Tests for cmrlab/services/knowledge_service.py.

Comprehensive tests for KnowledgeService covering:
- Agent operations (discovery, status, install, update)
- Prompt operations (discovery, status, install, update)
- Knowledge operations (discovery, status, install, update)
- Document status determination
- Root path detection
"""

from pathlib import Path
from unittest.mock import MagicMock, Mock, patch, call
import pytest
from datetime import datetime

pytest.skip("legacy functionality removed", allow_module_level=True)

from cmrlab.services.knowledge_service import KnowledgeService
from cmrlab.types.agents import (
    AgentDocument,
    PromptDocument,
    KnowledgeDocument,
    DocumentStatus,
)


class TestKnowledgeServiceInit:
    """Tests for KnowledgeService initialization."""
    
    def test_init_with_paths(self):
        """Test initialization with provided paths."""
        org_path = Path("/org")
        repo_path = Path("/repo")
        
        service = KnowledgeService(org_root=org_path, repo_root=repo_path)
        
        assert service.org_root == org_path
        assert service.repo_root == repo_path
    
    @patch.object(KnowledgeService, '_find_org_root')
    @patch.object(KnowledgeService, '_find_repo_root')
    def test_init_without_paths_searches(self, mock_find_repo, mock_find_org):
        """Test initialization without paths searches for them."""
        mock_find_org.return_value = Path("/found-org")
        mock_find_repo.return_value = Path("/found-repo")
        
        service = KnowledgeService()
        
        assert service.org_root == Path("/found-org")
        assert service.repo_root == Path("/found-repo")
        mock_find_org.assert_called_once()
        mock_find_repo.assert_called_once()


# ============================================================================
# Agent Operations Tests
# ============================================================================

class TestDiscoverAgents:
    """Tests for discover_agents method."""
    
    @pytest.fixture
    def service(self, tmp_path):
        """Create KnowledgeService with temp paths."""
        return KnowledgeService(org_root=tmp_path, repo_root=tmp_path)
    
    def test_discover_agents_with_directory(self, service, tmp_path):
        """Test discovering agents from specified directory."""
        agents_dir = tmp_path / "agents"
        agents_dir.mkdir()
        
        # Create mock agent files
        agent_file = agents_dir / "test-agent.md"
        agent_file.write_text(
            "---\nname: test-agent\nversion: 1.0\n---\n# Test Agent"
        )
        
        with patch.object(AgentDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "test-agent"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_agents(agents_dir)
        
        assert "test-agent" in result
        assert result["test-agent"] == mock_doc
    
    def test_discover_agents_default_directory(self, service, tmp_path):
        """Test discovering agents from default org directory."""
        agents_dir = tmp_path / ".chimera-lab" / "agents"
        agents_dir.mkdir(parents=True)
        
        agent_file = agents_dir / "agent1.md"
        agent_file.write_text("---\nname: agent1\nversion: 1.0\n---\n# Agent 1")
        
        with patch.object(AgentDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "agent1"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_agents()
        
        assert "agent1" in result
    
    def test_discover_agents_no_directory(self, service):
        """Test discovering when directory doesn't exist."""
        service.org_root = None
        result = service.discover_agents()
        assert result == {}
    
    def test_discover_agents_skip_invalid_files(self, service, tmp_path):
        """Test that invalid agent files are skipped."""
        agents_dir = tmp_path / "agents"
        agents_dir.mkdir()
        
        # Create mock valid and invalid files
        valid_file = agents_dir / "valid.md"
        valid_file.write_text("---\nname: valid\n---\n# Valid")
        
        invalid_file = agents_dir / "invalid.md"
        invalid_file.write_text("---\ninvalid frontmatter")
        
        with patch.object(AgentDocument, 'from_file') as mock_from_file:
            mock_valid = MagicMock()
            mock_valid.frontmatter.name = "valid"
            mock_from_file.side_effect = [mock_valid, Exception("Invalid")]
            
            result = service.discover_agents(agents_dir)
        
        assert len(result) == 1
        assert "valid" in result


class TestGetAgentStatus:
    """Tests for get_agent_status method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_agent_not_installed(self, service):
        """Test status when agent not installed."""
        status = service.get_agent_status(
            "test-agent",
            {"test-agent": Mock()},
            {}
        )
        assert status == DocumentStatus.AVAILABLE
    
    def test_agent_installed_not_in_org(self, service):
        """Test status when agent installed but not in org."""
        status = service.get_agent_status(
            "test-agent",
            {},
            {"test-agent": Mock()}
        )
        assert status == DocumentStatus.LOCAL
    
    def test_agent_outdated(self, service):
        """Test status when installed version differs from org."""
        org_agent = Mock()
        org_agent.frontmatter.version = "2.0"
        org_agent.file_path = None
        
        repo_agent = Mock()
        repo_agent.frontmatter.version = "1.0"
        repo_agent.file_path = None
        
        status = service.get_agent_status(
            "test-agent",
            {"test-agent": org_agent},
            {"test-agent": repo_agent}
        )
        assert status == DocumentStatus.OUTDATED
    
    def test_agent_customized(self, service, tmp_path):
        """Test status when agent is customized (newer mtime)."""
        org_file = tmp_path / "org-agent.md"
        org_file.write_text("original")
        
        repo_file = tmp_path / "repo-agent.md"
        repo_file.write_text("customized content")
        
        org_agent = Mock()
        org_agent.frontmatter.version = "1.0"
        org_agent.file_path = org_file
        
        repo_agent = Mock()
        repo_agent.frontmatter.version = "1.0"
        repo_agent.file_path = repo_file
        
        # Make repo file newer
        import os
        os.utime(repo_file, (10000, 10000))
        os.utime(org_file, (5000, 5000))
        
        status = service.get_agent_status(
            "test-agent",
            {"test-agent": org_agent},
            {"test-agent": repo_agent}
        )
        assert status == DocumentStatus.CUSTOMIZED
    
    def test_agent_installed(self, service, tmp_path):
        """Test status when agent properly installed."""
        file_path = tmp_path / "agent.md"
        file_path.write_text("content")
        
        org_agent = Mock()
        org_agent.frontmatter.version = "1.0"
        org_agent.file_path = file_path
        
        repo_agent = Mock()
        repo_agent.frontmatter.version = "1.0"
        repo_agent.file_path = file_path
        
        status = service.get_agent_status(
            "test-agent",
            {"test-agent": org_agent},
            {"test-agent": repo_agent}
        )
        assert status == DocumentStatus.INSTALLED


class TestInstallAgent:
    """Tests for install_agent method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_install_agent_success(self, service, tmp_path):
        """Test successful agent installation."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        org_agent_file = org_dir / "test-agent.md"
        org_agent_file.write_text("# Test Agent")
        
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        
        org_agent = Mock()
        org_agent.file_path = org_agent_file
        
        result = service.install_agent(
            "test-agent",
            {"test-agent": org_agent},
            repo_dir
        )
        
        assert result is True
        dest_file = repo_dir / ".github" / "agents" / "test-agent.md"
        assert dest_file.exists()
        assert dest_file.read_text() == "# Test Agent"
    
    def test_install_agent_already_exists_no_force(self, service, tmp_path):
        """Test that installation fails when file exists without force."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        org_agent_file = org_dir / "test-agent.md"
        org_agent_file.write_text("# Original")
        
        repo_dir = tmp_path / "repo"
        dest_dir = repo_dir / ".github" / "agents"
        dest_dir.mkdir(parents=True)
        dest_file = dest_dir / "test-agent.md"
        dest_file.write_text("# Existing")
        
        org_agent = Mock()
        org_agent.file_path = org_agent_file
        
        result = service.install_agent(
            "test-agent",
            {"test-agent": org_agent},
            repo_dir,
            force=False
        )
        
        assert result is False
        assert dest_file.read_text() == "# Existing"  # Unchanged
    
    def test_install_agent_force_overwrite(self, service, tmp_path):
        """Test that force option overwrites existing file."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        org_agent_file = org_dir / "test-agent.md"
        org_agent_file.write_text("# New Content")
        
        repo_dir = tmp_path / "repo"
        dest_dir = repo_dir / ".github" / "agents"
        dest_dir.mkdir(parents=True)
        dest_file = dest_dir / "test-agent.md"
        dest_file.write_text("# Old Content")
        
        org_agent = Mock()
        org_agent.file_path = org_agent_file
        
        result = service.install_agent(
            "test-agent",
            {"test-agent": org_agent},
            repo_dir,
            force=True
        )
        
        assert result is True
        assert dest_file.read_text() == "# New Content"
    
    def test_install_agent_not_found(self, service, tmp_path):
        """Test installation when agent not in org."""
        result = service.install_agent(
            "nonexistent",
            {},
            tmp_path
        )
        assert result is False


class TestUpdateAgent:
    """Tests for update_agent method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_update_agent_success(self, service, tmp_path):
        """Test successful agent update."""
        org_file = tmp_path / "org-agent.md"
        org_file.write_text("# Updated Content")
        
        repo_file = tmp_path / "repo-agent.md"
        repo_file.write_text("# Old Content")
        
        org_agent = Mock()
        org_agent.frontmatter.version = "2.0"
        org_agent.file_path = org_file
        
        repo_agent = Mock()
        repo_agent.frontmatter.version = "1.0"
        repo_agent.file_path = repo_file
        
        # Make both same mtime (not customized)
        import os
        os.utime(org_file, (5000, 5000))
        os.utime(repo_file, (5000, 5000))
        
        result = service.update_agent(
            "test-agent",
            {"test-agent": org_agent},
            {"test-agent": repo_agent}
        )
        
        assert result is True
        assert repo_file.read_text() == "# Updated Content"
    
    def test_update_agent_customized_no_force(self, service, tmp_path):
        """Test that customized agents aren't updated without force."""
        org_file = tmp_path / "org-agent.md"
        org_file.write_text("# New")
        
        repo_file = tmp_path / "repo-agent.md"
        repo_file.write_text("# Customized")
        
        org_agent = Mock()
        org_agent.frontmatter.version = "1.0"
        org_agent.file_path = org_file
        
        repo_agent = Mock()
        repo_agent.frontmatter.version = "1.0"
        repo_agent.file_path = repo_file
        
        # Make repo file newer (customized)
        import os
        os.utime(org_file, (5000, 5000))
        os.utime(repo_file, (10000, 10000))
        
        result = service.update_agent(
            "test-agent",
            {"test-agent": org_agent},
            {"test-agent": repo_agent},
            force=False
        )
        
        assert result is False
        assert repo_file.read_text() == "# Customized"  # Unchanged


# ============================================================================
# Prompt Operations Tests
# ============================================================================

class TestDiscoverPrompts:
    """Tests for discover_prompts method."""
    
    @pytest.fixture
    def service(self, tmp_path):
        """Create KnowledgeService with temp paths."""
        return KnowledgeService(org_root=tmp_path, repo_root=tmp_path)
    
    def test_discover_prompts_with_directory(self, service, tmp_path):
        """Test discovering prompts from specified directory."""
        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        
        prompt_file = prompts_dir / "test-prompt.md"
        prompt_file.write_text("---\nname: test-prompt\nversion: 1.0\n---\n# Test")
        
        with patch.object(PromptDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "test-prompt"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_prompts(prompts_dir)
        
        assert "test-prompt" in result
    
    def test_discover_prompts_default_directory(self, service, tmp_path):
        """Test discovering prompts from default org directory."""
        prompts_dir = tmp_path / ".chimera-lab" / "prompts"
        prompts_dir.mkdir(parents=True)
        
        prompt_file = prompts_dir / "prompt1.md"
        prompt_file.write_text("---\nname: prompt1\n---\n# Prompt 1")
        
        with patch.object(PromptDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "prompt1"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_prompts()
        
        assert "prompt1" in result


class TestGetPromptStatus:
    """Tests for get_prompt_status method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_prompt_not_installed(self, service):
        """Test status when prompt not installed."""
        status = service.get_prompt_status(
            "test-prompt",
            {"test-prompt": Mock()},
            {}
        )
        assert status == DocumentStatus.AVAILABLE


# ============================================================================
# Knowledge Operations Tests
# ============================================================================

class TestDiscoverKnowledge:
    """Tests for discover_knowledge method."""
    
    @pytest.fixture
    def service(self, tmp_path):
        """Create KnowledgeService with temp paths."""
        return KnowledgeService(org_root=tmp_path, repo_root=tmp_path)
    
    def test_discover_knowledge_with_directory(self, service, tmp_path):
        """Test discovering knowledge from specified directory."""
        knowledge_dir = tmp_path / "knowledge"
        knowledge_dir.mkdir()
        
        doc_file = knowledge_dir / "test-doc.md"
        doc_file.write_text("---\nname: test-doc\nversion: 1.0\n---\n# Test")
        
        with patch.object(KnowledgeDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "test-doc"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_knowledge(knowledge_dir)
        
        assert "test-doc" in result
    
    def test_discover_knowledge_default_directory(self, service, tmp_path):
        """Test discovering knowledge from default org directory."""
        knowledge_dir = tmp_path / ".chimera-lab" / "knowledge"
        knowledge_dir.mkdir(parents=True)
        
        doc_file = knowledge_dir / "doc1.md"
        doc_file.write_text("---\nname: doc1\n---\n# Doc 1")
        
        with patch.object(KnowledgeDocument, 'from_file') as mock_from_file:
            mock_doc = MagicMock()
            mock_doc.frontmatter.name = "doc1"
            mock_from_file.return_value = mock_doc
            
            result = service.discover_knowledge()
        
        assert "doc1" in result


class TestGetKnowledgeStatus:
    """Tests for get_knowledge_status method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_knowledge_not_installed(self, service):
        """Test status when knowledge not installed."""
        status = service.get_knowledge_status(
            "test-doc",
            {"test-doc": Mock()},
            {}
        )
        assert status == DocumentStatus.AVAILABLE
    
    def test_knowledge_installed_not_in_org(self, service):
        """Test status when knowledge installed but not in org."""
        status = service.get_knowledge_status(
            "test-doc",
            {},
            {"test-doc": Mock()}
        )
        assert status == DocumentStatus.LOCAL
    
    def test_knowledge_outdated(self, service):
        """Test status when installed version differs."""
        org_doc = Mock()
        org_doc.frontmatter.version = "2.0"
        org_doc.file_path = None
        
        repo_doc = Mock()
        repo_doc.frontmatter.version = "1.0"
        repo_doc.file_path = None
        
        status = service.get_knowledge_status(
            "test-doc",
            {"test-doc": org_doc},
            {"test-doc": repo_doc}
        )
        assert status == DocumentStatus.OUTDATED


class TestInstallKnowledge:
    """Tests for install_knowledge method."""
    
    @pytest.fixture
    def service(self):
        """Create KnowledgeService."""
        return KnowledgeService()
    
    def test_install_knowledge_success(self, service, tmp_path):
        """Test successful knowledge installation."""
        org_dir = tmp_path / "org"
        org_dir.mkdir()
        org_doc_file = org_dir / "test-doc.md"
        org_doc_file.write_text("# Test Doc")
        
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        
        org_doc = Mock()
        org_doc.file_path = org_doc_file
        
        result = service.install_knowledge(
            "test-doc",
            {"test-doc": org_doc},
            repo_dir
        )
        
        assert result is True
        dest_file = repo_dir / ".github" / "knowledge" / "test-doc.md"
        assert dest_file.exists()
        assert dest_file.read_text() == "# Test Doc"
    
    def test_install_knowledge_not_found(self, service, tmp_path):
        """Test installation when knowledge not in org."""
        result = service.install_knowledge(
            "nonexistent",
            {},
            tmp_path
        )
        assert result is False


# ============================================================================
# Root Path Detection Tests
# ============================================================================

class TestFindOrgRoot:
    """Tests for _find_org_root method."""
    
    def test_find_org_root_with_chimera_lab_config(self, tmp_path):
        """Test finding org root with .chimera-lab/config directory."""
        org_root = tmp_path / "org"
        org_root.mkdir()
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(parents=True)
        
        service = KnowledgeService(org_root=org_root)
        
        with patch('pathlib.Path.cwd', return_value=org_root):
            result = service._find_org_root()
        
        assert result == org_root
    
    def test_find_org_root_not_found(self, tmp_path):
        """Test when org root is not found."""
        service = KnowledgeService()
        
        with patch('pathlib.Path.cwd', return_value=tmp_path):
            result = service._find_org_root()
        
        assert result is None


class TestFindRepoRoot:
    """Tests for _find_repo_root method."""
    
    def test_find_repo_root_with_git_dir(self, tmp_path):
        """Test finding repo root with .git directory."""
        repo_root = tmp_path / "repo"
        repo_root.mkdir()
        git_dir = repo_root / ".git"
        git_dir.mkdir()
        
        service = KnowledgeService(repo_root=repo_root)
        
        with patch('pathlib.Path.cwd', return_value=repo_root):
            result = service._find_repo_root()
        
        assert result == repo_root
    
    def test_find_repo_root_not_found(self, tmp_path):
        """Test when repo root is not found."""
        service = KnowledgeService()
        
        with patch('pathlib.Path.cwd', return_value=tmp_path):
            result = service._find_repo_root()
        
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
