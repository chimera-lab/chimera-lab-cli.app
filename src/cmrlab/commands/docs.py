"""Documentation validation commands (refactored with template-aware validators)."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.utils.fixers import DocsFixerOrchestrator
from cmrlab.utils.template_rules import add_validation_to_meta, apply_validation_to_all_repos


console = Console()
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
        "summary",
        "--format",
        help="Output format: summary, table, or detailed"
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
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        # Run validation
        validator = DocsValidator(repo_path)
        summary = validator.get_summary()
        
        # Print header
        console.print(
            f"\n📋 [bold]Documentation Check[/bold] - "
            f"[cyan]{summary['template']}[/cyan]"
        )
        console.print(f"   Path: {repo_path}\n")
        
        # Print results by format
        if format == "table":
            _print_table_format(validator)
        elif format == "detailed":
            _print_detailed_format(validator)
        else:  # summary
            _print_summary_format(validator, summary)
        
        # Exit code
        if validator.has_errors():
            console.print(
                "\n[bold red]❌ Validation failed[/bold red] - "
                f"{summary['errors']} error(s) found"
            )
            raise typer.Exit(1)
        elif validator.has_warnings() and strict:
            console.print(
                "\n[bold yellow]⚠️ Validation failed (strict mode)[/bold yellow] - "
                f"{summary['warnings']} warning(s) found"
            )
            raise typer.Exit(1)
        else:
            console.print(
                f"\n[bold green]✅ Validation passed[/bold green] - "
                f"{summary['total']} issue(s) found"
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
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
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
        console.print(f"   Path: {repo_path}")
        console.print(f"   Pattern: {pattern}\n")
        
        # Print results per file
        files_with_fixes = 0
        for summary in summaries:
            if summary.total_fixes > 0:
                files_with_fixes += 1
                status = "✓" if not summary.has_errors() else "✗"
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


# ============================================================================
# Helper functions for output formatting
# ============================================================================

def _print_summary_format(validator: DocsValidator, summary: dict) -> None:
    """Print validation results in summary format."""
    console.print(f"[bold]Summary:[/bold]")
    console.print(f"  Total issues: {summary['total']}")
    console.print(f"  Errors: [bold red]{summary['errors']}[/bold red]")
    console.print(f"  Warnings: [bold yellow]{summary['warnings']}[/bold yellow]")
    console.print(f"  Files affected: {summary['files_with_issues']}")
    
    # Top issues
    by_type = validator.validate_by_type()
    if by_type:
        console.print(f"\n[bold]Top Issues:[/bold]")
        sorted_types = sorted(
            by_type.items(),
            key=lambda x: len(x[1]),
            reverse=True
        )[:5]
        
        for check_type, issues in sorted_types:
            count = len(issues)
            console.print(f"  {check_type}: {count}")


def _print_table_format(validator: DocsValidator) -> None:
    """Print validation results in table format."""
    issues = validator.validate_all()
    
    if not issues:
        console.print("[green]✅ No issues found![/green]")
        return
    
    table = Table(title="Validation Issues")
    table.add_column("Severity", style="cyan", width=10)
    table.add_column("File", style="magenta", width=25)
    table.add_column("Line", justify="right", width=6)
    table.add_column("Issue", width=50)
    
    for issue in issues[:20]:  # Limit to first 20
        severity_color = {
            "ERROR": "bold red",
            "WARNING": "bold yellow",
            "INFO": "blue"
        }.get(issue.severity, "white")
        
        console.print(
            table if not hasattr(table, "_rendered") else "",
            end=""
        )
        
        table.add_row(
            f"[{severity_color}]{issue.severity}[/{severity_color}]",
            issue.file_path[:24],
            str(issue.line_number or "-"),
            issue.message[:45] + ("..." if len(issue.message) > 45 else ""),
        )
    
    console.print(table)
    
    if len(issues) > 20:
        console.print(f"\n... and {len(issues) - 20} more issues")


def _print_detailed_format(validator: DocsValidator) -> None:
    """Print validation results in detailed format."""
    by_file = validator.validate_by_file()
    
    if not by_file:
        console.print("[green]✅ No issues found![/green]")
        return
    
    for file_path in sorted(by_file.keys()):
        issues = by_file[file_path]
        console.print(f"\n[bold cyan]{file_path}[/bold cyan]")
        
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


# Export as 'docs' for CLI
docs = docs_app
