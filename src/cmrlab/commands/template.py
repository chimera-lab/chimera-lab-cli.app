"""Template system implementation for chimera-lab-cli.

Provides `TemplateSystem` with manifest loading, inheritance resolution,
variable substitution, and template application (copy/render modes).
"""

import json
from typing import Any, Dict, Optional, Tuple, List
from pathlib import Path
from shutil import copyfileobj

import typer

from cmrlab.core.path_resolver import Walker

from cmrlab.types import (
	TemplateManifest,
	TemplateVariable,
	TemplateFile,
	ValidationIssue,
	ValidationResult,
)
from cmrlab.core.path_resolver import PathResolver
from cmrlab.utils.console import console


class TemplateSystem:
	"""Template system that loads manifests and applies templates.

	- Supports JSON manifests natively. YAML is supported when `PyYAML` is
	  available; otherwise, attempting to load a YAML file will raise a clear
	  error message.
	- Inheritance via `extends` is resolved recursively; child overrides
	  variables by name and appends file mappings.
	- Rendering performs simple `{{var}}` placeholder substitution.
	"""

	def load_manifest(self, manifest_path: Path) -> TemplateManifest:
		"""Load a manifest from JSON or YAML (if available)."""
		suffix = manifest_path.suffix.lower()
		data: Dict = {}
		try:
			if suffix in (".json", ""):
				data = json.loads(manifest_path.read_text(encoding="utf-8"))
			elif suffix in (".yaml", ".yml"):
				try:
					import yaml  # type: ignore
				except Exception as e:
					raise ValueError(
						"YAML support requires PyYAML; install 'pyyaml'"
					) from e
				data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
			else:
				# Default to JSON to avoid unexpected runtime dependencies
				data = json.loads(manifest_path.read_text(encoding="utf-8"))
		except Exception as e:
			raise ValueError(f"Failed to load manifest: {e}")

		# Normalize variables/files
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
		"""Load and resolve a manifest, following inheritance via `extends`."""
		base = self.load_manifest(manifest_path)
		if not base.extends:
			return base

		parent_path = (manifest_path.parent / base.extends).resolve()
		parent = self.resolve_manifest(parent_path)
		merged = TemplateManifest.merge(parent, base)
		return merged

	def discover(self, start_path: Optional[Path] = None) -> Tuple[Optional[Path], Optional[Path]]:
		"""Discover template root and manifest locally or globally.

		Local search: `.github/.template` under repo root found by `Walker.get_repo_path()`
		or the provided `start_path`.

		Global search: template repositories discovered via `Walker.get_repos()`
		with `is_template=True`. Looks for `manifest.json` or `template.json` at
		repo root or inside `.github/.template`.

		Returns `(template_root, manifest_path)` or `(None, None)` if none found.
		"""
		# Determine starting repo path
		repo_root_str = Walker.get_repo_path()
		repo_root = Path(repo_root_str) if repo_root_str else (start_path or Path.cwd())

		# LOCAL: .github/.template
		local_root = repo_root / ".github" / ".template"
		if local_root.exists() and local_root.is_dir():
			for name in ("manifest.json", "template.json"):
				mf = local_root / name
				if mf.exists():
					return local_root, mf

		# GLOBAL: search template repos
		org_path = Walker.get_org_path()
		if org_path:
			repos = Walker.get_repos()
			# Prefer shallower level repos first
			repos = sorted(repos, key=lambda r: (not r.is_template, r.level))
			for r in repos:
				if not r.is_template:
					continue
				repo_path = Path(r.path)
				# Look at repo root first
				for name in ("manifest.json", "template.json"):
					mf = repo_path / name
					if mf.exists():
						return repo_path, mf
				# Then look inside .github/.template
				gh_tmpl = repo_path / ".github" / ".template"
				if gh_tmpl.exists() and gh_tmpl.is_dir():
					for name in ("manifest.json", "template.json"):
						mf = gh_tmpl / name
						if mf.exists():
							return gh_tmpl, mf

		return None, None

	def apply(
		self,
		manifest: TemplateManifest,
		template_root: Path,
		dest_root: Path,
		overrides: Optional[Dict[str, str]] = None,
		dry_run: bool = True,
	) -> ValidationResult:
		"""Apply a template manifest to a destination.

		- `template_root`: directory containing source files referenced by manifest.
		- `dest_root`: destination directory where files will be created.
		- `overrides`: variable values to use during rendering (highest precedence).
		- `dry_run`: when True, only reports actions, does not write files.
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

		# Process files
		for f in manifest.files:
			src = (template_root / f.source).resolve()
			tgt = (dest_root / f.target).resolve()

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

			if f.mode == "copy":
				# Copy bytes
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

			# Render mode
			try:
				content = src.read_text(encoding="utf-8")
			except Exception:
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
		"""Perform simple `{{var}}` substitutions over content."""
		rendered = content
		for k, v in variables.items():
			rendered = rendered.replace(f"{{{{{k}}}}}", v)
		return rendered


class Template(typer.Typer):
	"""Template management and application commands."""
	
	def __init__(self, *args: Any, **kwargs: Any) -> None:
		super().__init__(*args, **kwargs)
		self.template_system = TemplateSystem()
		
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
					disc_root, disc_manifest = self.template_system.discover(Path.cwd())
					if not disc_manifest:
						console.print("[bold red]Error:[/bold red] No manifest discovered locally or globally.")
						console.print("Looked for 'manifest.json' or 'template.json' in .github/.template and template repos.")
						raise typer.Exit(1)
					manifest = disc_manifest
					console.print(f"[cyan]Discovered manifest:[/cyan] {manifest}")

				merged = self.template_system.resolve_manifest(manifest)
				root = template_root or (self.template_system.discover(Path.cwd())[0] or manifest.parent)

				overrides: Dict[str, str] = {}
				if var:
					for item in var:
						if "=" not in item:
							console.print(f"[yellow]Warning:[/yellow] Ignoring invalid var '{item}', expected key=value")
							continue
						k, v = item.split("=", 1)
						overrides[k] = v

				result = self.template_system.apply(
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


# Export template command
template = Template(
	name="template",
	help="Manage and apply repository templates",
	invoke_without_command=True,
	no_args_is_help=True,
)

