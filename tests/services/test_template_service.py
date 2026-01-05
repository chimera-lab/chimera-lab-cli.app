"""Unit tests for TemplateService."""

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from cmrlab.services.template_service import TemplateService
from cmrlab.types import TemplateFile, TemplateManifest, TemplateVariable


class TestLoadManifest:
    """Test manifest loading functionality."""

    @pytest.fixture
    def service(self) -> TemplateService:
        """Create service instance."""
        return TemplateService()

    def test_load_json_manifest(self, service: TemplateService, tmp_path: Path):
        """Test loading JSON manifest."""
        manifest_data = {
            "name": "test-template",
            "version": "1.0.0",
            "variables": [
                {"name": "project_name", "default": "my-project", "required": True}
            ],
            "files": [
                {"source": "README.md", "target": "README.md", "mode": "render"}
            ]
        }
        
        manifest_file = tmp_path / "manifest.json"
        manifest_file.write_text(json.dumps(manifest_data))
        
        result = service.load_manifest(manifest_file)
        
        assert result.name == "test-template"
        assert result.version == "1.0.0"
        assert len(result.variables) == 1
        assert result.variables[0].name == "project_name"
        assert len(result.files) == 1
        assert result.files[0].source == "README.md"

    def test_load_manifest_with_yaml(self, service: TemplateService, tmp_path: Path):
        """Test loading YAML manifest (if PyYAML available)."""
        pytest.importorskip("yaml")
        
        manifest_content = """
        name: yaml-template
        version: 2.0.0
        variables:
          - name: author
            default: Anonymous
        files:
          - source: config.yml
            target: config.yml
            mode: copy
        """
        
        manifest_file = tmp_path / "manifest.yaml"
        manifest_file.write_text(manifest_content)
        
        result = service.load_manifest(manifest_file)
        
        assert result.name == "yaml-template"
        assert result.version == "2.0.0"

    def test_load_manifest_missing_file(self, service: TemplateService, tmp_path: Path):
        """Test error when manifest file doesn't exist."""
        non_existent = tmp_path / "missing.json"
        
        with pytest.raises(ValueError, match="Failed to load manifest"):
            service.load_manifest(non_existent)

    def test_load_manifest_invalid_json(self, service: TemplateService, tmp_path: Path):
        """Test error when JSON is malformed."""
        manifest_file = tmp_path / "invalid.json"
        manifest_file.write_text("{invalid json")
        
        with pytest.raises(ValueError, match="Failed to load manifest"):
            service.load_manifest(manifest_file)


class TestResolveManifest:
    """Test manifest inheritance resolution."""

    @pytest.fixture
    def service(self) -> TemplateService:
        """Create service instance."""
        return TemplateService()

    def test_resolve_manifest_no_extends(self, service: TemplateService, tmp_path: Path):
        """Test resolving manifest without inheritance."""
        manifest_data = {
            "name": "simple-template",
            "version": "1.0.0",
            "variables": [],
            "files": []
        }
        
        manifest_file = tmp_path / "manifest.json"
        manifest_file.write_text(json.dumps(manifest_data))
        
        result = service.resolve_manifest(manifest_file)
        
        assert result.name == "simple-template"
        assert result.extends is None

    def test_resolve_manifest_with_extends(self, service: TemplateService, tmp_path: Path):
        """Test resolving manifest with parent inheritance."""
        # Parent manifest
        parent_data = {
            "name": "parent-template",
            "version": "1.0.0",
            "variables": [
                {"name": "parent_var", "default": "parent_value"}
            ],
            "files": [
                {"source": "parent.txt", "target": "parent.txt"}
            ]
        }
        parent_file = tmp_path / "parent.json"
        parent_file.write_text(json.dumps(parent_data))
        
        # Child manifest
        child_data = {
            "name": "child-template",
            "version": "2.0.0",
            "extends": "parent.json",
            "variables": [
                {"name": "child_var", "default": "child_value"}
            ],
            "files": [
                {"source": "child.txt", "target": "child.txt"}
            ]
        }
        child_file = tmp_path / "child.json"
        child_file.write_text(json.dumps(child_data))
        
        result = service.resolve_manifest(child_file)
        
        # Child should override name/version, merge variables/files
        assert result.name == "child-template"
        assert result.version == "2.0.0"
        assert len(result.variables) == 2  # parent + child
        assert len(result.files) == 2  # parent + child


class TestDiscover:
    """Test template discovery functionality."""

    @pytest.fixture
    def service(self) -> TemplateService:
        """Create service instance."""
        return TemplateService()

    def test_discover_local_template(self, service: TemplateService, tmp_path: Path):
        """Test discovering local .github/.template."""
        # Create local template structure
        local_template = tmp_path / ".github" / ".template"
        local_template.mkdir(parents=True)
        manifest = local_template / "manifest.json"
        manifest.write_text('{"name": "local"}')
        
        with patch("cmrlab.services.template_service.Walker.get_repo_path", return_value=str(tmp_path)):
            root, manifest_path = service.discover()
        
        assert root == local_template
        assert manifest_path == manifest

    def test_discover_no_template(self, service: TemplateService, tmp_path: Path):
        """Test when no template is found."""
        with patch("cmrlab.services.template_service.Walker.get_repo_path", return_value=str(tmp_path)):
            with patch("cmrlab.services.template_service.Walker.get_org_path", return_value=None):
                root, manifest_path = service.discover()
        
        assert root is None
        assert manifest_path is None


class TestApply:
    """Test template application functionality."""

    @pytest.fixture
    def service(self) -> TemplateService:
        """Create service instance."""
        return TemplateService()

    @pytest.fixture
    def simple_manifest(self) -> TemplateManifest:
        """Create a simple manifest for testing."""
        return TemplateManifest(
            name="test",
            version="1.0",
            variables=[
                TemplateVariable(name="project_name", default="my-project", required=True)
            ],
            files=[
                TemplateFile(source="template.txt", target="output.txt", mode="render")
            ]
        )

    def test_apply_render_mode_dry_run(
        self, service: TemplateService, simple_manifest: TemplateManifest, tmp_path: Path
    ):
        """Test applying template in render mode (dry-run)."""
        # Create source file
        template_root = tmp_path / "template"
        template_root.mkdir()
        source_file = template_root / "template.txt"
        source_file.write_text("Project: {{project_name}}")
        
        dest_root = tmp_path / "dest"
        
        result = service.apply(
            manifest=simple_manifest,
            template_root=template_root,
            dest_root=dest_root,
            overrides={"project_name": "test-project"},
            dry_run=True
        )
        
        assert result.total_errors == 0
        assert result.total_infos == 1
        # File should not be created in dry-run
        assert not (dest_root / "output.txt").exists()

    def test_apply_render_mode_with_substitution(
        self, service: TemplateService, simple_manifest: TemplateManifest, tmp_path: Path
    ):
        """Test applying template with variable substitution."""
        # Create source file
        template_root = tmp_path / "template"
        template_root.mkdir()
        source_file = template_root / "template.txt"
        source_file.write_text("Project: {{project_name}}\nVersion: 1.0")
        
        dest_root = tmp_path / "dest"
        
        result = service.apply(
            manifest=simple_manifest,
            template_root=template_root,
            dest_root=dest_root,
            overrides={"project_name": "awesome-project"},
            dry_run=False
        )
        
        assert result.total_errors == 0
        assert result.total_infos == 1
        
        # Check rendered output
        output_file = dest_root / "output.txt"
        assert output_file.exists()
        content = output_file.read_text()
        assert "Project: awesome-project" in content
        assert "{{project_name}}" not in content

    def test_apply_copy_mode(self, service: TemplateService, tmp_path: Path):
        """Test applying template in copy mode (binary)."""
        manifest = TemplateManifest(
            name="copy-test",
            version="1.0",
            variables=[],
            files=[
                TemplateFile(source="image.bin", target="output.bin", mode="copy")
            ]
        )
        
        # Create binary source file
        template_root = tmp_path / "template"
        template_root.mkdir()
        source_file = template_root / "image.bin"
        source_file.write_bytes(b"\x00\x01\x02\x03\xFF")
        
        dest_root = tmp_path / "dest"
        
        result = service.apply(
            manifest=manifest,
            template_root=template_root,
            dest_root=dest_root,
            dry_run=False
        )
        
        assert result.total_errors == 0
        
        # Verify binary copy
        output_file = dest_root / "output.bin"
        assert output_file.exists()
        assert output_file.read_bytes() == b"\x00\x01\x02\x03\xFF"

    def test_apply_missing_required_variable(
        self, service: TemplateService, tmp_path: Path
    ):
        """Test error when required variable is missing."""
        # Create manifest with required variable WITHOUT default
        manifest = TemplateManifest(
            name="test",
            version="1.0",
            variables=[
                TemplateVariable(name="required_var", required=True)  # No default!
            ],
            files=[
                TemplateFile(source="template.txt", target="output.txt", mode="render")
            ]
        )
        
        template_root = tmp_path / "template"
        template_root.mkdir()
        (template_root / "template.txt").write_text("Test")
        
        dest_root = tmp_path / "dest"
        
        # Don't provide required variable
        result = service.apply(
            manifest=manifest,
            template_root=template_root,
            dest_root=dest_root,
            overrides={},  # Missing required_var
            dry_run=True
        )
        
        assert result.total_errors == 1
        assert any("Missing required variable" in issue.message for issue in result.issues)

    def test_apply_source_file_not_found(self, service: TemplateService, tmp_path: Path):
        """Test error when source file doesn't exist."""
        manifest = TemplateManifest(
            name="test",
            version="1.0",
            variables=[],
            files=[
                TemplateFile(source="missing.txt", target="output.txt")
            ]
        )
        
        template_root = tmp_path / "template"
        template_root.mkdir()
        dest_root = tmp_path / "dest"
        
        result = service.apply(
            manifest=manifest,
            template_root=template_root,
            dest_root=dest_root,
            dry_run=True
        )
        
        assert result.total_errors == 1
        assert any("Source file not found" in issue.message for issue in result.issues)

    def test_apply_skip_existing_without_overwrite(
        self, service: TemplateService, tmp_path: Path
    ):
        """Test that existing files are skipped when overwrite=False."""
        manifest = TemplateManifest(
            name="test",
            version="1.0",
            variables=[],
            files=[
                TemplateFile(source="file.txt", target="output.txt", overwrite=False)
            ]
        )
        
        # Create source and existing target
        template_root = tmp_path / "template"
        template_root.mkdir()
        (template_root / "file.txt").write_text("New content")
        
        dest_root = tmp_path / "dest"
        dest_root.mkdir()
        existing_file = dest_root / "output.txt"
        existing_file.write_text("Existing content")
        
        result = service.apply(
            manifest=manifest,
            template_root=template_root,
            dest_root=dest_root,
            dry_run=False
        )
        
        # Should skip, not error
        assert result.total_errors == 0
        assert result.total_infos == 1
        assert "overwrite disabled, skipping" in result.issues[0].message
        
        # Existing content should be unchanged
        assert existing_file.read_text() == "Existing content"


class TestSubstitute:
    """Test variable substitution logic."""

    def test_substitute_simple(self):
        """Test basic variable substitution."""
        content = "Hello {{name}}!"
        variables = {"name": "World"}
        
        result = TemplateService._substitute(content, variables)
        
        assert result == "Hello World!"

    def test_substitute_multiple_variables(self):
        """Test substitution with multiple variables."""
        content = "{{greeting}} {{name}}, version {{version}}"
        variables = {
            "greeting": "Hello",
            "name": "Alice",
            "version": "1.0"
        }
        
        result = TemplateService._substitute(content, variables)
        
        assert result == "Hello Alice, version 1.0"

    def test_substitute_no_placeholders(self):
        """Test content without placeholders."""
        content = "Plain text with no variables"
        variables = {"unused": "value"}
        
        result = TemplateService._substitute(content, variables)
        
        assert result == content

    def test_substitute_missing_variable(self):
        """Test that missing variables are left as-is."""
        content = "Hello {{name}}, welcome to {{place}}"
        variables = {"name": "Bob"}  # Missing 'place'
        
        result = TemplateService._substitute(content, variables)
        
        assert result == "Hello Bob, welcome to {{place}}"

    def test_substitute_empty_variables(self):
        """Test substitution with empty variable map."""
        content = "Hello {{name}}!"
        variables = {}
        
        result = TemplateService._substitute(content, variables)
        
        assert result == "Hello {{name}}!"


class TestIntegration:
    """Integration tests for complete workflows."""

    @pytest.fixture
    def service(self) -> TemplateService:
        """Create service instance."""
        return TemplateService()

    def test_full_workflow(self, service: TemplateService, tmp_path: Path):
        """Test complete workflow: load → resolve → apply."""
        # Create template structure
        template_dir = tmp_path / "template"
        template_dir.mkdir()
        
        # Create source files
        readme_template = template_dir / "README.md"
        readme_template.write_text("# {{project_name}}\n\n{{description}}")
        
        config_template = template_dir / "config.json"
        config_template.write_text('{"name": "{{project_name}}"}')
        
        # Create manifest
        manifest_data = {
            "name": "project-template",
            "version": "1.0.0",
            "variables": [
                {"name": "project_name", "required": True},
                {"name": "description", "default": "A project"}
            ],
            "files": [
                {"source": "README.md", "target": "README.md", "mode": "render"},
                {"source": "config.json", "target": "config.json", "mode": "render"}
            ]
        }
        manifest_file = template_dir / "manifest.json"
        manifest_file.write_text(json.dumps(manifest_data))
        
        # Load and resolve
        manifest = service.resolve_manifest(manifest_file)
        
        # Apply to destination
        dest_dir = tmp_path / "output"
        result = service.apply(
            manifest=manifest,
            template_root=template_dir,
            dest_root=dest_dir,
            overrides={"project_name": "awesome-project"},
            dry_run=False
        )
        
        # Verify success
        assert result.total_errors == 0
        assert (dest_dir / "README.md").exists()
        assert (dest_dir / "config.json").exists()
        
        # Verify content
        readme_content = (dest_dir / "README.md").read_text()
        assert "# awesome-project" in readme_content
        assert "A project" in readme_content
        
        config_content = (dest_dir / "config.json").read_text()
        assert '"name": "awesome-project"' in config_content
