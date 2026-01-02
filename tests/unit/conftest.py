"""Shared pytest fixtures for cmrlab unit tests.

Provides reusable agent and knowledge document objects so individual test
modules stay lean and focused on behavior instead of setup code.
"""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from cmrlab.types.agents import (
    AgentDocument,
    DocumentStatus,
    Frontmatter,
    KnowledgeDocument,
    PromptDocument,
)


# ---------------------------------------------------------------------------
# Shared utilities
# ---------------------------------------------------------------------------


@pytest.fixture
def runner() -> CliRunner:
    """Provide a Typer CLI runner for command tests."""
    return CliRunner()


# ---------------------------------------------------------------------------
# Knowledge fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_knowledge_frontmatter() -> Frontmatter:
    """Mock knowledge document frontmatter."""
    return Frontmatter(
        name="test-knowledge",
        version="1.0.0",
        description="Test knowledge document",
        category="testing",
        tags=["test", "documentation"],
        author="test-author",
        references=["reference-1", "reference-2"],
    )


@pytest.fixture
def mock_knowledge_document(mock_knowledge_frontmatter: Frontmatter) -> KnowledgeDocument:
    """Mock KnowledgeDocument."""
    return KnowledgeDocument(
        frontmatter=mock_knowledge_frontmatter,
        content="# Test Knowledge\n\n## References\n\nreference-1\nreference-2",
        file_path=Path("/org/.chimera-lab/knowledge/test-knowledge.md"),
        status=DocumentStatus.AVAILABLE,
    )


@pytest.fixture
def mock_org_knowledge() -> dict[str, KnowledgeDocument]:
    """Mock organization knowledge documents."""
    org_doc = KnowledgeDocument(
        frontmatter=Frontmatter(
            name="org-knowledge",
            version="2.0.0",
            description="Org knowledge",
            category="org",
            references=["ref1"],
        ),
        content="# Org Knowledge\n\n## References\n\nref1",
        file_path=Path("/org/.chimera-lab/knowledge/org-knowledge.md"),
        status=DocumentStatus.AVAILABLE,
    )
    return {"org-knowledge": org_doc}


@pytest.fixture
def mock_repo_knowledge() -> dict[str, KnowledgeDocument]:
    """Mock repository knowledge documents."""
    repo_doc = KnowledgeDocument(
        frontmatter=Frontmatter(
            name="repo-knowledge",
            version="1.5.0",
            description="Repo knowledge",
            category="repo",
            references=[],
        ),
        content="# Repo Knowledge",
        file_path=Path("/repo/.github/knowledge/repo-knowledge.md"),
        status=DocumentStatus.INSTALLED,
    )
    return {"repo-knowledge": repo_doc}


# ---------------------------------------------------------------------------
# Agent fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_agent_frontmatter() -> Frontmatter:
    """Create mock agent frontmatter."""
    return Frontmatter(
        name="test-agent",
        version="1.0.0",
        description="Test agent for unit testing",
        role="Testing",
        mode="test-mode",
        tags=["test", "unit"],
        dependencies=["dependency-agent"],
        author="Test Author",
    )


@pytest.fixture
def mock_agent_document(mock_agent_frontmatter: Frontmatter) -> AgentDocument:
    """Create mock agent document."""
    return AgentDocument(
        frontmatter=mock_agent_frontmatter,
        content="# Test Agent\n\nThis is a test agent content.",
        file_path=Path("/test/agents/test-agent.md"),
        status=DocumentStatus.LOCAL,
    )


@pytest.fixture
def mock_org_agents(mock_agent_document: AgentDocument) -> dict[str, AgentDocument]:
    """Create mock organization agents dictionary."""
    return {
        "test-agent": mock_agent_document,
        "another-agent": AgentDocument(
            frontmatter=Frontmatter(
                name="another-agent",
                version="2.0.0",
                description="Another test agent",
            ),
            content="# Another Agent",
            file_path=Path("/test/agents/another-agent.md"),
            status=DocumentStatus.AVAILABLE,
        ),
    }


@pytest.fixture
def mock_repo_agents() -> dict[str, AgentDocument]:
    """Create mock repository agents dictionary."""
    return {
        "test-agent": AgentDocument(
            frontmatter=Frontmatter(
                name="test-agent",
                version="0.9.0",
                description="Test agent for unit testing",
            ),
            content="# Test Agent\n\nOld content.",
            file_path=Path("/test/repo/agents/test-agent.md"),
            status=DocumentStatus.INSTALLED,
        ),
    }


# ---------------------------------------------------------------------------
# Prompt fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_prompt_frontmatter() -> Frontmatter:
    """Create mock prompt frontmatter."""
    return Frontmatter(
        name="test-prompt",
        version="1.0.0",
        description="Test prompt for unit testing",
        tags=["test", "unit"],
        dependencies=["dependency-prompt"],
        author="Test Author",
    )


@pytest.fixture
def mock_prompt_document(mock_prompt_frontmatter: Frontmatter) -> PromptDocument:
    """Create mock prompt document."""
    return PromptDocument(
        frontmatter=mock_prompt_frontmatter,
        content="# Test Prompt\n\nThis is a test prompt content.",
        file_path=Path("/test/prompts/test-prompt.md"),
        status=DocumentStatus.LOCAL,
    )


@pytest.fixture
def mock_org_prompts(mock_prompt_document: PromptDocument) -> dict[str, PromptDocument]:
    """Create mock organization prompts dictionary."""
    return {
        "test-prompt": mock_prompt_document,
        "another-prompt": PromptDocument(
            frontmatter=Frontmatter(
                name="another-prompt",
                version="2.0.0",
                description="Another test prompt",
            ),
            content="# Another Prompt",
            file_path=Path("/test/prompts/another-prompt.md"),
            status=DocumentStatus.AVAILABLE,
        ),
    }


@pytest.fixture
def mock_repo_prompts() -> dict[str, PromptDocument]:
    """Create mock repository prompts dictionary."""
    return {
        "test-prompt": PromptDocument(
            frontmatter=Frontmatter(
                name="test-prompt",
                version="0.9.0",
                description="Test prompt for unit testing",
            ),
            content="# Test Prompt\n\nOld content.",
            file_path=Path("/test/repo/prompts/test-prompt.md"),
            status=DocumentStatus.INSTALLED,
        )
    }


# ---------------------------------------------------------------------------
# Organization structure fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def temp_org_structure(tmp_path: Path) -> Path:
    """Create a temporary organization structure for testing.
    
    Creates:
    - .chimera-lab/
      - config/
        - org.json
      - agents/
      - docs/
      - knowledge/
      - prompts/
    
    Args:
        tmp_path: pytest tmp_path fixture
        
    Returns:
        Path to the test organization root
    """
    org_root = tmp_path / "test.org"
    org_root.mkdir()
    
    # Create .chimera-lab directory structure
    chimera_dir = org_root / ".chimera-lab"
    chimera_dir.mkdir()
    
    config_dir = chimera_dir / "config"
    config_dir.mkdir()
    
    agents_dir = chimera_dir / "agents"
    agents_dir.mkdir()
    
    docs_dir = chimera_dir / "docs"
    docs_dir.mkdir()
    
    knowledge_dir = chimera_dir / "knowledge"
    knowledge_dir.mkdir()
    
    prompts_dir = chimera_dir / "prompts"
    prompts_dir.mkdir()
    
    # Create a basic org.json
    org_config = {
        "org_name": "test-org",
        "github_org": "test-org-github",
        "template_root": str(org_root / "templates"),
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
    }
    
    config_file = config_dir / "org.json"
    import json
    config_file.write_text(json.dumps(org_config, indent=2))
    
    return org_root


@pytest.fixture
def temp_repo_structure(tmp_path: Path) -> Path:
    """Create a temporary repository structure for testing.
    
    Creates:
    - .git/ (marker directory)
    - .chimera-lab/
      - config/
        - repo.json
      - meta.json
    - README.md
    
    Args:
        tmp_path: pytest tmp_path fixture
        
    Returns:
        Path to the test repository root
    """
    repo_root = tmp_path / "test.topic"
    repo_root.mkdir()
    
    # Create .git marker
    git_dir = repo_root / ".git"
    git_dir.mkdir()
    
    # Create .chimera-lab directory structure
    chimera_dir = repo_root / ".chimera-lab"
    chimera_dir.mkdir()
    
    config_dir = chimera_dir / "config"
    config_dir.mkdir()
    
    # Create repo.json
    repo_config = {
        "repo_name": "test-topic",
        "description": "Test repository",
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
    }
    
    config_file = config_dir / "repo.json"
    import json
    config_file.write_text(json.dumps(repo_config, indent=2))
    
    # Create meta.json
    meta_file = chimera_dir / "meta.json"
    meta = {
        "title": "Test Repository",
        "description": "A test repository for unit testing",
        "authors": ["test-author"],
    }
    meta_file.write_text(json.dumps(meta, indent=2))
    
    # Create README
    readme = repo_root / "README.md"
    readme.write_text("# Test Repository\n\nTest content.")
    
    return repo_root


@pytest.fixture
def mock_config_service(tmp_path: Path):
    """Create a mocked ConfigService for testing.
    
    Returns a ConfigService instance that will use temporary directories.
    
    Args:
        tmp_path: pytest tmp_path fixture
        
    Returns:
        ConfigService instance
    """
    from cmrlab.services.config_service import ConfigService
    from unittest.mock import MagicMock, patch
    
    service = ConfigService()
    
    # Patch PathResolver to return our temp paths
    with patch("cmrlab.services.config_service.PathResolver") as mock_resolver:
        mock_resolver.get_org_path.return_value = str(tmp_path / "test.org")
        mock_resolver.get_repo_path.return_value = str(tmp_path / "test.topic")
    
    return service


@pytest.fixture
def service_registry(tmp_path: Path):
    """Create a ServiceRegistry with test configuration.
    
    Args:
        tmp_path: pytest tmp_path fixture
        
    Returns:
        ServiceRegistry instance
    """
    from cmrlab.services.registry import ServiceRegistry
    
    registry = ServiceRegistry()
    
    # Reset to ensure fresh state
    registry.reset()
    
    return registry
