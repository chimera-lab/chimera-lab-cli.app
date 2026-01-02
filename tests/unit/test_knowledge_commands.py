"""Unit tests for cmrlab/commands/knowledge.py

Tests for knowledge base document management commands:
- load_knowledge_document: Loading and parsing knowledge documents
- list: Listing org and repo knowledge documents with various filters
- show: Displaying detailed document information
- install: Installing documents from org to repo
- update: Syncing documents with org defaults
"""

import shutil
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from typer.testing import CliRunner

from cmrlab.commands.knowledge import knowledge, load_knowledge_document, validate_references
from cmrlab.types.agents import DocumentStatus, Frontmatter, KnowledgeDocument
from cmrlab.utils.frontmatter import FrontmatterParseResult

runner = CliRunner()


# ============================================================================
# Tests: load_knowledge_document
# ============================================================================


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (
            """---
name: test-knowledge
version: 1.0.0

category: testing
references:
  - ref1
  - ref2
---

# Test Knowledge

## References

ref1
ref2
""",
            {
                "name": "test-knowledge",
                "version": "1.0.0",
                "category": "testing",
                "description": "Test knowledge",
                "references": 2,
            },
        ),
        (
            "# Knowledge without frontmatter\n\nContent only.",
            {
                "name": "test-knowledge",
                "version": "0.0.0",
                "category": None,
                "description": "Test knowledge",
                "references": 0,
            },
        ),
        (
            """---
invalid: yaml: syntax
---
Content
""",
            {
                "name": "test-knowledge",
                "version": "0.0.0",
                "category": None,
                "description": "Test knowledge",
                "references": 0,
            },
        ),
    ],
)
def test_load_knowledge_document_cases(tmp_path, content, expected):
    """Validate knowledge document loading across success and failure cases."""
    knowledge_file = tmp_path / "test-knowledge.md"
    knowledge_file.write_text(content)

    document = load_knowledge_document(knowledge_file)

    assert document is not None
    assert document.frontmatter.name == expected["name"]
    assert document.frontmatter.version == expected["version"]
    assert document.frontmatter.category == expected["category"]
    assert document.frontmatter.description == expected["description"]
    assert len(document.frontmatter.references) == expected["references"]


def test_load_knowledge_document_file_error():
    """Test loading document with file read error."""
    file_path = Path("/nonexistent/knowledge.md")

    # Should handle the FileNotFoundError gracefully and return None
    result = load_knowledge_document(file_path)
    assert result is None

def test_validate_references_not_found_in_content():
    """Test validation when reference not found in content."""
    doc = KnowledgeDocument(
        frontmatter=Frontmatter(
            name="test",
            version="1.0.0",
            description="Test",
            references=["ref1", "ref2"]
        ),
        content="# Test\n\n## References\n\nref1",
        file_path=Path("/test.md"),
        status=DocumentStatus.LOCAL
    )
    
    errors = validate_references(doc)
    assert any("ref2" in err and "not found" in err for err in errors)


def test_validate_references_blank_entry():
    """Test validation with blank reference entry."""
    doc = KnowledgeDocument(
        frontmatter=Frontmatter(
            name="test",
            version="1.0.0",
            description="Test",
            references=["ref1", "  ", "ref2"]
        ),
        content="# Test\n\n## References\n\nref1\nref2",
        file_path=Path("/test.md"),
        status=DocumentStatus.LOCAL
    )
    
    errors = validate_references(doc)
    assert any("cannot be blank" in err for err in errors)


# ============================================================================
# Tests: knowledge list command
# ============================================================================


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_success(mock_service_class, mock_org_knowledge, mock_repo_knowledge):
    """Test listing knowledge documents successfully."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        mock_org_knowledge if path and ".chimera-lab" in str(path) else mock_repo_knowledge
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.INSTALLED
    
    result = runner.invoke(knowledge, ["list"])
    
    assert result.exit_code == 0
    assert "Knowledge Base" in result.stdout
    assert "org-knowledge" in result.stdout or "repo-knowledge" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_verbose(mock_service_class, mock_org_knowledge):
    """Test listing knowledge with verbose output."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.return_value = mock_org_knowledge
    mock_service.get_knowledge_status.return_value = DocumentStatus.AVAILABLE
    
    result = runner.invoke(knowledge, ["list", "--verbose"])
    
    assert result.exit_code == 0
    assert "Category" in result.stdout
    assert "References" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_org_only(mock_service_class, mock_org_knowledge):
    """Test listing only organization knowledge."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        mock_org_knowledge if path and ".chimera-lab" in str(path) else {}
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.AVAILABLE
    
    result = runner.invoke(knowledge, ["list", "--org-only"])
    
    assert result.exit_code == 0
    assert "org-knowledge" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_repo_only(mock_service_class, mock_repo_knowledge):
    """Test listing only repository knowledge."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        {} if path and ".chimera-lab" in str(path) else mock_repo_knowledge
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.INSTALLED
    
    result = runner.invoke(knowledge, ["list", "--repo-only"])
    
    assert result.exit_code == 0
    assert "repo-knowledge" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_no_directories(mock_service_class):
    """Test listing when no knowledge directories found."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = None
    mock_service.repo_root = None
    
    result = runner.invoke(knowledge, ["list"])
    
    assert result.exit_code == 1
    assert "No knowledge directories found" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_list_knowledge_empty(mock_service_class):
    """Test listing when no knowledge documents found."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.return_value = {}
    
    result = runner.invoke(knowledge, ["list"])
    
    assert result.exit_code == 0
    assert "No knowledge documents found" in result.stdout


# ============================================================================
# Tests: knowledge show command
# ============================================================================


@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
@patch('cmrlab.types.agents.KnowledgeDocument.validate_structure')
@patch('cmrlab.commands.knowledge.validate_references')
def test_show_knowledge_repo_location(mock_validate_refs, mock_validate_struct, mock_service, mock_load, mock_knowledge_document):
    """Test showing knowledge document from repo location."""
    knowledge.knowledge_service = mock_service
    mock_service.repo_root = Path("/repo")
    mock_service.org_root = Path("/org")
    mock_load.return_value = mock_knowledge_document
    mock_validate_struct.return_value = []
    mock_validate_refs.return_value = []
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["show", "test-knowledge"])
    
    assert result.exit_code == 0
    assert "test-knowledge" in result.stdout
    assert "Test knowledge document" in result.stdout


@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
@patch('cmrlab.types.agents.KnowledgeDocument.validate_structure')
@patch('cmrlab.commands.knowledge.validate_references')
def test_show_knowledge_org_location(mock_validate_refs, mock_validate_struct, mock_service, mock_load, mock_knowledge_document):
    """Test showing knowledge document from org location."""
    knowledge.knowledge_service = mock_service
    mock_service.repo_root = Path("/repo")
    mock_service.org_root = Path("/org")
    mock_load.return_value = mock_knowledge_document
    mock_validate_struct.return_value = []
    mock_validate_refs.return_value = []
    
    def path_exists_side_effect(self):
        """Mock Path.exists to return True only for org path."""
        return ".chimera-lab" in str(self)
    
    with patch.object(Path, 'exists', path_exists_side_effect):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["show", "test-knowledge", "--location", "org"])
    
    assert result.exit_code == 0
    assert "test-knowledge" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_show_knowledge_not_found(mock_service):
    """Test showing non-existent knowledge document."""
    knowledge.knowledge_service = mock_service
    mock_service.repo_root = Path("/repo")
    mock_service.org_root = Path("/org")
    
    with patch.object(Path, 'exists', return_value=False):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["show", "missing"])
    
    assert result.exit_code == 1
    assert "not found" in result.stdout


@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
@patch('cmrlab.types.agents.KnowledgeDocument.validate_structure')
@patch('cmrlab.commands.knowledge.validate_references')
def test_show_knowledge_with_validation_errors(mock_validate_refs, mock_validate_struct, mock_service, mock_load, mock_knowledge_document):
    """Test showing knowledge with validation errors."""
    knowledge.knowledge_service = mock_service
    mock_service.repo_root = Path("/repo")
    mock_service.org_root = Path("/org")
    mock_load.return_value = mock_knowledge_document
    mock_validate_struct.return_value = ["Structure error"]
    mock_validate_refs.return_value = ["Reference error"]
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["show", "test-knowledge"])
    
    assert result.exit_code == 0
    assert "Structure error" in result.stdout
    assert "Reference error" in result.stdout


@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
@patch('cmrlab.types.agents.KnowledgeDocument.validate_structure')
@patch('cmrlab.commands.knowledge.validate_references')
def test_show_knowledge_with_md_extension(mock_validate_refs, mock_validate_struct, mock_service, mock_load, mock_knowledge_document):
    """Test showing knowledge with .md extension in name."""
    knowledge.knowledge_service = mock_service
    mock_service.repo_root = Path("/repo")
    mock_service.org_root = Path("/org")
    mock_load.return_value = mock_knowledge_document
    mock_validate_struct.return_value = []
    mock_validate_refs.return_value = []
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["show", "test-knowledge.md"])
    
    assert result.exit_code == 0


# ============================================================================
# Tests: knowledge install command
# ============================================================================


@patch('cmrlab.commands.knowledge.shutil.copy2')
@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_success(mock_service_class, mock_load, mock_copy, mock_knowledge_document):
    """Test installing knowledge document successfully."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_load.return_value = mock_knowledge_document
    
    def path_exists_side_effect(self):
        """Mock Path.exists - org source exists, repo target doesn't."""
        if ".chimera-lab" in str(self):
            return True
        return False
    
    with patch.object(Path, 'exists', path_exists_side_effect):
        with patch.object(Path, 'mkdir'):
            runner = CliRunner()
            result = runner.invoke(knowledge, ["install", "test-knowledge"])
    
    assert result.exit_code == 0
    assert "Installed" in result.stdout
    mock_copy.assert_called_once()


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_no_org_root(mock_service):
    """Test installing when org root not found."""
    knowledge.knowledge_service = mock_service
    mock_service.org_root = None
    
    runner = CliRunner()
    result = runner.invoke(knowledge, ["install", "test"])
    
    assert result.exit_code == 1
    assert "Organization knowledge directory not found" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_source_not_found(mock_service):
    """Test installing non-existent source document."""
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    
    def path_exists_side_effect(self):
        """Org knowledge directory exists but file is missing."""
        if str(self).endswith(".chimera-lab/knowledge"):
            return True
        if self.suffix == ".md":
            return False
        return True

    with patch.object(Path, 'exists', path_exists_side_effect):
        with patch.object(Path, 'mkdir'):
            runner = CliRunner()
            result = runner.invoke(knowledge, ["install", "missing"])
    
    assert result.exit_code == 1
    assert "not found in org defaults" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_already_exists(mock_service):
    """Test installing when document already exists."""
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    
    with patch.object(Path, 'exists', return_value=True):
        with patch.object(Path, 'mkdir'):
            runner = CliRunner()
            result = runner.invoke(knowledge, ["install", "test"])
    
    assert result.exit_code == 1
    assert "already exists" in result.stdout


@patch('cmrlab.commands.knowledge.shutil.copy2')
@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_force_with_backup(mock_service_class, mock_load, mock_copy, mock_knowledge_document):
    """Test installing with --force creates backup."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_load.return_value = mock_knowledge_document
    
    with patch.object(Path, 'exists', return_value=True):
        with patch.object(Path, 'mkdir'):
            runner = CliRunner()
            result = runner.invoke(knowledge, ["install", "test", "--force"])
    
    assert result.exit_code == 0
    assert "backup" in result.stdout.lower()
    assert mock_copy.call_count == 2  # backup + install


@patch('cmrlab.commands.knowledge.shutil.copy2')
@patch('cmrlab.commands.knowledge.load_knowledge_document')
@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_install_knowledge_force_no_backup(mock_service_class, mock_load, mock_copy, mock_knowledge_document):
    """Test installing with --force and --no-backup."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_load.return_value = mock_knowledge_document
    
    with patch.object(Path, 'exists', return_value=True):
        with patch.object(Path, 'mkdir'):
            runner = CliRunner()
            result = runner.invoke(knowledge, ["install", "test", "--force", "--no-backup"])
    
    assert result.exit_code == 0
    assert mock_copy.call_count == 1  # install only


# ============================================================================
# Tests: knowledge update command
# ============================================================================


@patch('cmrlab.commands.knowledge.shutil.copy2')
@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_single_outdated(mock_service_class, mock_copy):
    """Test updating single outdated knowledge document."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    org_doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="2.0.0", description="New"),
        content="Updated",
        file_path=Path("/org/.chimera-lab/knowledge/test.md"),
        status=DocumentStatus.AVAILABLE
    )
    repo_doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="1.0.0", description="Old"),
        content="Old",
        file_path=Path("/repo/.github/knowledge/test.md"),
        status=DocumentStatus.OUTDATED
    )
    
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        {"test": org_doc} if ".chimera-lab" in str(path) else {"test": repo_doc}
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.OUTDATED
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "test", "--no-backup"])
    
    assert result.exit_code == 0
    assert "Updated" in result.stdout
    mock_copy.assert_called_once()


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_up_to_date(mock_service):
    """Test updating when document is already up to date."""
    knowledge.knowledge_service = mock_service
    doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="1.0.0", description="Test"),
        content="Content",
        file_path=Path("/test.md"),
        status=DocumentStatus.INSTALLED
    )
    
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.return_value = {"test": doc}
    mock_service.get_knowledge_status.return_value = DocumentStatus.INSTALLED
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "test"])
    
    assert result.exit_code == 0
    assert "up to date" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_customized_without_force(mock_service):
    """Test updating customized document without --force."""
    knowledge.knowledge_service = mock_service
    doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="1.0.0", description="Test"),
        content="Custom",
        file_path=Path("/test.md"),
        status=DocumentStatus.CUSTOMIZED
    )
    
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.return_value = {"test": doc}
    mock_service.get_knowledge_status.return_value = DocumentStatus.CUSTOMIZED
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "test"])
    
    assert result.exit_code == 0
    assert "Skipped" in result.stdout or "local changes" in result.stdout


@patch('cmrlab.commands.knowledge.shutil.copy2')
@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_all_outdated(mock_service_class, mock_copy):
    """Test updating all outdated documents."""
    mock_service = mock_service_class.return_value
    knowledge.knowledge_service = mock_service
    org_docs = {
        "doc1": KnowledgeDocument(
            frontmatter=Frontmatter(name="doc1", version="2.0.0", description="New"),
            content="Updated",
            file_path=Path("/org/.chimera-lab/knowledge/doc1.md"),
            status=DocumentStatus.AVAILABLE
        ),
        "doc2": KnowledgeDocument(
            frontmatter=Frontmatter(name="doc2", version="2.0.0", description="New"),
            content="Updated",
            file_path=Path("/org/.chimera-lab/knowledge/doc2.md"),
            status=DocumentStatus.AVAILABLE
        )
    }
    repo_docs = {
        "doc1": KnowledgeDocument(
            frontmatter=Frontmatter(name="doc1", version="1.0.0", description="Old"),
            content="Old",
            file_path=Path("/repo/.github/knowledge/doc1.md"),
            status=DocumentStatus.OUTDATED
        ),
        "doc2": KnowledgeDocument(
            frontmatter=Frontmatter(name="doc2", version="1.0.0", description="Old"),
            content="Old",
            file_path=Path("/repo/.github/knowledge/doc2.md"),
            status=DocumentStatus.OUTDATED
        )
    }
    
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        org_docs if ".chimera-lab" in str(path) else repo_docs
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.OUTDATED
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "--no-backup"])
    
    assert result.exit_code == 0
    assert "Updated: 2" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_dry_run(mock_service):
    """Test update with --dry-run flag."""
    knowledge.knowledge_service = mock_service
    org_doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="2.0.0", description="New"),
        content="Updated",
        file_path=Path("/org/.chimera-lab/knowledge/test.md"),
        status=DocumentStatus.AVAILABLE
    )
    repo_doc = KnowledgeDocument(
        frontmatter=Frontmatter(name="test", version="1.0.0", description="Old"),
        content="Old",
        file_path=Path("/repo/.github/knowledge/test.md"),
        status=DocumentStatus.OUTDATED
    )
    
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.side_effect = lambda path: (
        {"test": org_doc} if ".chimera-lab" in str(path) else {"test": repo_doc}
    )
    mock_service.get_knowledge_status.return_value = DocumentStatus.OUTDATED
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "--dry-run"])
    
    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert "no changes made" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_no_repo_dir(mock_service):
    """Test update when repo knowledge directory doesn't exist."""
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = None
    
    def path_exists_side_effect(self):
        if str(self).endswith(".chimera-lab/knowledge"):
            return True
        return False

    with patch.object(Path, 'exists', path_exists_side_effect):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update"])
    
    assert result.exit_code == 1
    assert "No repository knowledge directory" in result.stdout


@patch('cmrlab.commands.knowledge.KnowledgeService')
def test_update_knowledge_document_not_in_repo(mock_service):
    """Test updating document that's not in repo."""
    knowledge.knowledge_service = mock_service
    mock_service.org_root = Path("/org")
    mock_service.repo_root = Path("/repo")
    mock_service.discover_knowledge.return_value = {}
    
    with patch.object(Path, 'exists', return_value=True):
        runner = CliRunner()
        result = runner.invoke(knowledge, ["update", "missing"])

    assert result.exit_code == 0
    assert "No knowledge documents installed" in result.stdout
