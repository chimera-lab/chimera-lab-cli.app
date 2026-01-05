"""Template system implementation for chimera-lab-cli.

Provides template management commands using TemplateService for business logic.
"""

from typing import Any, Dict, List, Optional
from pathlib import Path
import shutil
import fnmatch

import typer
from rich.table import Table

from cmrlab.services.template_service import TemplateService
from cmrlab.utils.console import console, require_org_path
from cmrlab.utils.patterns import get_doc_patterns
from cmrlab.core.template_config import TemplateConfig


# Documentation file patterns are now configurable via settings.json
# See src/cmrlab/utils/patterns.py for default patterns and configuration


def _relpath(path: Path) -> Path:
    """Return path relative to CWD when possible for user-friendly output."""
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path.resolve()



class Template(typer.Typer):
	"""Template management and application commands."""
	
	def __init__(self, *args: Any, **kwargs: Any) -> None:
		super().__init__(*args, **kwargs)
		self.template_service = TemplateService()
		
		@self.callback()
		def default() -> None:
			"""Manage and apply repository templates."""
			pass

		@self.command()
		def update(
			manifest: Optional[Path] = typer.Argument(None, help="Path to template manifest (JSON/YAML); if omitted, auto-discover"),
			dest: Path = typer.Argument(..., help="Destination root to apply the template"),
			template_root: Optional[Path] = typer.Option(
				None, "--template-root", help="Root directory containing template source files"
			),
			var: Optional[List[str]] = typer.Option(
				None, "--var", help="Variable overrides as key=value (repeatable)",
			),
			dry_run: bool = typer.Option(True, "--dry-run", help="Do not write files; report actions"),
		) -> None:
			"""Apply a template manifest to a destination.

			Example:
			cmr templates update ./manifest.json ./my-project --var name=Alice --dry-run
			"""
			try:
				# Auto-discover if manifest not provided
				if manifest is None:
					disc_root, disc_manifest = self.template_service.discover(Path.cwd())
					if not disc_manifest:
						console.print("[bold red]Error:[/bold red] No manifest discovered locally or globally.")
						console.print("Looked for 'manifest.json' or 'template.json' in .github/.template and template repos.")
						raise typer.Exit(1)
					manifest = disc_manifest
					console.print(f"[cyan]Discovered manifest:[/cyan] {manifest}")

				merged = self.template_service.resolve_manifest(manifest)
				root = template_root or (self.template_service.discover(Path.cwd())[0] or manifest.parent)

				overrides: Dict[str, str] = {}
				if var:
					for item in var:
						if "=" not in item:
							console.print(f"[yellow]Warning:[/yellow] Ignoring invalid var '{item}', expected key=value")
							continue
						k, v = item.split("=", 1)
						overrides[k] = v

				result = self.template_service.apply(
					manifest=merged,
					template_root=root,
					dest_root=dest,
					overrides=overrides,
					dry_run=dry_run,
				)

				# Summarize
				errors = result.total_errors
				warnings = result.total_warnings
				infos = result.total_infos
				if errors:
					console.print(f"[bold red]Errors:[/bold red] {errors}")
				if warnings:
					console.print(f"[yellow]Warnings:[/yellow] {warnings}")
				console.print(f"[cyan]Info:[/cyan] {infos}")

				# Print actions/issues
				for issue in result.issues:
					sev = issue.severity
					fp = issue.file_path
					msg = issue.message
					if sev == "ERROR":
						console.print(f"[bold red]ERROR[/bold red] {fp}: {msg}")
					elif sev == "WARNING":
						console.print(f"[yellow]WARNING[/yellow] {fp}: {msg}")
					else:
						console.print(f"[cyan]INFO[/cyan] {fp}: {msg}")

				if result.has_errors:
					raise typer.Exit(1)
				console.print("[bold green]Success:[/bold green] Template applied" + (" (dry-run)" if dry_run else ""))
			except Exception as e:
				console.print(f"[bold red]Error:[/bold red] {e}")
				raise typer.Exit(1)

		@self.command()
		def list(
		) -> None:
			"""List available templates (name and path only).
			
			Shows all template repositories available in the organization's
			template.topic/ directory.
			
			Examples:
				cmr template list
			"""
			try:
				org_path = Path(require_org_path())
				template_topic_dir = org_path / "template.topic"
				
				if not template_topic_dir.exists():
					console.print(f"[yellow]No template.topic directory found at {org_path}[/yellow]")
					return
				
				# Find all template directories
				templates = []
				for item in template_topic_dir.iterdir():
					if item.is_dir() and not item.name.startswith('.'):
						templates.append({
							'name': item.name,
							'path': item,
						})
				
				if not templates:
					console.print(f"[yellow]No templates found in {template_topic_dir}[/yellow]")
					return
				
				# Simple table with name and path only
				table = Table()
				table.add_column("Template", style="cyan", no_wrap=True)
				table.add_column("Path", style="dim")
				
				for tmpl in sorted(templates, key=lambda x: x['name']):
					table.add_row(
						tmpl['name'],
						str(_relpath(tmpl['path']))
					)
				
				console.print(table)
				
			except Exception as e:
				console.print(f"[bold red]Error:[/bold red] {e}")
				raise typer.Exit(1)

		@self.command()
		def reset(
			path: str = typer.Argument(
				".",
				help="Path to repository to reset documentation for"
			),
			path_option: Optional[str] = typer.Option(
				None,
				"--path",
				"-d",
				help="Repository path override (defaults to current directory)"
			),
			template: Optional[str] = typer.Option(
				None,
				"--template",
				help="Override template name (defaults to detected template)"
			),
			overwrite: bool = typer.Option(
				False,
				"--overwrite",
				help="Overwrite existing documentation files"
			),
			include_github: bool = typer.Option(
				False,
				"--include-github",
				help="Include .github documentation assets"
			),
			dry_run: bool = typer.Option(
				False,
				"--dry-run",
				help="Preview actions without writing files"
			),
			yes: bool = typer.Option(
				False,
				"--yes",
				help="Proceed without confirmation (non-interactive)"
			),
			pattern: Optional[str] = typer.Option(
				None,
				"--pattern",
				"-p",
				help="Glob to select which template docs to copy (e.g., README.md or docs/*.md)"
			),
		) -> None:
			"""Reset documentation files from the repository template.

			Copies documentation assets from the detected template repository into the
			target repository. This is useful when local docs drift from the template
			and need to be recreated.
			
			Examples:
				cmr template reset
				cmr template reset --overwrite
				cmr template reset --pattern "README.md"
			"""
			try:
				target_path = path_option or path
				resolved_path = Path(target_path).resolve()

				if not resolved_path.exists():
					console.print(f"[bold red]Error:[/bold red] Path not found: {target_path}")
					raise typer.Exit(1)

				repo_path = resolved_path if resolved_path.is_dir() else resolved_path.parent

				# Detect template from configuration unless overridden
				config = TemplateConfig(repo_path)
				template_name = template or config.template_name

				template_dir = self._find_template_dir(template_name, repo_path)
				doc_paths = self._collect_template_docs(template_dir, include_github=include_github, repo_path=repo_path)

				if pattern:
					doc_paths = [p for p in doc_paths if fnmatch.fnmatch(str(p), pattern)]

				if not doc_paths:
					console.print("[yellow]No documentation files found in template[/yellow]")
					return

				console.print(
					f"\n🧹 [bold]Reset Documentation[/bold]\n"
					f"   Repo: {_relpath(repo_path)}\n"
					f"   Template: {template_name}\n"
					f"   Source: {_relpath(template_dir)}\n"
					f"   Mode: {'DRY-RUN' if dry_run else 'APPLY'}\n"
				)

				if not dry_run and not yes:
					confirm = typer.confirm(
						f"Reset documentation by copying {len(doc_paths)} file(s) from the template?",
						default=False,
					)
					if not confirm:
						console.print("[yellow]Cancelled by user[/yellow]")
						return

				copied: List[Path] = []
				skipped: List[Path] = []

				for rel_path in doc_paths:
					src = template_dir / rel_path
					dst = repo_path / rel_path

					if dst.exists() and not overwrite:
						skipped.append(rel_path)
						console.print(f"[yellow]Skip[/yellow] {rel_path} (exists)")
						continue

					if not dry_run:
						dst.parent.mkdir(parents=True, exist_ok=True)
						shutil.copy2(src, dst)

					copied.append(rel_path)
					console.print(f":check_mark: {rel_path}")

				console.print("\n[bold]Summary:[/bold]")
				console.print(f"  Copied: {len(copied)}")
				console.print(f"  Skipped: {len(skipped)}")

				if dry_run:
					console.print("\n[cyan]No files were written (dry-run)[/cyan]")
				else:
					console.print("\n[bold green]✅ Documentation reset complete[/bold green]")

			except typer.Exit:
				raise
			except Exception as e:
				console.print(f"[bold red]Error:[/bold red] {e}")
				raise typer.Exit(1)

	def _find_template_dir(self, template_name: str, repo_path: Path) -> Path:
		"""Locate the template directory for a repository.

		Looks for a checked-out template in .chimera-lab/.template first, then
		falls back to template.topic/<template_name> inside the organization root.
		"""
		local_template_dir = repo_path / ".chimera-lab" / ".template"

		if local_template_dir.exists() and local_template_dir.is_dir():
			return local_template_dir

		org_path = Path(require_org_path())
		candidate = org_path / "template.topic" / template_name

		# Support text reference file storing the template name
		reference_file = local_template_dir
		if reference_file.exists() and reference_file.is_file():
			declared = reference_file.read_text().strip()
			declared_path = org_path / "template.topic" / declared
			if declared and declared_path.exists():
				return declared_path

		if candidate.exists():
			return candidate

		raise ValueError(
			f"Template '{template_name}' not found under {candidate.parent}"
		)

	def _collect_template_docs(self, template_dir: Path, include_github: bool = False, repo_path: Optional[Path] = None) -> List[Path]:
		"""Collect documentation files from a template directory using configurable patterns.

		Returns relative paths for markdown and common policy files, optionally
		including .github assets.
		
		Args:
			template_dir: Directory containing template files
			include_github: Whether to include .github patterns
			repo_path: Repository path to load patterns from (uses template_dir parent if None)
		"""
		collected: List[Path] = []
		seen = set()

		# Determine repository path for pattern loading
		if repo_path is None:
			repo_path = template_dir.parent
		
		patterns = get_doc_patterns(repo_path, include_github=include_github)

		for pattern in patterns:
			for item in template_dir.glob(pattern):
				if not item.is_file():
					continue

				rel = item.relative_to(template_dir)
				if rel not in seen:
					seen.add(rel)
					collected.append(rel)

		return sorted(collected)


# Export template command
template = Template(
	name="template",
	help="Manage and apply repository templates",
	invoke_without_command=True,
	no_args_is_help=True,
)

