"""Integration tests for template utilities and repo helpers."""

from __future__ import annotations

import json
from pathlib import Path

from cmrlab.commands.repo import (
    detect_template_from_suffix,
    load_template_reference,
    save_template_reference,
)
from cmrlab.commands.template import TemplateSystem
from cmrlab.types import TemplateFile, TemplateManifest, TemplateVariable


def test_detect_template_from_suffix_matches_common_suffixes() -> None:
    """Suffix inference should return the expected template names."""

    assert detect_template_from_suffix("docs.topic") == "topic.template"
    assert detect_template_from_suffix("portal.app") == "app.template"
    assert detect_template_from_suffix("custom-repo") is None


def test_save_and_load_template_reference_when_not_git_repo(tmp_path: Path) -> None:
    """Saving the template reference without git should persist a marker file."""

    repo_path = tmp_path / "demo.app"
    repo_path.mkdir()

    save_template_reference(repo_path, "app.template")

    template_file = repo_path / ".chimera-lab" / ".template"
    assert template_file.exists()
    assert template_file.read_text() == "app.template"

    loaded = load_template_reference(repo_path)
    assert loaded == "app.template"


def test_template_system_resolve_manifest_merges_parent_and_child(tmp_path: Path) -> None:
    """Child manifests should override parent variables and append files."""

    parent_manifest = tmp_path / "parent.json"
    parent_manifest.write_text(
        json.dumps(
            {
                "name": "base",
                "version": "1.0",
                "variables": [
                    {"name": "service", "default": "core"},
                    {"name": "owner", "default": "team-cli"},
                ],
                "files": [{"source": "README.tmpl", "target": "README.md"}],
            }
        ),
        encoding="utf-8",
    )

    child_manifest = tmp_path / "child.json"
    child_manifest.write_text(
        json.dumps(
            {
                "name": "child",
                "extends": parent_manifest.name,
                "variables": [
                    {"name": "service", "default": "child-service"},
                ],
                "files": [
                    {"source": "GUIDE.tmpl", "target": "GUIDE.md"},
                ],
            }
        ),
        encoding="utf-8",
    )

    (tmp_path / "README.tmpl").write_text("Base", encoding="utf-8")
    (tmp_path / "GUIDE.tmpl").write_text("Child", encoding="utf-8")

    system = TemplateSystem()
    resolved = system.resolve_manifest(child_manifest)

    defaults = {var.name: var.default for var in resolved.variables}
    assert defaults["service"] == "child-service"
    assert defaults["owner"] == "team-cli"
    assert [f.target for f in resolved.files] == ["README.md", "GUIDE.md"]


def test_template_system_apply_renders_and_copies_files(tmp_path: Path) -> None:
    """Applying a manifest should render variables and copy static files."""

    template_root = tmp_path / "template"
    template_root.mkdir()

    render_src = template_root / "README.tmpl"
    render_src.write_text("Hello {{name}}!", encoding="utf-8")

    copy_src = template_root / "assets" / "logo.txt"
    copy_src.parent.mkdir()
    copy_src.write_text("ASCII", encoding="utf-8")

    manifest = TemplateManifest(
        name="demo",
        variables=[TemplateVariable(name="name", required=True)],
        files=[
            TemplateFile(source="README.tmpl", target="docs/README.md", mode="render"),
            TemplateFile(source="assets/logo.txt", target="public/logo.txt", mode="copy"),
        ],
    )

    dest_root = tmp_path / "dest"

    system = TemplateSystem()
    result = system.apply(
        manifest=manifest,
        template_root=template_root,
        dest_root=dest_root,
        overrides={"name": "Chimera"},
        dry_run=False,
    )

    rendered = (dest_root / "docs" / "README.md").read_text(encoding="utf-8")
    assert rendered == "Hello Chimera!"
    assert (dest_root / "public" / "logo.txt").read_text(encoding="utf-8") == "ASCII"
    assert result.total_errors == 0
    assert result.total_infos == 2


def test_template_system_apply_reports_missing_required_variable(tmp_path: Path) -> None:
    """Missing required variables should register an error and skip rendering."""

    template_root = tmp_path / "tmpl"
    template_root.mkdir()
    (template_root / "README.tmpl").write_text("Hi {{name}}", encoding="utf-8")

    manifest = TemplateManifest(
        name="demo",
        variables=[TemplateVariable(name="name", required=True)],
        files=[TemplateFile(source="README.tmpl", target="README.md", mode="render")],
    )

    system = TemplateSystem()
    result = system.apply(
        manifest=manifest,
        template_root=template_root,
        dest_root=tmp_path / "dest",
        overrides={},
        dry_run=False,
    )

    assert result.total_errors == 1
    assert any("Missing required variable" in issue.message for issue in result.issues)
    assert not (tmp_path / "dest" / "README.md").exists()
