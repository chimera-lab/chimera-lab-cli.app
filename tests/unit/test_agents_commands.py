"""Unit tests for agents commands.

Tests cmrlab/commands/agents.py:
- list - List available and installed agents
- show - Display agent details
- install - Install agent from org defaults
- update - Update installed agents
- validate - Validate agent structure
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from typer.testing import CliRunner

from cmrlab.commands.agents import app, load_agent_document
from cmrlab.types.agents import AgentDocument, DocumentStatus, Frontmatter

runner = CliRunner()


# ============================================================================
# Test load_agent_document
# ============================================================================


@pytest.mark.parametrize(
    ("content", "expected_name", "expected_description"),
    [
        (
            """---
name: test-agent
version: 1.0.0
description: Test agent
---

# Test Agent

Agent content here.
""",
            "test-agent",
            "Test agent",
        ),
        ("# Agent without frontmatter\n\nContent only.", None, None),
        ("""---
invalid yaml: [unclosed
---

Content
""",
         None,
         None,
        ),
    ],
)
def test_load_agent_document_cases(tmp_path, content, expected_name, expected_description):
    """Verify agent document loading success and failure scenarios."""
    agent_file = tmp_path / "agent.md"
    agent_file.write_text(content)

    agent = load_agent_document(agent_file)

    if expected_name:
        assert agent is not None
        assert agent.frontmatter.name == expected_name
        assert agent.frontmatter.description == expected_description
    else:
        assert agent is None


def test_load_agent_document_file_not_found():
    """Test loading non-existent agent file."""
    agent = load_agent_document(Path("/nonexistent/agent.md"))

    assert agent is None


# ============================================================================
# Test list command
# ============================================================================

@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
def test_list_agents_success(mock_discover, mock_repo_dir, mock_org_dir, mock_org_agents):
    """Test listing agents successfully."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 0
    assert "test-agent" in result.stdout
    assert "another-agent" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
def test_list_agents_no_directories(mock_repo_dir, mock_org_dir):
    """Test listing agents when no directories exist."""
    mock_org_dir.return_value = None
    mock_repo_dir.return_value = None
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 1
    assert "No agent directories found" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
def test_list_agents_verbose(mock_discover, mock_repo_dir, mock_org_dir, mock_org_agents):
    """Test listing agents with verbose flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["list", "--verbose"])
    
    assert result.exit_code == 0
    assert "Description" in result.stdout
    assert "Role" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
def test_list_agents_org_only(mock_discover, mock_repo_dir, mock_org_dir, mock_org_agents):
    """Test listing only organization agents."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [mock_org_agents, {}]
    
    result = runner.invoke(app, ["list", "--org-only"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
def test_list_agents_repo_only(mock_discover, mock_repo_dir, mock_org_dir, mock_repo_agents):
    """Test listing only repository agents."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [{}, mock_repo_agents]
    
    result = runner.invoke(app, ["list", "--repo-only"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
def test_list_agents_empty(mock_discover, mock_repo_dir, mock_org_dir):
    """Test listing agents when none exist."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.return_value = {}
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 0
    assert "No agents found" in result.stdout


# ============================================================================
# Test show command
# ============================================================================

@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
def test_show_agent_success(mock_load, mock_repo_dir, mock_agent_document):
    """Test showing agent details successfully."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_load.return_value = mock_agent_document
    
    with patch('pathlib.Path.exists', return_value=True):
        result = runner.invoke(app, ["show", "test-agent"])
    
    assert result.exit_code == 0
    assert "test-agent" in result.stdout
    assert "1.0.0" in result.stdout
    assert "Test agent for unit testing" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
def test_show_agent_not_found(mock_org_dir, mock_repo_dir):
    """Test showing non-existent agent."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    
    with patch('pathlib.Path.exists', return_value=False):
        result = runner.invoke(app, ["show", "nonexistent"])
    
    assert result.exit_code == 1
    assert "not found" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.load_agent_document')
def test_show_agent_from_org(mock_load, mock_org_dir, mock_agent_document):
    """Test showing agent from organization location."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_load.return_value = mock_agent_document
    
    with patch('pathlib.Path.exists', return_value=True):
        result = runner.invoke(app, ["show", "test-agent", "--location", "org"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
def test_show_agent_with_validation_errors(mock_load, mock_repo_dir):
    """Test showing agent with validation errors."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    
    # Create a mock agent that will return validation errors
    mock_agent = Mock()
    mock_agent.frontmatter.name = "test-agent"
    mock_agent.frontmatter.version = "1.0.0"
    mock_agent.frontmatter.description = "Test agent"
    mock_agent.frontmatter.role = "Testing"
    mock_agent.frontmatter.mode = None
    mock_agent.frontmatter.tags = []
    mock_agent.frontmatter.dependencies = []
    mock_agent.frontmatter.author = None
    mock_agent.content = "Test content"
    mock_agent.validate_structure.return_value = ["Error: Missing required field"]
    
    mock_load.return_value = mock_agent
    
    with patch('pathlib.Path.exists', return_value=True):
        result = runner.invoke(app, ["show", "test-agent"])
    
    assert result.exit_code == 0
    assert "Validation issues found" in result.stdout


# ============================================================================
# Test install command
# ============================================================================

@pytest.mark.skip(reason="Needs investigation - Path.exists mocking issue")
@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
@patch('shutil.copy2')
@patch('pathlib.Path.exists')
def test_install_agent_success(mock_exists, mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_agent_document):
    """Test installing agent successfully."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_load.return_value = mock_agent_document
    mock_exists.side_effect = [True, False]  # source exists, target doesn't
    
    result = runner.invoke(app, ["install", "test-agent"])
    
    assert result.exit_code == 0
    assert "Installed agent" in result.stdout
    mock_copy.assert_called_once()


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
def test_install_agent_no_org_directory(mock_org_dir):
    """Test installing agent when org directory doesn't exist."""
    mock_org_dir.return_value = None
    
    result = runner.invoke(app, ["install", "test-agent"])
    
    assert result.exit_code == 1
    assert "Organization agents directory not found" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
def test_install_agent_source_not_found(mock_repo_dir, mock_org_dir):
    """Test installing non-existent agent."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    
    with patch('pathlib.Path.exists', return_value=False):
        result = runner.invoke(app, ["install", "nonexistent"])
    
    assert result.exit_code == 1
    assert "not found in org defaults" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
def test_install_agent_already_exists(mock_repo_dir, mock_org_dir):
    """Test installing agent that already exists without force flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    
    with patch('pathlib.Path.exists', return_value=True):  # Both source and target exist
        result = runner.invoke(app, ["install", "test-agent"])
    
    assert result.exit_code == 1
    assert "already exists" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
@patch('shutil.copy2')
def test_install_agent_with_force(mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_agent_document):
    """Test installing agent with force flag to overwrite existing."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_load.return_value = mock_agent_document
    
    with patch('pathlib.Path.exists', return_value=True):  # Both exist
        result = runner.invoke(app, ["install", "test-agent", "--force"])
    
    assert result.exit_code == 0
    mock_copy.assert_called()


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
@patch('shutil.copy2')
def test_install_agent_creates_backup(mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_agent_document):
    """Test installing agent creates backup when overwriting."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_load.return_value = mock_agent_document
    
    with patch('pathlib.Path.exists', return_value=True):  # Both exist
        result = runner.invoke(app, ["install", "test-agent", "--force"])
    
    assert result.exit_code == 0
    assert "backup" in result.stdout.lower()


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.load_agent_document')
@patch('shutil.copy2')
def test_install_agent_no_backup(mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_agent_document):
    """Test installing agent without creating backup."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_load.return_value = mock_agent_document
    
    with patch('pathlib.Path.exists', return_value=True):
        result = runner.invoke(app, ["install", "test-agent", "--force", "--no-backup"])
    
    assert result.exit_code == 0
    # Backup message should not appear
    assert "Created backup" not in result.stdout


# ============================================================================
# Test update command
# ============================================================================

@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_document_status')
@patch('shutil.copy2')
def test_update_single_agent(mock_copy, mock_status, mock_discover, mock_repo_dir, mock_org_dir, 
                             mock_org_agents, mock_repo_agents):
    """Test updating single agent."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [mock_org_agents, mock_repo_agents]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update", "test-agent"])
    
    assert result.exit_code == 0
    assert "Updated" in result.stdout
    mock_copy.assert_called()


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_document_status')
def test_update_agent_already_current(mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                                      mock_org_agents, mock_repo_agents):
    """Test updating agent that is already current."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [mock_org_agents, mock_repo_agents]
    mock_status.return_value = DocumentStatus.INSTALLED
    
    result = runner.invoke(app, ["update", "test-agent"])
    
    assert result.exit_code == 0
    assert "up to date" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_document_status')
@patch('shutil.copy2')
def test_update_all_agents(mock_copy, mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                           mock_org_agents, mock_repo_agents):
    """Test updating all outdated agents."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [mock_org_agents, mock_repo_agents]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 0
    assert "Update Summary" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_document_status')
def test_update_dry_run(mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                       mock_org_agents, mock_repo_agents):
    """Test update with dry-run flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_discover.side_effect = [mock_org_agents, mock_repo_agents]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update", "--dry-run"])
    
    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert "no changes made" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
def test_update_no_org_directory(mock_org_dir):
    """Test update when org directory doesn't exist."""
    mock_org_dir.return_value = None
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 1
    assert "Organization agents directory not found" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
def test_update_no_repo_directory(mock_repo_dir, mock_org_dir):
    """Test update when repo directory doesn't exist."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_repo_dir.return_value = None
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 1
    assert "No repository agents directory found" in result.stdout


# ============================================================================
# Test validate command
# ============================================================================

@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.types.agents.AgentDocument.validate_structure')
def test_validate_all_agents_success(mock_validate, mock_repo_dir, mock_discover, mock_org_agents):
    """Test validating all agents successfully."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_validate.return_value = []  # No validation errors
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["validate"])
    
    assert result.exit_code == 0
    assert "Validation Summary" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.types.agents.AgentDocument.validate_structure')
def test_validate_agents_with_errors(mock_validate, mock_repo_dir, mock_discover, mock_org_agents):
    """Test validating agents with errors."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_validate.return_value = ["Error: Invalid structure"]  # Validation errors
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["validate"])
    
    assert result.exit_code == 0
    assert "Errors:" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.types.agents.AgentDocument.validate_structure')
def test_validate_agents_strict_mode(mock_validate, mock_repo_dir, mock_discover, mock_org_agents):
    """Test validating agents in strict mode fails on errors."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_validate.return_value = ["Error: Invalid structure"]  # Validation errors
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["validate", "--strict"])
    
    assert result.exit_code == 1


@patch('pathlib.Path.exists')
@patch('cmrlab.commands.agents.load_agent_document')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('cmrlab.types.agents.AgentDocument.validate_structure')
def test_validate_single_agent(mock_validate, mock_repo_dir, mock_load, mock_exists, mock_agent_document):
    """Test validating single agent."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_validate.return_value = []  # No validation errors
    mock_load.return_value = mock_agent_document
    mock_exists.return_value = True
    
    result = runner.invoke(app, ["validate", "test-agent"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
@patch('pathlib.Path.exists')
def test_validate_agent_not_found(mock_exists, mock_repo_dir, mock_org_dir):
    """Test validating non-existent agent."""
    mock_repo_dir.return_value = Path("/repo/.github/agents")
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_exists.return_value = False
    
    result = runner.invoke(app, ["validate", "nonexistent"])
    
    assert result.exit_code == 1
    assert "not found" in result.stdout


@patch('cmrlab.commands.agents.agent_manager.discover_documents')
@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.types.agents.AgentDocument.validate_structure')
def test_validate_org_location(mock_validate, mock_org_dir, mock_discover, mock_org_agents):
    """Test validating agents from org location only."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/agents")
    mock_validate.return_value = []  # No validation errors
    mock_discover.return_value = mock_org_agents
    
    result = runner.invoke(app, ["validate", "--location", "org"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.agents.agent_manager.get_org_dir')
@patch('cmrlab.commands.agents.agent_manager.get_repo_dir')
def test_validate_no_directories(mock_repo_dir, mock_org_dir):
    """Test validate when no directories exist."""
    mock_org_dir.return_value = None
    mock_repo_dir.return_value = None
    
    result = runner.invoke(app, ["validate"])
    
    assert result.exit_code == 1
    assert "No agent directories found" in result.stdout

# ============================================================================
# Test frontmatter validation
# ============================================================================


def test_load_agent_with_required_fields_only(tmp_path):
    """Test loading agent with only required frontmatter fields (name, description)."""
    content = """---
name: minimal-agent
description: Agent with minimal frontmatter
---

# Minimal Agent

Content here.
"""
    agent_file = tmp_path / "minimal.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is not None
    assert agent.frontmatter.name == "minimal-agent"
    assert agent.frontmatter.description == "Agent with minimal frontmatter"
    assert agent.frontmatter.version is None  # Optional field


def test_load_agent_with_version(tmp_path):
    """Test loading agent with version field."""
    content = """---
name: versioned-agent
description: Agent with version
version: 1.2.3
---

# Versioned Agent

Content here.
"""
    agent_file = tmp_path / "versioned.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is not None
    assert agent.frontmatter.version == "1.2.3"


def test_load_agent_without_name(tmp_path):
    """Test loading agent missing required 'name' field."""
    content = """---
description: Agent without name
---

# Agent

Content here.
"""
    agent_file = tmp_path / "no-name.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is None  # Should fail validation


def test_load_agent_without_description(tmp_path):
    """Test loading agent missing required 'description' field."""
    content = """---
name: no-desc-agent
---

# Agent

Content here.
"""
    agent_file = tmp_path / "no-desc.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is None  # Should fail validation


def test_load_agent_with_invalid_version_format(tmp_path):
    """Test loading agent with invalid version format."""
    content = """---
name: bad-version-agent
description: Agent with bad version
version: v1.0
---

# Agent

Content here.
"""
    agent_file = tmp_path / "bad-version.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is None  # Should fail version pattern validation


def test_load_agent_with_valid_version_formats(tmp_path):
    """Test loading agent with various valid version formats."""
    valid_versions = ["1.0.0", "0.1.0", "10.20.30"]
    
    for version in valid_versions:
        content = f"""---
name: test-agent
description: Test agent
version: {version}
---

# Agent

Content here.
"""
        agent_file = tmp_path / f"agent-{version}.md"
        agent_file.write_text(content)
        
        agent = load_agent_document(agent_file)
        
        assert agent is not None
        assert agent.frontmatter.version == version


def test_load_agent_with_old_format(tmp_path):
    """Test that old format (without YAML frontmatter) fails gracefully."""
    content = """______________________________________________________________________

## name: old-format-agent description: Agent in old format

# Old Format Agent

Content here.
"""
    agent_file = tmp_path / "old-format.agent.md"
    agent_file.write_text(content)
    
    agent = load_agent_document(agent_file)
    
    assert agent is None  # Should not load old format
