"""Documentation management commands (unified structure).

This module provides unified documentation management:
- docs check/fix - Documentation quality control
- docs agents/ - AI agent documents (moved from top-level)
- docs knowledge/ - Knowledge base documents (moved from top-level)  
- docs prompts/ - Prompt template documents (moved from top-level)
- docs templates/ - Template-based documentation operations
"""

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
from cmrlab.core.file_filter import get_markdown_files
from cmrlab.utils.console import console, require_org_path
from cmrlab.utils.patterns import get_docs_default_pattern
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


# ============================================================================
# Main docs app (parent group)
# ============================================================================
docs = typer.Typer(help="Unified documentation management", no_args_is_help=True)

# Import subgroups from their respective modules
from cmrlab.commands.agents import app as agents_app
from cmrlab.commands.prompts import app as prompts_app
from cmrlab.commands.knowledge import app as knowledge_app

# Add subgroups to docs
docs.add_typer(agents_app, name="agents")
docs.add_typer(knowledge_app, name="knowledge")
docs.add_typer(prompts_app, name="prompts")

# templates_app will be added at the end of this file after it's defined

# ============================================================================
# Documentation Files Listing
# ============================================================================

@docs.command("list")
def list_docs(
    path: str = typer.Argument(
        ".",
        help="Path to repository to scan for documentation files"
    ),
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format: table (default) or json"
    ),
) -> None:
    """List all documentation files in the repository.
    
    Scans the repository for markdown files (.md) including:
    - README.md and other documentation files
    - Files in docs/, .github/, and other directories
    - Policy files (CODE_OF_CONDUCT.md, LICENSE, etc.)
    
    Respects .gitignore rules and excludes common directories like node_modules, .git, etc.
    """
    try:
        from pathlib import Path
        from rich.table import Table
        import json
        
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        if not repo_path.is_dir():
            console.print(f"[bold red]Error:[/bold red] Not a directory: {path}")
            raise typer.Exit(1)
        
        # Get all markdown files
        md_files = get_markdown_files(repo_path)
        
        if not md_files:
            console.print(f"[yellow]No documentation files found in {repo_path}[/yellow]")
            return
        
        # Sort files for consistent output
        md_files.sort()
        
        if format == "json":
            # Output as JSON
            files_data = [
                {
                    "name": f.name,
                    "path": str(f.relative_to(repo_path)),
                    "size": f.stat().st_size if f.exists() else 0,
                }
                for f in md_files
            ]
            console.print(json.dumps(files_data, indent=2))
        else:
            # Output as table
            table = Table(title=f"Documentation Files in {repo_path.name}")
            table.add_column("File", style="cyan", no_wrap=False)
            table.add_column("Path", style="magenta", no_wrap=False)
            table.add_column("Size", style="green", justify="right")
            
            for f in md_files:
                rel_path = f.relative_to(repo_path)
                size_kb = f.stat().st_size / 1024 if f.exists() else 0
                size_str = f"{size_kb:.1f} KB" if size_kb > 0 else "0 KB"
                
                table.add_row(
                    f.name,
                    str(rel_path.parent) if rel_path.parent != Path(".") else ".",
                    size_str
                )
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(md_files)} documentation files")
    
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Quality Control Commands (check, fix)
# ============================================================================

@docs.command()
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
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show files being checked"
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
        
        # Print header
        console.print(f"\n📋 [bold]Documentation Check[/bold]")
        console.print(f"   Path: {_relpath(repo_path)}")
        
        # Get markdown files before running validation to show them
        md_files = get_markdown_files(repo_path)
        
        if verbose:
            console.print(f"\n[bold]Files to check:[/bold] {len(md_files)} markdown files\n")
            for md_file in md_files:
                rel_path = md_file.relative_to(repo_path)
                console.print(f"  [dim]→[/dim] {rel_path}")
            console.print()
        
        # Run validation
        validator = DocsValidator(repo_path)
        summary = validator.get_summary()
        
        console.print(f"   Template: [cyan]{summary['template']}[/cyan]")
        console.print(f"   Files checked: [yellow]{len(md_files)}[/yellow]\n")
        
        # Print results by format
        if format == "table" or format == "detailed":
            # Print issues
            all_issues = validator.validate_all()
            if target_file:
                all_issues = [
                    issue for issue in all_issues 
                    if issue.file_path and target_file in Path(issue.file_path).parts
                ]
            
            if all_issues:
                from rich.table import Table
                table = Table(title="Documentation Issues")
                table.add_column("File", style="cyan")
                table.add_column("Line", style="yellow")
                table.add_column("Severity", style="magenta")
                table.add_column("Message")
                
                for issue in all_issues[:50]:  # Limit to 50 issues
                    table.add_row(
                        str(issue.file_path) if issue.file_path else "",
                        str(issue.line_number) if issue.line_number else "",
                        issue.severity,
                        issue.message
                    )
                console.print(table)
            else:
                console.print("[green]✓ No issues found[/green]")
        else:  # summary
            console.print(f"Template: {summary['template']}")
            console.print(f"Files checked: {summary.get('files_checked', 0)}")
            console.print(f"Total issues: {summary.get('total_issues', 0)}")
        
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


@docs.command()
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
    pattern: Optional[str] = typer.Option(
        None,
        "--pattern",
        help="Glob pattern for markdown files to fix (default: from settings.json or **/*.md)"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show files being processed"
    ),
) -> None:
    """Fix common documentation issues (auto-correction).
    
    Automatically corrects:
    - Missing emoji prefixes on headers and links
    - Trailing whitespace
    - Inconsistent list markers
    - Table of Contents (auto-generates if enabled)
    
    Use --dry-run to preview changes without applying them.
    Uses configurable patterns from settings.json for file discovery.
    """
    try:
        resolved_path = Path(path).resolve()
        
        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        repo_path = resolved_path if resolved_path.is_dir() else resolved_path.parent
        
        # Use configurable pattern if not specified
        if pattern is None:
            pattern = get_docs_default_pattern(repo_path)
            raise typer.Exit(1)
        
        # If path is a file, use its parent directory as repo root
        # If path is a directory, use it directly
        repo_path = resolved_path.parent if resolved_path.is_file() else resolved_path
        
        # Print header
        console.print(
            f"\n🔧 [bold]Auto-Fix Documentation[/bold] - "
            f"{'[bold yellow]DRY-RUN[/bold yellow]' if dry_run else '[green]APPLY[/green]'}"
        )
        console.print(f"   Path: {_relpath(repo_path)}")
        console.print(f"   Pattern: {pattern}")
        
        # Get markdown files before fixing to show them
        if verbose:
            md_files = get_markdown_files(repo_path)
            console.print(f"\n[bold]Files to process:[/bold] {len(md_files)} markdown files\n")
            for md_file in md_files:
                rel_path = md_file.relative_to(repo_path)
                console.print(f"  [dim]→[/dim] {rel_path}")
            console.print()
        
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
    """Get markdown files in repository using configurable patterns.
    
    Args:
        repo_path: Path to repository
        pattern: Optional glob pattern to filter files (overrides default)
        
    Returns:
        List of markdown file paths
    """
    files = []
    
    # Common directories to skip
    skip_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", ".chimera-lab"}
    
    # Use configurable pattern if none provided
    if pattern is None:
        pattern = get_docs_default_pattern(repo_path)
    
    # Use rglob with the pattern
    for md_file in repo_path.glob(pattern):
        # Skip if not a file
        if not md_file.is_file():
            continue
            
        # Skip if in excluded directory
        if any(part in skip_dirs for part in md_file.parts):
            continue
        
        files.append(md_file)
    
    return sorted(files)


# ============================================================================
# Templates Subgroup (Template-based documentation operations)
# ============================================================================

templates_app = typer.Typer(help="Template-based documentation operations")


@templates_app.command(name="format")
def templates_format(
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


@templates_app.command()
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


@templates_app.command()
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


@templates_app.command(name="apply-rules")
def apply_template_rules(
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
    
    Examples:
        cmr docs templates apply-rules
        cmr docs templates apply-rules --dry-run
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
# Register templates subgroup to docs
# ============================================================================

docs.add_typer(templates_app, name="templates")
