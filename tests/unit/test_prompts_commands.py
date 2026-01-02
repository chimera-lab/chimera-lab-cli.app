"""Unit tests for prompts commands.

Tests cmrlab/commands/prompts.py:
- list - List available and installed prompts
- show - Display prompt details
- install - Install prompt from org defaults
- update - Update installed prompts
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from cmrlab.commands.prompts import app, load_prompt_document
from cmrlab.types.agents import DocumentStatus, Frontmatter, PromptDocument
# ============================================================================
# Test load_prompt_document
# ============================================================================


@pytest.mark.parametrize(
    ("content", "expected_name", "expected_description"),
    [
        (
            """---
name: test-prompt
version: 1.0.0
description: Test prompt
---

# Test Prompt

Prompt content here.
""",
            "test-prompt",
            "Test prompt",
        ),
        ("# Prompt without frontmatter\n\nContent only.", None, None),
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
def test_load_prompt_document_cases(tmp_path, content, expected_name, expected_description):
    """Verify prompt document loading across success and failure cases."""
    prompt_file = tmp_path / "test-prompt.md"
    prompt_file.write_text(content)

    prompt = load_prompt_document(prompt_file)

    if expected_name:
        assert prompt is not None
        assert prompt.frontmatter.name == expected_name
        assert prompt.frontmatter.description == expected_description
    else:
        assert prompt is None


def test_load_prompt_document_file_not_found():
    """Test loading non-existent prompt file."""
    prompt = load_prompt_document(Path("/nonexistent/prompt.md"))

    assert prompt is None


# ============================================================================
# Test list command
# ============================================================================

@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
def test_list_prompts_success(mock_discover, mock_repo_dir, mock_org_dir, mock_org_prompts, runner):
    """Test listing prompts successfully."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.return_value = mock_org_prompts
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 0
    assert "test-prompt" in result.stdout
    assert "another-prompt" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
def test_list_prompts_no_directories(mock_repo_dir, mock_org_dir, runner):
    """Test listing prompts when no directories exist."""
    mock_org_dir.return_value = None
    mock_repo_dir.return_value = None
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 1
    assert "No prompt directories found" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
def test_list_prompts_verbose(mock_discover, mock_repo_dir, mock_org_dir, mock_org_prompts, runner):
    """Test listing prompts with verbose flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.return_value = mock_org_prompts
    
    result = runner.invoke(app, ["list", "--verbose"])
    
    assert result.exit_code == 0
    assert "Description" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
def test_list_prompts_org_only(mock_discover, mock_repo_dir, mock_org_dir, mock_org_prompts, runner):
    """Test listing only organization prompts."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [mock_org_prompts, {}]
    
    result = runner.invoke(app, ["list", "--org-only"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
def test_list_prompts_repo_only(mock_discover, mock_repo_dir, mock_org_dir, mock_repo_prompts, runner):
    """Test listing only repository prompts."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [{}, mock_repo_prompts]
    
    result = runner.invoke(app, ["list", "--repo-only"])
    
    assert result.exit_code == 0


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
def test_list_prompts_empty(mock_discover, mock_repo_dir, mock_org_dir, runner):
    """Test listing prompts when none exist."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.return_value = {}
    
    result = runner.invoke(app, ["list"])
    
    assert result.exit_code == 0
    assert "No prompts found" in result.stdout


# ============================================================================
# Test show command
# ============================================================================

@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.load_prompt_document')
@patch('pathlib.Path.exists')
def test_show_prompt_success(mock_exists, mock_load, mock_repo_dir, mock_prompt_document, runner):
    """Test showing prompt details successfully."""
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_load.return_value = mock_prompt_document
    mock_exists.return_value = True
    
    result = runner.invoke(app, ["show", "test-prompt"])
    
    assert result.exit_code == 0
    assert "test-prompt" in result.stdout
    assert "1.0.0" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('pathlib.Path.exists')
def test_show_prompt_not_found(mock_exists, mock_org_dir, mock_repo_dir, runner):
    """Test showing non-existent prompt."""
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_exists.return_value = False
    
    result = runner.invoke(app, ["show", "nonexistent"])
    
    assert result.exit_code == 1
    assert "not found" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.load_prompt_document')
@patch('pathlib.Path.exists')
def test_show_prompt_from_org(mock_exists, mock_load, mock_org_dir, mock_prompt_document, runner):
    """Test showing prompt from organization location."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_load.return_value = mock_prompt_document
    mock_exists.return_value = True
    
    result = runner.invoke(app, ["show", "test-prompt", "--location", "org"])
    
    assert result.exit_code == 0


# ============================================================================
# Test install command
# ============================================================================

@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
def test_install_prompt_no_org_directory(mock_org_dir, runner):
    """Test installing prompt when org directory doesn't exist."""
    mock_org_dir.return_value = None
    
    result = runner.invoke(app, ["install", "test-prompt"])
    
    assert result.exit_code == 1
    assert "Organization prompts directory not found" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('pathlib.Path.exists')
def test_install_prompt_source_not_found(mock_exists, mock_repo_dir, mock_org_dir, runner):
    """Test installing non-existent prompt."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_exists.return_value = False
    
    result = runner.invoke(app, ["install", "nonexistent"])
    
    assert result.exit_code == 1
    assert "not found in org defaults" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('pathlib.Path.exists')
def test_install_prompt_already_exists(mock_exists, mock_repo_dir, mock_org_dir, runner):
    """Test installing prompt that already exists without force flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_exists.return_value = True  # Both source and target exist
    
    result = runner.invoke(app, ["install", "test-prompt"])
    
    assert result.exit_code == 1
    assert "already exists" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.load_prompt_document')
@patch('shutil.copy2')
@patch('pathlib.Path.exists')
def test_install_prompt_with_force(mock_exists, mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_prompt_document, runner):
    """Test installing prompt with force flag to overwrite existing."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_load.return_value = mock_prompt_document
    mock_exists.return_value = True  # Both exist
    
    result = runner.invoke(app, ["install", "test-prompt", "--force"])
    
    assert result.exit_code == 0
    mock_copy.assert_called()


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.load_prompt_document')
@patch('shutil.copy2')
@patch('pathlib.Path.exists')
def test_install_prompt_creates_backup(mock_exists, mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_prompt_document, runner):
    """Test installing prompt creates backup when overwriting."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_load.return_value = mock_prompt_document
    mock_exists.return_value = True  # Both exist
    
    result = runner.invoke(app, ["install", "test-prompt", "--force"])
    
    assert result.exit_code == 0
    assert "backup" in result.stdout.lower()


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.load_prompt_document')
@patch('shutil.copy2')
@patch('pathlib.Path.exists')
def test_install_prompt_no_backup(mock_exists, mock_copy, mock_load, mock_repo_dir, mock_org_dir, mock_prompt_document, runner):
    """Test installing prompt without creating backup."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_load.return_value = mock_prompt_document
    mock_exists.return_value = True
    
    result = runner.invoke(app, ["install", "test-prompt", "--force", "--no-backup"])
    
    assert result.exit_code == 0
    # Backup message should not appear
    assert "Created backup" not in result.stdout


# ============================================================================
# Test update command
# ============================================================================

@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
@patch('cmrlab.commands.prompts.prompt_manager.get_document_status')
@patch('shutil.copy2')
def test_update_single_prompt(mock_copy, mock_status, mock_discover, mock_repo_dir, mock_org_dir, 
                              mock_org_prompts, mock_repo_prompts, runner):
    """Test updating single prompt."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [mock_org_prompts, mock_repo_prompts]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update", "test-prompt"])
    
    assert result.exit_code == 0
    assert "Updated" in result.stdout
    mock_copy.assert_called()


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
@patch('cmrlab.commands.prompts.prompt_manager.get_document_status')
def test_update_prompt_already_current(mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                                       mock_org_prompts, mock_repo_prompts, runner):
    """Test updating prompt that is already current."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [mock_org_prompts, mock_repo_prompts]
    mock_status.return_value = DocumentStatus.INSTALLED
    
    result = runner.invoke(app, ["update", "test-prompt"])
    
    assert result.exit_code == 0
    assert "up to date" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
@patch('cmrlab.commands.prompts.prompt_manager.get_document_status')
@patch('shutil.copy2')
def test_update_all_prompts(mock_copy, mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                            mock_org_prompts, mock_repo_prompts, runner):
    """Test updating all outdated prompts."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [mock_org_prompts, mock_repo_prompts]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 0
    assert "Update Summary" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
@patch('cmrlab.commands.prompts.prompt_manager.discover_documents')
@patch('cmrlab.commands.prompts.prompt_manager.get_document_status')
def test_update_dry_run(mock_status, mock_discover, mock_repo_dir, mock_org_dir,
                       mock_org_prompts, mock_repo_prompts, runner):
    """Test update with dry-run flag."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = Path("/repo/.github/prompts")
    mock_discover.side_effect = [mock_org_prompts, mock_repo_prompts]
    mock_status.return_value = DocumentStatus.OUTDATED
    
    result = runner.invoke(app, ["update", "--dry-run"])
    
    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert "no changes made" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
def test_update_no_org_directory(mock_org_dir, runner):
    """Test update when org directory doesn't exist."""
    mock_org_dir.return_value = None
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 1
    assert "Organization prompts directory not found" in result.stdout


@patch('cmrlab.commands.prompts.prompt_manager.get_org_dir')
@patch('cmrlab.commands.prompts.prompt_manager.get_repo_dir')
def test_update_no_repo_directory(mock_repo_dir, mock_org_dir, runner):
    """Test update when repo directory doesn't exist."""
    mock_org_dir.return_value = Path("/org/.chimera-lab/prompts")
    mock_repo_dir.return_value = None
    
    result = runner.invoke(app, ["update"])
    
    assert result.exit_code == 1
    assert "No repository prompts directory found" in result.stdout
