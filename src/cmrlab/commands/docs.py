"""Documentation validation commands (refactored with template-aware validators)."""

import shutil
from pathlib import Path
import fnmatch
from typing import List, Optional
import os

import typer
from rich.table import Table
from rich.syntax import Syntax

from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.utils.fixers import DocsFixerOrchestrator
from cmrlab.utils.template_rules import add_validation_to_meta, apply_validation_to_all_repos
from cmrlab.core.template_config import TemplateConfig
from cmrlab.utils.console import console, require_org_path
from cmrlab.types.variables import VariableContext
from cmrlab.types.config import (
    OrgConfig,
    RepoConfig,
    EffectiveConfig,
    get_org_config_path,
    get_repo_config_path,
)
from cmrlab.utils.substitution import substitute_text
import time
def _relpath(path: Path) -> Path:
    """Return path relative to CWD when possible for user-friendly output."""
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path.resolve()



docs_app = typer.Typer(help="Check and fix documentation quality and compliance")


@docs_app.command()
def check(
    path: str = typer.Argument(
        ".",
        help="Path to repository or file to check"
    ),
    strict: bool = typer.Option(
        False,
        "--strict",
        help="Exit with error if any warnings found"
    ),
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format: table (default), summary, or detailed"
    ),
) -> None:
    """Check documentation quality and compliance.
    
    Validates markdown files against template-specific rules:
    - Link integrity and emoji prefixes
    - Header hierarchy and emoji prefixes
    - Table of Contents completeness
    - Markdown formatting (MD032, trailing whitespace)
    - Repository structure (.chimera-lab, required files)
    
    Template is auto-detected from .chimera-lab/meta.json.
    """
    try:
        resolved_path = Path(path).resolve()
        
        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        # If path is a file, use its parent directory as repo root
        # If path is a directory, use it directly
        is_file = resolved_path.is_file()
        repo_path = resolved_path.parent if is_file else resolved_path
        target_file = resolved_path.relative_to(repo_path) if is_file else None
        
        # Run validation
        validator = DocsValidator(repo_path)
        summary = validator.get_summary()
        
        # Print header
        console.print(
            f"\n📋 [bold]Documentation Check[/bold] - "
            f"[cyan]{summary['template']}[/cyan]"
        )
        console.print(f"   Path: {_relpath(repo_path)}\n")
        
        # Print results by format
        if format == "table":
            _print_table_format(validator, target_file, repo_path)
        elif format == "detailed":
            _print_detailed_format(validator, target_file, repo_path)
        else:  # summary
            _print_summary_format(validator, summary, target_file, repo_path)
        
        # Get filtered issues for exit code determination
        all_issues = validator.validate_all()
        if target_file:
            all_issues = [
                issue for issue in all_issues 
                if _matches_target_file(issue.file_path, target_file, repo_path)
            ]
        
        errors = len([i for i in all_issues if i.severity == "ERROR"])
        warnings = len([i for i in all_issues if i.severity == "WARNING"])
        
        # Exit code
        if errors > 0:
            console.print(
                "\n[bold red]❌ Validation failed[/bold red] - "
                f"{errors} error(s) found"
            )
            raise typer.Exit(1)
        elif warnings > 0 and strict:
            console.print(
                "\n[bold yellow]⚠️ Validation failed (strict mode)[/bold yellow] - "
                f"{warnings} warning(s) found"
            )
            raise typer.Exit(1)
        else:
            console.print(
                f"\n[bold green]✅ Validation passed[/bold green] - "
                f"{len(all_issues)} issue(s) found"
            )
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@docs_app.command()
def fix(
    path: str = typer.Argument(
        ".",
        help="Path to repository to fix"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be fixed without making changes"
    ),
    pattern: str = typer.Option(
        "**/*.md",
        "--pattern",
        help="Glob pattern for markdown files to fix"
    ),
) -> None:
    """Fix common documentation issues (auto-correction).
    
    Automatically corrects:
    - Missing emoji prefixes on headers and links
    - Trailing whitespace
    - Inconsistent list markers
    - Table of Contents (auto-generates if enabled)
    
    Use --dry-run to preview changes without applying them.
    """
    try:
        resolved_path = Path(path).resolve()
        
        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        # If path is a file, use its parent directory as repo root
        # If path is a directory, use it directly
        repo_path = resolved_path.parent if resolved_path.is_file() else resolved_path
        
        # Initialize fixer orchestrator
        orchestrator = DocsFixerOrchestrator(repo_path)
        
        # Fix all markdown files
        summaries = orchestrator.fix_directory(
            repo_path,
            pattern=pattern,
            dry_run=dry_run,
            recursive=True,
        )
        
        if not summaries:
            console.print("[yellow]No markdown files found matching pattern[/yellow]")
            return
        
        # Print header
        console.print(
            f"\n🔧 [bold]Auto-Fix Documentation[/bold] - "
            f"{'[bold yellow]DRY-RUN[/bold yellow]' if dry_run else '[green]APPLY[/green]'}"
        )
        console.print(f"   Path: {_relpath(repo_path)}")
        console.print(f"   Pattern: {pattern}\n")
        
        # Print results per file
        files_with_fixes = 0
        for summary in summaries:
            if summary.total_fixes > 0:
                files_with_fixes += 1
                status = ":check_mark:" if not summary.has_errors() else ":cross_mark:"
                console.print(
                    f"{status} [cyan]{summary.file_path.relative_to(repo_path)}[/cyan] "
                    f"- {summary.total_fixes} fix(es)"
                )
                
                for result in summary.results:
                    if result.fixed_count > 0:
                        console.print(
                            f"  - {result.fixer_name}: {result.fixed_count}"
                        )
                    if result.error:
                        console.print(f"  - [bold red]Error:[/bold red] {result.error}")
        
        # Print summary
        summary_stats = orchestrator.get_summary(summaries)
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Files processed: {summary_stats['total_files']}")
        console.print(f"  Files with fixes: {summary_stats['files_with_fixes']}")
        console.print(f"  Total fixes: {summary_stats['total_fixes']}")

        if orchestrator.timings:
            top_fixers = sorted(
                orchestrator.timings.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
            total_time = sum(orchestrator.timings.values())
            console.print(
                "[dim]Timings (s): "
                + ", ".join(f"{name}={t:.3f}" for name, t in top_fixers)
                + f" | total={total_time:.3f}[/dim]"
            )
        
        if summary_stats['fixes_by_fixer']:
            console.print(f"  Fixes by fixer:")
            for fixer_name, count in summary_stats['fixes_by_fixer'].items():
                console.print(f"    - {fixer_name}: {count}")
        
        # Final status
        if summary_stats['total_fixes'] > 0:
            if dry_run:
                console.print(
                    f"\n[bold green]✅ Preview complete[/bold green] - "
                    f"{summary_stats['total_fixes']} fix(es) would be applied"
                )
                console.print(
                    "[yellow]Run without --dry-run to apply fixes[/yellow]"
                )
            else:
                console.print(
                    f"\n[bold green]✅ Fixes applied[/bold green] - "
                    f"{summary_stats['total_fixes']} correction(s) made"
                )
        else:
            console.print("[green]✅ No fixes needed[/green]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@docs_app.command()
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

        template_dir = _find_template_dir(template_name, repo_path)
        doc_paths = _collect_template_docs(template_dir, include_github=include_github)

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


# ============================================================================
# Helper functions
# ============================================================================

_DOC_PATTERNS = [
    "*.md",
    "docs/**/*.md",
    "SECURITY.md",
    "LICENSE",
    "LICENSE.md",
    "SUPPORT.md",
]


def _find_template_dir(template_name: str, repo_path: Path) -> Path:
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


def _collect_template_docs(template_dir: Path, include_github: bool = False) -> List[Path]:
    """Collect documentation files from a template directory.

    Returns relative paths for markdown and common policy files, optionally
    including .github assets.
    """
    collected: List[Path] = []
    seen = set()

    patterns = list(_DOC_PATTERNS)
    if include_github:
        patterns.extend([".github/*.md", ".github/**/*.md"])

    for pattern in patterns:
        for item in template_dir.glob(pattern):
            if not item.is_file():
                continue

            rel_path = item.relative_to(template_dir)
            if not include_github and rel_path.parts and rel_path.parts[0] == ".github":
                continue
            if ".git" in rel_path.parts:
                continue
            if rel_path in seen:
                continue

            seen.add(rel_path)
            collected.append(rel_path)

    return sorted(collected, key=lambda p: str(p))

def _normalize_issue_path(issue_file_path: str, repo_path: Path) -> str:
    """Normalize an issue file path to relative path from current working directory.
    
    Args:
        issue_file_path: File path from validation issue (may be absolute or relative)
        repo_path: Repository root path (used to resolve relative paths)
        
    Returns:
        Normalized relative path from CWD as string
    """
    issue_path = Path(issue_file_path)
    
    # If it's relative, resolve it relative to repo_path first
    if not issue_path.is_absolute():
        issue_path = (repo_path / issue_path).resolve()
    
    # Make it relative to CWD
    try:
        return str(issue_path.relative_to(Path.cwd()))
    except ValueError:
        # If it can't be made relative to CWD, return absolute path
        return str(issue_path)


def _dedupe_issues(issues: list) -> list:
    """Remove duplicate issues keeping order."""
    seen = set()
    deduped = []
    for issue in issues:
        key = (
            issue.severity,
            issue.check_type,
            issue.file_path,
            issue.line_number,
            issue.message,
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(issue)
    return deduped


def _matches_target_file(issue_file_path: str, target_file: Path, repo_path: Path) -> bool:
    """Check if an issue file matches the target file.
    
    Args:
        issue_file_path: File path from validation issue
        target_file: Target file path (relative to repo_path)
        repo_path: Repository root path
        
    Returns:
        True if the issue file matches the target file
    """
    normalized = _normalize_issue_path(issue_file_path, repo_path)
    target_str = str(target_file)
    # Require exact relative path match to avoid accidental matches
    return normalized == target_str


def _print_summary_format(validator: DocsValidator, summary: dict, target_file: Optional[Path] = None, repo_path: Optional[Path] = None) -> None:
    """Print validation results in summary format.
    
    Args:
        validator: DocsValidator instance with validation results
        summary: Summary dictionary from validator.get_summary()
        target_file: Optional specific file to filter results for
        repo_path: Repository root path (needed for path normalization)
    """
    issues = _dedupe_issues(validator.validate_all())
    
    # Filter by target file if specified
    if target_file and repo_path:
        issues = [
            issue for issue in issues 
            if _matches_target_file(issue.file_path, target_file, repo_path)
        ]
    


    # Recalculate summary for filtered results
    errors = len([i for i in issues if i.severity == "ERROR"])
    warnings = len([i for i in issues if i.severity == "WARNING"])
    infos = len([i for i in issues if i.severity == "INFO"])
    
    console.print(f"[bold]Summary:[/bold]")
    console.print(f"  Total issues: {len(issues)}")
    console.print(f"  Errors: [bold red]{errors}[/bold red]")
    console.print(f"  Warnings: [bold yellow]{warnings}[/bold yellow]")
    console.print(f"  Infos: {infos}")
    _print_timings(validator)
    
    # Top issues by type
    by_type = {}
    for issue in issues:
        by_type.setdefault(issue.check_type, []).append(issue)
    
    if by_type:
        console.print(f"\n[bold]Top Issues:[/bold]")
        sorted_types = sorted(
            by_type.items(),
            key=lambda x: len(x[1]),
            reverse=True
        )[:5]
        
        for check_type, type_issues in sorted_types:
            count = len(type_issues)
            console.print(f"  {check_type}: {count}")


def _print_table_format(validator: DocsValidator, target_file: Optional[Path] = None, repo_path: Optional[Path] = None) -> None:
    """Print validation results in table format (one table per file).
    
    Args:
        validator: DocsValidator instance with validation results
        target_file: Optional specific file to filter results for
        repo_path: Repository root path (needed for path normalization)
    """
    by_file = validator.validate_by_file()
    # Dedupe within each file bucket
    for file_key, items in list(by_file.items()):
        by_file[file_key] = _dedupe_issues(items)
    
    # Filter by target file if specified
    if target_file and repo_path:
        filtered_by_file = {}
        for file_path, issues in by_file.items():
            if _matches_target_file(file_path, target_file, repo_path):
                filtered_by_file[file_path] = issues
        by_file = filtered_by_file
    
    if not by_file:
        console.print("[green]✅ No issues found![/green]")
        _print_timings(validator)
        return
    
    # Print one table per file
    for file_path in sorted(by_file.keys()):
        issues = by_file[file_path]
        rel_path = _normalize_issue_path(file_path, repo_path or Path.cwd())
        
        table = Table(title=f"[magenta]{rel_path}[/magenta]")
        table.add_column("Severity", style="cyan", width=12)
        table.add_column("Line", justify="right", width=6)
        table.add_column("Issue")
        
        for issue in issues:
            severity_color = {
                "ERROR": "bold red",
                "WARNING": "bold yellow",
                "INFO": "blue"
            }.get(issue.severity, "white")
            
            table.add_row(
                f"[{severity_color}]{issue.severity}[/{severity_color}]",
                str(issue.line_number or "-"),
                issue.message,
            )
        
        console.print(table)
        console.print()  # Blank line between tables

    _print_timings(validator)


def _print_detailed_format(validator: DocsValidator, target_file: Optional[Path] = None, repo_path: Optional[Path] = None) -> None:
    """Print validation results in detailed format.
    
    Args:
        validator: DocsValidator instance with validation results
        target_file: Optional specific file to filter results for
        repo_path: Repository root path (needed for path normalization)
    """
    by_file = validator.validate_by_file()
    # Dedupe within each file bucket
    for file_key, items in list(by_file.items()):
        by_file[file_key] = _dedupe_issues(items)
    
    # Filter by target file if specified
    if target_file and repo_path:
        filtered_by_file = {}
        for file_path, issues in by_file.items():
            if _matches_target_file(file_path, target_file, repo_path):
                filtered_by_file[file_path] = issues
        by_file = filtered_by_file
    
    if not by_file:
        console.print("[green]✅ No issues found![/green]")
        return
    
    for file_path in sorted(by_file.keys()):
        issues = by_file[file_path]
        rel_path = _normalize_issue_path(file_path, repo_path or Path.cwd())
        console.print(f"\n[bold cyan]{rel_path}[/bold cyan]")
        
        for issue in issues:
            severity_color = {
                "ERROR": "bold red",
                "WARNING": "bold yellow",
                "INFO": "blue"
            }.get(issue.severity, "white")
            
            line_str = f":{issue.line_number}" if issue.line_number else ""
            console.print(
                f"  [{severity_color}]{issue.severity}[/{severity_color}] "
                f"{issue.check_type}{line_str}"
            )
            console.print(f"    {issue.message}")

    _print_timings(validator)


def _print_timings(validator: DocsValidator) -> None:
    timings = getattr(validator, "timings", {}) or {}
    total = timings.pop("total", None)
    if not timings:
        return
    top = sorted(timings.items(), key=lambda x: x[1], reverse=True)[:3]
    total_val = total if total is not None else sum(val for _, val in top)
    console.print(
        "[dim]Timings (s): "
        + ", ".join(f"{name}={val:.3f}" for name, val in top)
        + f" | total={total_val:.3f}[/dim]"
    )


@docs_app.command()
def apply_validation(
    path: str = typer.Argument(
        ".",
        help="Path to repository"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview changes without writing to disk"
    ),
) -> None:
    """Apply template-specific validation rules to .chimera-lab/meta.json.
    
    Automatically adds a 'validation' section to meta.json based on the
    repository's template type. This enables template-aware validation
    for all cmr docs commands.
    """
    try:
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        meta_path = repo_path / ".chimera-lab" / "meta.json"
        
        if not meta_path.exists():
            console.print(
                f"[bold red]Error:[/bold red] "
                f".chimera-lab/meta.json not found at {repo_path}"
            )
            raise typer.Exit(1)
        
        console.print(
            f"\n✍️  [bold]Apply Validation Rules[/bold] - "
            f"{'[bold yellow]DRY-RUN[/bold yellow]' if dry_run else '[green]APPLY[/green]'}"
        )
        console.print(f"   Repository: {repo_path.name}")
        console.print(f"   Meta file: .chimera-lab/meta.json\n")
        
        # Apply validation rules
        changed = add_validation_to_meta(repo_path, dry_run=dry_run)
        
        if changed:
            console.print(
                "[bold green]✅ Validation rules added[/bold green] "
                "to .chimera-lab/meta.json"
            )
            if dry_run:
                console.print(
                    "[yellow]Run without --dry-run to apply changes[/yellow]"
                )
        else:
            console.print(
                "[blue]ℹ️ [/blue] Validation rules already up-to-date"
            )
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Helper Functions for Variable Substitution
# ============================================================================


def _load_org_config(repo_path: Path) -> Optional[OrgConfig]:
    """Load organization config.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        OrgConfig or None if not found
    """
    try:
        org_config_path = get_org_config_path(repo_path)
        if org_config_path and org_config_path.exists():
            import json
            data = json.loads(org_config_path.read_text())
            return OrgConfig.model_validate(data)
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Could not load org config: {e}")
    return None


def _load_repo_config(repo_path: Path) -> Optional[RepoConfig]:
    """Load repository config.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        RepoConfig or None if not found
    """
    try:
        repo_config_path = get_repo_config_path(repo_path)
        if repo_config_path and repo_config_path.exists():
            import json
            data = json.loads(repo_config_path.read_text())
            return RepoConfig.model_validate(data)
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Could not load repo config: {e}")
    return None


def _get_markdown_files(repo_path: Path, pattern: Optional[str] = None) -> List[Path]:
    """Get markdown files in repository.
    
    Args:
        repo_path: Path to repository
        pattern: Optional glob pattern to filter files
        
    Returns:
        List of markdown file paths
    """
    files = []
    
    # Common directories to skip
    skip_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", ".chimera-lab"}
    
    for md_file in repo_path.rglob("*.md"):
        # Skip if in excluded directory
        if any(part in skip_dirs for part in md_file.parts):
            continue
        
        # Apply pattern if provided
        if pattern and not fnmatch.fnmatch(str(md_file.relative_to(repo_path)), pattern):
            continue
        
        files.append(md_file)
    
    return sorted(files)


# ============================================================================
# Format Command Group (Variable Substitution)
# ============================================================================


format_app = typer.Typer(help="Apply variable substitution to documentation files")


@format_app.command()
def apply(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files (e.g., 'README.md', 'docs/*.md')"),
    backup: bool = typer.Option(True, "--backup/--no-backup", help="Create .bak files before modifying"),
    force: bool = typer.Option(False, "--force", "-f", help="Apply even if unresolved variables exist"),
) -> None:
    """Apply variable substitution to markdown files.
    
    Substitutes variables with values from org and repo configs:
    - {org.org_name} → Organization name
    - {repo.description} → Repository description
    - {org.contact_email} → Organization contact email
    
    Examples:
        cmr docs format apply
        cmr docs format apply --pattern "README.md"
        cmr docs format apply --pattern "docs/*.md" --no-backup
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            console.print("Run 'cmr config org init' to create organization config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Applying Variable Substitution[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        modified_count = 0
        skipped_count = 0
        error_count = 0
        total_resolved = 0
        total_unresolved = 0
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Substitute variables
                result = substitute_text(content, context)
                
                total_resolved += result.variables_resolved
                total_unresolved += result.variables_unresolved
                
                # Check if file would change
                if result.substituted_text == content:
                    skipped_count += 1
                    continue
                
                # Check for unresolved variables
                if result.variables_unresolved > 0 and not force:
                    console.print(
                        f"[yellow]⚠️  Skipped:[/yellow] {file_path.relative_to(repo_root)} "
                        f"({result.variables_unresolved} unresolved variables)"
                    )
                    for var in result.unresolved_variables:
                        console.print(f"    - {var.raw}")
                    skipped_count += 1
                    continue
                
                # Create backup if requested
                if backup:
                    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
                    backup_path.write_text(content)
                
                # Write modified content
                file_path.write_text(result.substituted_text)
                
                console.print(
                    f"[green]✔️  Modified:[/green] {file_path.relative_to(repo_root)} "
                    f"({result.variables_resolved} variables)"
                )
                modified_count += 1
            
            except Exception as e:
                console.print(
                    f"[bold red]✖️  Error:[/bold red] {file_path.relative_to(repo_root)}: {e}"
                )
                error_count += 1
        
        # Summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Modified: {modified_count}")
        console.print(f"  Skipped:  {skipped_count}")
        console.print(f"  Errors:   {error_count}")
        console.print(f"  Variables resolved: {total_resolved}")
        if total_unresolved > 0:
            console.print(f"  [yellow]Variables unresolved: {total_unresolved}[/yellow]")
        
        if error_count > 0:
            raise typer.Exit(1)
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@format_app.command()
def preview(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files"),
    show_changes: bool = typer.Option(True, "--changes/--no-changes", help="Show detailed changes"),
) -> None:
    """Preview variable substitution without modifying files.
    
    Shows what would change if 'apply' command were run.
    Useful for reviewing changes before applying them.
    
    Examples:
        cmr docs format preview
        cmr docs format preview --pattern "README.md"
        cmr docs format preview --no-changes
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Variable Substitution Preview[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        would_modify = 0
        would_skip = 0
        total_changes = 0
        total_unresolved = 0
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Substitute variables
                result = substitute_text(content, context)
                
                # Check if file would change
                if result.substituted_text == content:
                    would_skip += 1
                    continue
                
                would_modify += 1
                total_changes += result.variables_resolved
                total_unresolved += result.variables_unresolved
                
                console.print(
                    f"[cyan]📝 {file_path.relative_to(repo_root)}[/cyan]"
                )
                console.print(
                    f"   Variables: {result.variables_resolved} resolved, "
                    f"{result.variables_unresolved} unresolved"
                )
                
                if show_changes and result.variables_unresolved > 0:
                    console.print("   [yellow]Unresolved:[/yellow]")
                    for var in result.unresolved_variables:
                        console.print(f"     - {var.raw}")
                
                console.print()
            
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {file_path.relative_to(repo_root)}: {e}")
        
        # Summary
        console.print(f"[bold]Preview Summary:[/bold]")
        console.print(f"  Would modify: {would_modify} files")
        console.print(f"  Would skip:   {would_skip} files")
        console.print(f"  Total changes: {total_changes} variables")
        if total_unresolved > 0:
            console.print(f"  [yellow]Total unresolved: {total_unresolved} variables[/yellow]")
            console.print("\n[yellow]💡 Use --force with 'apply' to proceed with unresolved variables[/yellow]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@format_app.command()
def validate(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files"),
    strict: bool = typer.Option(False, "--strict", help="Exit with error if any undefined variables found"),
) -> None:
    """Validate variables in markdown files without modifying them.
    
    Checks that all variables can be resolved from configs.
    Reports undefined variables and invalid syntax.
    
    Examples:
        cmr docs format validate
        cmr docs format validate --pattern "docs/*.md"
        cmr docs format validate --strict
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Validating Variables[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        files_with_issues = 0
        total_variables = 0
        total_undefined = 0
        all_undefined = set()
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Find and validate variables
                result = substitute_text(content, context)
                
                total_variables += result.variables_found
                
                if result.variables_unresolved > 0:
                    files_with_issues += 1
                    total_undefined += result.variables_unresolved
                    
                    console.print(f"[yellow]⚠️  {file_path.relative_to(repo_root)}[/yellow]")
                    console.print(f"   Undefined variables: {result.variables_unresolved}")
                    
                    for var in result.unresolved_variables:
                        all_undefined.add(f"{var.scope.value}.{var.path}")
                        console.print(f"     - {var.raw}")
                    
                    console.print()
            
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {file_path.relative_to(repo_root)}: {e}")
                files_with_issues += 1
        
        # Summary
        console.print(f"[bold]Validation Summary:[/bold]")
        console.print(f"  Files checked: {len(files_to_process)}")
        console.print(f"  Files with issues: {files_with_issues}")
        console.print(f"  Total variables: {total_variables}")
        console.print(f"  Undefined variables: {total_undefined}")
        
        if all_undefined:
            console.print(f"\n[yellow]Undefined variable paths:[/yellow]")
            for path in sorted(all_undefined):
                console.print(f"  - {path}")
        
        if files_with_issues == 0:
            console.print("\n[green]✅ All variables are valid[/green]")
        elif strict:
            console.print("\n[bold red]❌ Validation failed (--strict mode)[/bold red]")
            raise typer.Exit(1)
        else:
            console.print("\n[yellow]⚠️  Some variables are undefined[/yellow]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Register format command group
# ============================================================================

docs_app.add_typer(format_app, name="format")


# Export as 'docs' for CLI
docs = docs_app
