"""Shared rendering helpers for CLI output.

Provides consistent Rich table and JSON formatting across commands.
Extracts formatting logic from command modules to support testability
and reuse.
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path

from rich.console import Console
from rich.table import Table

from cmrlab.types.repository import RepoModel
from cmrlab.types.service_models import (
    MarkdownStructureReport,
    FileHeaderReport,
    TemplateDetectionResult,
)
from cmrlab.utils.console import console


# ============================================================================
# Repository Rendering
# ============================================================================

def render_repos_table(repos: List[RepoModel], title: str = "Repositories") -> None:
    """Render repositories as a Rich table.
    
    Args:
        repos: List of repositories to display
        title: Table title
    """
    table = Table(title=title)
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Template", style="magenta")
    table.add_column("Level", style="green", justify="right")
    table.add_column("Path", style="dim")
    
    for repo in repos:
        table.add_row(
            repo.name,
            repo.template or "—",
            str(repo.level),
            repo.path
        )
    
    console.print(table)


def render_repos_json(repos: List[RepoModel]) -> None:
    """Render repositories as JSON.
    
    Args:
        repos: List of repositories to display
    """
    output_data: List[Dict[str, Any]] = [
        {
            "name": repo.name,
            "template": repo.template,
            "level": repo.level,
            "path": repo.path,
            "parent": repo.parent,
            "is_template": repo.is_template,
            "is_planned": repo.is_planned,
        }
        for repo in repos
    ]
    
    console.print(json.dumps(output_data, indent=2))


def render_topic_repos_table(
    repos: List[RepoModel],
    metadata_loader: Optional[callable] = None
) -> None:
    """Render topic repositories as a hierarchical Rich table.
    
    Args:
        repos: List of topic repositories
        metadata_loader: Optional function to load metadata for each repo
    """
    table = Table(title="Topic Repositories")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Level", style="green", justify="right")
    table.add_column("Parent", style="yellow")
    table.add_column("Description", style="dim")
    
    for repo in sorted(repos, key=lambda r: (r.level, r.name)):
        # Load metadata if loader provided
        description = ""
        if metadata_loader:
            repo_path = Path(repo.path)
            metadata = metadata_loader(repo_path)
            description = metadata.get("description", "") if metadata else ""
        
        # Truncate long descriptions
        if len(description) > 40:
            description = description[:37] + "…"
        
        # Add hierarchy indentation
        indent = "  " * repo.level if repo.level > 0 else ""
        display_name = f"{indent}{repo.name}"
        
        table.add_row(
            display_name,
            str(repo.level),
            repo.parent or "—",
            description
        )
    
    console.print(table)


def render_topic_repos_json(
    repos: List[RepoModel],
    metadata_loader: Optional[callable] = None
) -> None:
    """Render topic repositories as JSON with metadata.
    
    Args:
        repos: List of topic repositories
        metadata_loader: Optional function to load metadata for each repo
    """
    output_data: List[Dict[str, Any]] = []
    
    for repo in sorted(repos, key=lambda r: (r.level, r.name)):
        repo_dict: Dict[str, Any] = {
            "name": repo.name,
            "level": repo.level,
            "path": repo.path,
            "parent": repo.parent or None,
            "is_template": repo.is_template,
        }
        
        if metadata_loader:
            repo_path = Path(repo.path)
            metadata = metadata_loader(repo_path)
            if metadata:
                repo_dict["metadata"] = metadata
        
        output_data.append(repo_dict)
    
    console.print(json.dumps(output_data, indent=2))


# ============================================================================
# Validation Report Rendering
# ============================================================================

def render_markdown_structure_report(report: MarkdownStructureReport) -> None:
    """Render markdown structure validation report.
    
    Args:
        report: MarkdownStructureReport to display
    """
    console.print(f"\n[bold]Markdown Structure Validation[/bold]")
    console.print(f"Template files: {report.template_count}")
    console.print(f"Repository files: {report.repo_count}")
    
    if report.missing:
        console.print(f"\n[yellow]Missing files ({len(report.missing)}):[/yellow]")
        for file in report.missing:
            console.print(f"  - {file}")
    else:
        console.print(f"\n[green]✓ All template files present[/green]")
    
    if report.extra:
        console.print(f"\n[cyan]Extra files ({len(report.extra)}):[/cyan]")
        for file in report.extra:
            console.print(f"  - {file}")
    
    if report.matching:
        console.print(f"\n[dim]Matching files: {len(report.matching)}[/dim]")


def render_file_header_report(report: FileHeaderReport) -> None:
    """Render file header validation report.
    
    Args:
        report: FileHeaderReport to display
    """
    if report.is_valid:
        console.print(f"[green]✓[/green] {report.file_path}")
    else:
        console.print(f"[yellow]⚠[/yellow] {report.file_path}")
        console.print(f"  Missing headers:")
        for header in report.missing_headers:
            console.print(f"    - {header}")


def render_template_detection_result(result: TemplateDetectionResult) -> None:
    """Render template detection result.
    
    Args:
        result: TemplateDetectionResult to display
    """
    if result.detected:
        console.print(f"[green]✓ Template detected:[/green] {result.template_name}")
        console.print(f"  Method: {result.detection_method}")
        console.print(f"  Confidence: {result.confidence}")
    else:
        console.print("[yellow]⚠ Template not detected[/yellow]")


# ============================================================================
# Progress and Status Messages
# ============================================================================

def print_success(message: str) -> None:
    """Print success message with green styling.
    
    Args:
        message: Success message to display
    """
    console.print(f"[bold green]✓ {message}[/bold green]")


def print_warning(message: str) -> None:
    """Print warning message with yellow styling.
    
    Args:
        message: Warning message to display
    """
    console.print(f"[yellow]⚠ {message}[/yellow]")


def print_error(message: str) -> None:
    """Print error message with red styling.
    
    Args:
        message: Error message to display
    """
    console.print(f"[bold red]✗ {message}[/bold red]")


def print_info(message: str) -> None:
    """Print info message with blue styling.
    
    Args:
        message: Info message to display
    """
    console.print(f"[cyan]ℹ {message}[/cyan]")
