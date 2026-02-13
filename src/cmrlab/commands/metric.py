"""Metrics commands for organization analytics.

Three-level command structure: cmr utils metric {object} {type}
- cmr utils metric template count - Basic template usage counts
- cmr utils metric template distribution - Template distribution statistics
- cmr utils metric repo overview - Repository overview stats
- cmr utils metric repo levels - Distribution by hierarchy level
- cmr utils metric repo templates - Distribution by template type
- cmr utils metric docs overview - Documentation overview counts
- cmr utils metric docs coverage - Files by directory
- cmr utils metric agents overview - Agent file overview
- cmr utils metric agents list - List all agent files

Note: For visual graph generation, use 'cmr utils graph' commands.
"""

from enum import Enum
from json import dumps
from pathlib import Path
from typing import Any, Dict, Optional
from collections import defaultdict

import typer
from rich.table import Table

from cmrlab.core.path_resolver import PathResolver
from cmrlab.services.org_service import OrgService
from cmrlab.core.file_filter import get_markdown_files
from cmrlab.utils.console import console


class MetricOutputFormat(str, Enum):
    """Output format options for metric commands."""
    table = "table"
    json = "json"


# ============================================================================
# Template Metric Commands
# ============================================================================

class TemplateMetric(typer.Typer):
    """Template-related statistical metrics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register type commands
        self.command(name="count")(self.count)
        self.command(name="distribution")(self.distribution)
    
    def count(
        self,
        output: MetricOutputFormat = MetricOutputFormat.table,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path (default: docs/metrics/template-count.json for json format)")
    ) -> None:
        """Show basic template usage counts.
        
        Displays simple count of total repositories, template repositories,
        and planned repositories.
        
        Args:
            output: Output format (table or json)
            output_file: Output file path (auto-saves json to docs/metrics/)
        """
        stats = self.org_service.get_org_stats()
        
        if output == MetricOutputFormat.json:
            result = {
                "total_repos": stats.total_repos,
                "template_repos": stats.template_repos,
                "planned_repos": stats.planned_repos
            }
            json_output = dumps(result, indent=2)
            
            # Set default output path for json
            if output_file is None:
                repo_root = PathResolver.get_repo_path() or Path.cwd()
                output_file = repo_root / "docs" / "metrics" / "template-count.json"
                output_file.parent.mkdir(parents=True, exist_ok=True)
            
            if output_file:
                output_file.write_text(json_output)
                console.print(f"[green]Metrics saved to:[/green] {output_file}")
            else:
                console.print(json_output)
        else:
            table = Table(title=":bar_chart: Template Count Statistics")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="magenta", justify="right")
            
            table.add_row("Total Repositories", str(stats.total_repos))
            table.add_row("Template Repositories", str(stats.template_repos))
            table.add_row("Planned Repositories", str(stats.planned_repos))
            
            console.print(table)
    
    def distribution(
        self,
        output: MetricOutputFormat = MetricOutputFormat.table,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path (default: docs/metrics/template-distribution.json for json format)")
    ) -> None:
        """Show template distribution statistics across repositories.
        
        Displays counts of repositories by template type, including totals
        for template repositories and planned repositories.
        
        Args:
            output: Output format (table or json)
            output_file: Output file path (auto-saves json to docs/metrics/)
        """
        stats = self.org_service.get_org_stats()
        
        if output == MetricOutputFormat.json:
            result = {
                "total_repos": stats.total_repos,
                "template_repos": stats.template_repos,
                "planned_repos": stats.planned_repos,
                "by_template": stats.by_template
            }
            json_output = dumps(result, indent=2)
            
            # Set default output path for json
            if output_file is None:
                repo_root = PathResolver.get_repo_path() or Path.cwd()
                output_file = repo_root / "docs" / "metrics" / "template-distribution.json"
                output_file.parent.mkdir(parents=True, exist_ok=True)
            
            if output_file:
                output_file.write_text(json_output)
                console.print(f"[green]Metrics saved to:[/green] {output_file}")
            else:
                console.print(json_output)
        else:
            table = Table(title=":bar_chart: Template Distribution")
            table.add_column("Template", style="cyan")
            table.add_column("Count", style="magenta", justify="right")
            
            for template, count in sorted(stats.by_template.items()):
                table.add_row(template, str(count))
            
            # Add separator and summary rows
            table.add_row("", "", end_section=True)
            table.add_row("[bold]Total Repositories[/bold]", f"[bold]{stats.total_repos}[/bold]")
            table.add_row("Template Repositories", str(stats.template_repos))
            table.add_row("Planned Repositories", str(stats.planned_repos))
            
            console.print(table)


# ============================================================================
# Repository Metric Commands
# ============================================================================

class RepoMetric(typer.Typer):
    """Repository-related statistical metrics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register type commands
        self.command(name="overview")(self.overview)
        self.command(name="levels")(self.levels)
        self.command(name="templates")(self.templates)
    
    def overview(
        self,
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show repository overview metrics.
        
        Displays high-level repository counts and statistics including
        hierarchy levels and template types.
        
        Args:
            output: Output format (table or json)
        """
        stats = self.org_service.get_org_stats()
        
        if output == MetricOutputFormat.json:
            result = {
                "total_repos": stats.total_repos,
                "template_repos": stats.template_repos,
                "planned_repos": stats.planned_repos,
                "hierarchy_levels": len(stats.by_level),
                "template_types": len(stats.by_template)
            }
            console.print(dumps(result, indent=2))
        else:
            table = Table(title=":card_file_box: Repository Overview")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="magenta", justify="right")
            
            table.add_row("Total Repositories", str(stats.total_repos))
            table.add_row("Template Repositories", str(stats.template_repos))
            table.add_row("Planned Repositories", str(stats.planned_repos))
            table.add_row("Hierarchy Levels", str(len(stats.by_level)))
            table.add_row("Template Types", str(len(stats.by_template)))
            
            console.print(table)
    
    def levels(
        self,
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show distribution by hierarchy level.
        
        Displays detailed breakdown of repositories by their position
        in the organization hierarchy.
        
        Args:
            output: Output format (table or json)
        """
        stats = self.org_service.get_org_stats()
        
        if output == MetricOutputFormat.json:
            result = {
                "by_level": {str(k): v for k, v in stats.by_level.items()},
                "total_levels": len(stats.by_level)
            }
            console.print(dumps(result, indent=2))
        else:
            table = Table(title=":bar_chart: Distribution by Hierarchy Level")
            table.add_column("Level", style="cyan", justify="right")
            table.add_column("Count", style="magenta", justify="right")
            
            for level in sorted(stats.by_level.keys()):
                count = stats.by_level[level]
                table.add_row(str(level), str(count))
            
            console.print(table)
    
    def templates(
        self,
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show distribution by template type.
        
        Displays detailed breakdown of repositories by their template type.
        
        Args:
            output: Output format (table or json)
        """
        stats = self.org_service.get_org_stats()
        
        if output == MetricOutputFormat.json:
            result = {
                "by_template": stats.by_template,
                "total_types": len(stats.by_template)
            }
            console.print(dumps(result, indent=2))
        else:
            table = Table(title=":bar_chart: Distribution by Template Type")
            table.add_column("Template", style="cyan")
            table.add_column("Count", style="magenta", justify="right")
            
            for template, count in sorted(stats.by_template.items()):
                table.add_row(template, str(count))
            
            console.print(table)


# ============================================================================
# Documentation Metric Commands
# ============================================================================

class DocsMetric(typer.Typer):
    """Documentation-related statistical metrics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register type commands
        self.command(name="overview")(self.overview)
        self.command(name="coverage")(self.coverage)
    
    def overview(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show documentation overview metrics.
        
        Displays basic counts of markdown files and directories.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (table or json)
        """
        if repo_path is None:
            repo_path = Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Get all markdown files
        md_files = get_markdown_files(repo_path)
        
        # Group by directory
        dir_counts: Dict[str, int] = defaultdict(int)
        for file in md_files:
            try:
                rel_path = file.relative_to(repo_path)
                dir_path = str(rel_path.parent) if rel_path.parent != Path('.') else '.'
                dir_counts[dir_path] += 1
            except ValueError:
                continue
        
        if output == MetricOutputFormat.json:
            result = {
                "total_files": len(md_files),
                "directories": len(dir_counts)
            }
            console.print(dumps(result, indent=2))
        else:
            table = Table(title=":books: Documentation Overview")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="magenta", justify="right")
            
            table.add_row("Total Markdown Files", str(len(md_files)))
            table.add_row("Directories with Docs", str(len(dir_counts)))
            
            console.print(table)
    
    def coverage(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show documentation coverage by directory.
        
        Displays counts of markdown files by directory, showing detailed
        breakdown of documentation distribution.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (table or json)
        """
        if repo_path is None:
            repo_path = Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Get all markdown files
        md_files = get_markdown_files(repo_path)
        
        # Group by directory
        dir_counts: Dict[str, int] = defaultdict(int)
        for file in md_files:
            try:
                rel_path = file.relative_to(repo_path)
                dir_path = str(rel_path.parent) if rel_path.parent != Path('.') else '.'
                dir_counts[dir_path] += 1
            except ValueError:
                continue
        
        if output == MetricOutputFormat.json:
            result = {
                "total_files": len(md_files),
                "directories": len(dir_counts),
                "by_directory": dict(dir_counts)
            }
            console.print(dumps(result, indent=2))
        else:
            if not dir_counts:
                console.print("[yellow]No markdown files found[/yellow]")
                return
            
            table = Table(title=":bar_chart: Documentation Coverage by Directory")
            table.add_column("Directory", style="cyan")
            table.add_column("Files", style="magenta", justify="right")
            
            # Sort by count (descending), then by path
            for dir_path, count in sorted(dir_counts.items(), key=lambda x: (-x[1], x[0])):
                table.add_row(dir_path, str(count))
            
            # Add summary
            table.add_row("", "", end_section=True)
            table.add_row("[bold]Total Files[/bold]", f"[bold]{len(md_files)}[/bold]")
            
            console.print(table)


# ============================================================================
# Agents Metric Commands
# ============================================================================

class AgentsMetric(typer.Typer):
    """Agent-related statistical metrics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register type commands
        self.command(name="overview")(self.overview)
        self.command(name="list")(self.list)
    
    def overview(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """Show agent overview metrics.
        
        Displays basic counts of agent files and directory status.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (table or json)
        """
        if repo_path is None:
            repo_path = Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Look for agent files in .github/agents/
        agents_dir = repo_path / ".github" / "agents"
        
        if not agents_dir.exists():
            if output == MetricOutputFormat.json:
                console.print(dumps({"total_agents": 0, "agents_dir_exists": False}, indent=2))
            else:
                console.print("[yellow]No .github/agents/ directory found[/yellow]")
            return
        
        # Get all .md files in agents directory
        agent_files = list(agents_dir.glob("*.md"))
        agent_count = len(agent_files)
        
        if output == MetricOutputFormat.json:
            result = {
                "total_agents": agent_count,
                "agents_dir_exists": True
            }
            console.print(dumps(result, indent=2))
        else:
            table = Table(title=":robot: Agent Overview")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="magenta", justify="right")
            
            table.add_row("Total Agent Files", str(agent_count))
            table.add_row("Agents Directory", str(agents_dir.relative_to(repo_path)))
            
            console.print(table)
    
    def list(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: MetricOutputFormat = MetricOutputFormat.table
    ) -> None:
        """List all agent files.
        
        Displays detailed list of agent files by status and provides overview
        of agent organization.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (table or json)
        """
        if repo_path is None:
            repo_path = Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Look for agent files in .github/agents/
        agents_dir = repo_path / ".github" / "agents"
        
        if not agents_dir.exists():
            if output == MetricOutputFormat.json:
                console.print(dumps({"total_agents": 0, "agents": []}, indent=2))
            else:
                console.print("[yellow]No .github/agents/ directory found[/yellow]")
            return
        
        # Get all .md files in agents directory
        agent_files = list(agents_dir.glob("*.md"))
        
        if output == MetricOutputFormat.json:
            result = {
                "total_agents": len(agent_files),
                "agents": [f.name for f in agent_files]
            }
            console.print(dumps(result, indent=2))
        else:
            if not agent_files:
                console.print("[yellow]No agent files found in .github/agents/[/yellow]")
                return
            
            table = Table(title=":robot: Agent Files")
            table.add_column("Agent", style="cyan")
            
            for agent_file in sorted(agent_files):
                table.add_row(agent_file.name)
            
            console.print(table)


# ============================================================================
# Main Metric Command Group
# ============================================================================

class Metric(typer.Typer):
    """Statistical metrics and counts for organization analytics.
    
    Three-level structure: cmr utils metric {object} {type}
    Objects: template, repo, docs, agents
    Each object has specific metric types available.
    """
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register object subgroups
        self.add_typer(
            TemplateMetric(
                name="template",
                help="Template-related statistical metrics"
            ),
            name="template"
        )
        self.add_typer(
            RepoMetric(
                name="repo",
                help="Repository-related statistical metrics"
            ),
            name="repo"
        )
        self.add_typer(
            DocsMetric(
                name="docs",
                help="Documentation-related statistical metrics"
            ),
            name="docs"
        )
        self.add_typer(
            AgentsMetric(
                name="agents",
                help="Agent-related statistical metrics"
            ),
            name="agents"
        )


# ============================================================================
# Module Export
# ============================================================================

# Create instance for CLI registration
metric = Metric(
    name="metric",
    invoke_without_command=True,
    no_args_is_help=True,
    help="Statistical metrics and counts"
)
