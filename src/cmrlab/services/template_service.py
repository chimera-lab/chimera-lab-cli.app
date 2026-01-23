"""Template management service for chimera-lab-cli.

This service encapsulates all template-related business logic:
- Discover templates locally and globally  
- Get template configuration from meta.json and settings.json
- Add missing template submodules automatically
- Simple file copying with variable substitution

Used by template.py commands to keep command functions thin.
"""

from __future__ import annotations

import json
from pathlib import Path
from shutil import copyfileobj
from typing import Dict, Optional, Any

from cmrlab.services.git_client import GitClient

# Keep these imports for backward compatibility with existing code
from cmrlab.types import (
    TemplateFile,
    TemplateManifest,
    TemplateVariable,
    ValidationIssue,
    ValidationResult,
)


class TemplateService:
    """Service for template discovery and application."""
    
    def __init__(self, git_client: Optional[GitClient] = None):
        """Initialize TemplateService.
        
        Args:
            git_client: GitClient instance (creates one if not provided)
        """
        self._git_client = git_client or GitClient()
    """Service for managing and applying repository templates.
    
    Responsibilities:
    - Load manifests from JSON or YAML files
    - Resolve manifest inheritance chains
    - Discover templates in local or global repositories
    - Apply templates with variable substitution
    - Validate template structure and requirements
    
    Usage:
        service = TemplateService()
        manifest = service.load_manifest(path)
        resolved = service.resolve_manifest(path)
        root, manifest_path = service.discover()
        result = service.apply(manifest, template_root, dest_root)
    """

    def load_manifest(self, manifest_path: Path) -> TemplateManifest:
        """Load a template manifest from JSON or YAML file.
        
        Args:
            manifest_path: Path to manifest.json or template.json (or .yaml/.yml)
            
        Returns:
            Loaded TemplateManifest with normalized structure
            
        Raises:
            ValueError: If file cannot be loaded or parsed
        """
        suffix = manifest_path.suffix.lower()
        data: Dict = {}
        
        try:
            if suffix in (".json", ""):
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
            elif suffix in (".yaml", ".yml"):
                try:
                    import yaml  # type: ignore
                except ImportError as e:
                    raise ValueError(
                        "YAML support requires PyYAML; install 'pyyaml'"
                    ) from e
                data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
            else:
                # Default to JSON to avoid unexpected runtime dependencies
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            raise ValueError(f"Failed to load manifest: {e}") from e

        # Normalize variables/files to Pydantic models
        variables = [TemplateVariable(**v) for v in data.get("variables", [])]
        files = [TemplateFile(**f) for f in data.get("files", [])]

        return TemplateManifest(
            name=data.get("name"),
            version=data.get("version"),
            extends=data.get("extends"),
            variables=variables,
            files=files,
        )

    def resolve_manifest(self, manifest_path: Path) -> TemplateManifest:
        """Load and resolve a manifest, following inheritance via `extends`.
        
        Recursively loads parent manifests and merges them with child.
        Child variables override parent by name, files are appended.
        
        Args:
            manifest_path: Path to manifest file
            
        Returns:
            Fully resolved TemplateManifest with inheritance applied
        """
        base = self.load_manifest(manifest_path)
        
        if not base.extends:
            return base

        # Load parent manifest relative to current manifest
        parent_path = (manifest_path.parent / base.extends).resolve()
        parent = self.resolve_manifest(parent_path)
        
        # Merge parent and child (child overrides)
        merged = TemplateManifest.merge(parent, base)
        return merged

    def discover_template_dir(self, start_path: Optional[Path] = None) -> Optional[Path]:
        """Discover template directory from repository metadata.
        
        Uses only meta.json and settings.json - no manifest files required.
        
        If template submodule is missing but remote_template exists, 
        automatically adds it as a submodule.
        
        Args:
            start_path: Starting path for search (defaults to current working directory)
            
        Returns:
            Path to template directory or None if not found
        """
        from cmrlab.core.metadata import load_repo_metadata
        
        # Use the provided path or current working directory
        repo_root = start_path or Path.cwd()

        # Try to get template info from meta.json
        try:
            meta = load_repo_metadata(repo_root, strict=False)
            if not meta:
                return None
            
            # Get template from repo section
            template_name = None
            if isinstance(meta, dict):
                repo_section = meta.get("repo", {})
                if isinstance(repo_section, dict):
                    template_name = repo_section.get("template")
            
            if not template_name or template_name == "null":
                return None
            
            # Ensure template submodule is present (add if missing but exists on GitHub)
            self._ensure_template_submodule(repo_root, meta)
            
            # Find template directory (local submodule or organization)
            template_dir = None
            
            # Check for local submodule first
            local_template = repo_root / ".chimera-lab" / ".template"
            if local_template.exists() and local_template.is_dir():
                template_dir = local_template
            else:
                # Look in organization - use CHIMERA_LAB_CLI_ORG_PATH env var
                import os
                org_path_str = os.getenv("CHIMERA_LAB_CLI_ORG_PATH")
                if org_path_str:
                    org_path = Path(org_path_str)
                    org_template = org_path / "template.topic" / template_name
                    if org_template.exists():
                        template_dir = org_template
            
            return template_dir
                
        except Exception as e:
            # Debug: print the error
            from cmrlab.utils.console import console
            console.print(f"[dim]Debug: discover failed with error: {e}[/dim]")

        return None
    
    def get_template_config(self, repo_path: Path) -> Dict[str, Any]:
        """Get template configuration from meta.json and settings.json.
        
        Args:
            repo_path: Path to repository
            
        Returns:
            Dictionary with template configuration
        """
        from cmrlab.core.metadata import load_repo_metadata
        
        # Load meta.json
        meta = load_repo_metadata(repo_path, strict=False) or {}
        
        # Load settings.json with strict typing
        from cmrlab.services.settings_service import SettingsService
        settings_model = SettingsService.load_settings_strict(repo_path, warn_extras=True)
        
        return {
            "template_name": meta.get("template"),
            "remote_template": meta.get("remote_template"),
            "custom_variables": settings_model.custom_variables,
            "skip_files": settings_model.skip_files,
            "meta": meta,
            "settings": settings_model.model_dump()
        }
    


    def _ensure_template_submodule(self, repo_path: Path, meta: Dict[str, Any]) -> None:
        """Ensure template submodule exists, adding it if necessary.
        
        Args:
            repo_path: Path to repository
            meta: Repository metadata from meta.json
        """
        from cmrlab.utils.console import console
        
        # Check if template submodule already exists
        template_submodule = repo_path / ".chimera-lab" / ".template"
        github_template = repo_path / ".github" / ".template"
        
        if template_submodule.exists() or github_template.exists():
            return  # Template submodule already exists
        
        # Get remote template URL
        remote_template = meta.get("remote_template")
        template_name = meta.get("template")
        
        if not remote_template and template_name:
            # Try to construct remote_template URL from template name
            if ".template" in template_name:
                remote_template = f"https://github.com/chimera-lab/{template_name}"
        
        if not remote_template:
            return  # No remote template URL available
        
        # Check if repository is git-initialized and remote template exists on GitHub
        if not self._git_client.is_git_repository(repo_path):
            console.print("[yellow]Repository is not git-initialized, cannot add template submodule[/yellow]")
            return
        
        if not self._git_client.check_github_repo_exists(remote_template):
            console.print(f"[yellow]Template repository not accessible: {remote_template}[/yellow]")
            return
        
        # Add template as submodule
        console.print(f"[cyan]Adding template as submodule: {remote_template}[/cyan]")
        
        # Ensure .chimera-lab directory exists
        chimera_lab_dir = repo_path / ".chimera-lab"
        chimera_lab_dir.mkdir(exist_ok=True)
        
        result = self._git_client.add_submodule(
            repo_path=repo_path,
            submodule_url=remote_template,
            submodule_path=".chimera-lab/.template"
        )
        
        if result.success:
            console.print(f"[green]:check_mark:[/green] Template submodule added successfully")
            # Update meta.json to ensure remote_template is saved
            if not meta.get("remote_template"):
                from cmrlab.core.metadata import save_repo_metadata
                meta["remote_template"] = remote_template
                save_repo_metadata(repo_path, meta)
                console.print(f"[green]:check_mark:[/green] Updated meta.json with remote_template")
        else:
            error_msg = result.stderr.strip()
            console.print(f"[yellow]Warning:[/yellow] Could not add template submodule: {error_msg}")

    def apply(
        self,
        manifest: TemplateManifest,
        template_root: Path,
        dest_root: Path,
        overrides: Optional[Dict[str, str]] = None,
        dry_run: bool = True,
    ) -> ValidationResult:
        """Apply a template manifest to a destination directory.
        
        Process:
        1. Build variable map (overrides > manifest defaults)
        2. Validate required variables are provided
        3. Process each file mapping (copy or render mode)
        4. Perform {{variable}} substitution in render mode
        
        Args:
            manifest: Resolved template manifest
            template_root: Directory containing source files
            dest_root: Destination directory for output
            overrides: Variable values to override defaults
            dry_run: If True, report actions without writing files
            
        Returns:
            ValidationResult with issues and summary counts
        """
        overrides = overrides or {}
        result = ValidationResult()

        # Build variable map with precedence: overrides > manifest > default
        var_map: Dict[str, str] = {}
        for v in manifest.variables:
            if v.name in overrides:
                var_map[v.name] = overrides[v.name]
            elif v.default is not None:
                var_map[v.name] = v.default

        # Check required variables
        for v in manifest.variables:
            if v.required and v.name not in var_map:
                result.issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="TEMPLATE",
                        file_path=str(dest_root),
                        line_number=None,
                        message=f"Missing required variable '{v.name}'",
                        fixable=False,
                    )
                )
                result.total_errors += 1

        # If missing required variables, do not attempt to render
        if result.total_errors > 0:
            return result

        # Process file mappings
        for f in manifest.files:
            src = (template_root / f.source).resolve()
            tgt = (dest_root / f.target).resolve()

            # Validate source exists
            if not src.exists():
                result.issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="TEMPLATE",
                        file_path=str(src),
                        line_number=None,
                        message="Source file not found",
                        fixable=False,
                    )
                )
                result.total_errors += 1
                continue

            # Check if target exists and overwrite is disabled
            if tgt.exists() and not f.overwrite:
                result.issues.append(
                    ValidationIssue(
                        severity="INFO",
                        check_type="TEMPLATE",
                        file_path=str(tgt),
                        line_number=None,
                        message="Target exists; overwrite disabled, skipping",
                        fixable=False,
                    )
                )
                result.total_infos += 1
                continue

            # Ensure parent directory exists
            if not dry_run:
                tgt.parent.mkdir(parents=True, exist_ok=True)

            # COPY mode: Binary copy without substitution
            if f.mode == "copy":
                action_msg = f"Copy {src} -> {tgt}"
                
                if dry_run:
                    result.issues.append(
                        ValidationIssue(
                            severity="INFO",
                            check_type="TEMPLATE",
                            file_path=str(tgt),
                            line_number=None,
                            message=action_msg,
                            fixable=False,
                        )
                    )
                    result.total_infos += 1
                else:
                    with src.open("rb") as r, tgt.open("wb") as w:
                        copyfileobj(r, w)
                    result.issues.append(
                        ValidationIssue(
                            severity="INFO",
                            check_type="TEMPLATE",
                            file_path=str(tgt),
                            line_number=None,
                            message=action_msg,
                            fixable=False,
                        )
                    )
                    result.total_infos += 1
                continue

            # RENDER mode: Text file with variable substitution
            try:
                content = src.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                # Fallback to binary decode best-effort
                content = src.read_bytes().decode("utf-8", errors="ignore")

            rendered = self._substitute(content, var_map)
            action_msg = f"Render {src} -> {tgt}"

            if dry_run:
                result.issues.append(
                    ValidationIssue(
                        severity="INFO",
                        check_type="TEMPLATE",
                        file_path=str(tgt),
                        line_number=None,
                        message=action_msg,
                        fixable=False,
                    )
                )
                result.total_infos += 1
            else:
                tgt.parent.mkdir(parents=True, exist_ok=True)
                tgt.write_text(rendered, encoding="utf-8")
                result.issues.append(
                    ValidationIssue(
                        severity="INFO",
                        check_type="TEMPLATE",
                        file_path=str(tgt),
                        line_number=None,
                        message=action_msg,
                        fixable=False,
                    )
                )
                result.total_infos += 1

        return result

    @staticmethod
    def _substitute(content: str, variables: Dict[str, str]) -> str:
        """Perform simple {{var}} substitutions over content.
        
        Args:
            content: Template content with {{variable}} placeholders
            variables: Map of variable names to values
            
        Returns:
            Content with all {{variable}} placeholders replaced
        """
        rendered = content
        for k, v in variables.items():
            rendered = rendered.replace(f"{{{{{k}}}}}", v)
        return rendered
