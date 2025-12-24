"""Organization management commands."""

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional
from enum import Enum

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import track

from cmrlab.walker import Walker
from cmrlab.types.repository import RepoModel
from cmrlab.utils import (
    require_org_path,
    load_repo_metadata,
    filter_repos_by_pattern,
    print_error,
    print_success,
    print_warning,
)


console = Console()


class OutputFormat(str, Enum):
    """Output format options."""
    table = "table"
    json = "json"


class Org(typer.Typer):
    """Manage organization repositories."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default() -> None:  # type: ignore[reportUnusedFunction]
            """List and manage organization repositories."""

        @self.command()
        def list(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table or json)"
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List all repositories in the organization.

            Displays all repositories discovered via Walker, including their names,
            paths, template types, and hierarchy levels. Supports table and JSON output.
            """
            try:
                org_path = require_org_path()

                repos = Walker.get_repos()
                if not repos:
                    console.print("[yellow]No repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    self._output_json(repos)
                else:
                    self._output_table(repos)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def topic(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table or json)"
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List topic repositories with hierarchy and metadata.

            Displays all repositories ending with .topic, organized hierarchically.
            Includes parent relationships and metadata from .chimera-lab/meta.json when available.
            """
            try:
                org_path = require_org_path()

                repos = Walker.get_repos()
                topic_repos = [r for r in repos if r.name.endswith(".topic")]

                if not topic_repos:
                    console.print("[yellow]No topic repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    self._output_topic_json(topic_repos, org_path)
                else:
                    self._output_topic_table(topic_repos, org_path)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def projects(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table or json)"
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List project repositories with hierarchy and metadata.

            Displays all repositories ending with .project, organized hierarchically.
            Includes parent relationships and metadata from .chimera-lab/meta.json when available.
            """
            try:
                org_path = require_org_path()

                repos = Walker.get_repos()
                project_repos = [r for r in repos if r.name.endswith(".project")]

                if not project_repos:
                    console.print("[yellow]No project repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    self._output_project_json(project_repos, org_path)
                else:
                    self._output_project_table(project_repos, org_path)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def sync(
            pattern: Optional[str] = typer.Option(None, "--filter", "-f", help="Filter repos by suffix or pattern (e.g., .project, cli*)"),
            dry_run: bool = typer.Option(True, "--dry-run/--execute", help="Preview changes without applying"),
            overwrite: bool = typer.Option(False, "--overwrite", help="Overwrite existing files"),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """Synchronize all repositories with their templates.
            
            Examples:
                cmr org sync                          # Preview all
                cmr org sync --execute                # Apply to all
                cmr org sync --filter .project --execute   # Only projects
                cmr org sync --filter "cli*" --execute     # Pattern match
            """
            try:
                org_path = require_org_path()

                repos = Walker.get_repos()
                
                # Filter repositories
                if pattern:
                    repos = filter_repos_by_pattern(repos, pattern)
                    console.print(f"[cyan]Filter applied:[/cyan] {pattern}")
                
                if not repos:
                    console.print("[yellow]No repositories found matching filter[/yellow]")
                    return
                
                console.print(f"[bold]Found {len(repos)} repositories[/bold]")
                console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}\n")
                
                # Sync each repository
                results = {"success": 0, "skipped": 0, "failed": 0}
                
                for repo in track(repos, description="Synchronizing..."):
                    repo_path = Path(repo.path)
                    
                    # Check if repo has metadata
                    meta_file = repo_path / ".chimera-lab" / "meta.json"
                    if not meta_file.exists():
                        console.print(f"[yellow]⊘[/yellow] {repo.name}: No metadata, skipping")
                        results["skipped"] += 1
                        continue
                    
                    # Call repo sync command
                    try:
                        cmd = [
                            "cmr", "repo", "sync", str(repo_path),
                            "--execute" if not dry_run else "--dry-run"
                        ]
                        
                        if overwrite:
                            cmd.append("--overwrite")
                        
                        result = subprocess.run(
                            cmd,
                            capture_output=True,
                            text=True,
                            cwd=org_path
                        )
                        
                        if result.returncode == 0:
                            console.print(f"[green]✓[/green] {repo.name}")
                            results["success"] += 1
                        else:
                            console.print(f"[red]✗[/red] {repo.name}: {result.stderr.strip()}")
                            results["failed"] += 1
                            
                    except Exception as e:
                        console.print(f"[red]✗[/red] {repo.name}: {e}")
                        results["failed"] += 1
                
                # Summary
                console.print(f"\n[bold]Summary:[/bold]")
                console.print(f"  [green]Success:[/green] {results['success']}")
                console.print(f"  [yellow]Skipped:[/yellow] {results['skipped']}")
                console.print(f"  [red]Failed:[/red] {results['failed']}")
                
                if dry_run:
                    console.print(f"\n[yellow]Dry run:[/yellow] No changes applied")
                    console.print("Run with [cyan]--execute[/cyan] to apply changes")

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

    @staticmethod
    def _output_table(repos: List[RepoModel]) -> None:
        """Display repositories as a Rich table.

        Args:
            repos: List of RepoModel instances to display.
        """
        table = Table(title="Repositories")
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

    @staticmethod
    def _output_json(repos: List[RepoModel]) -> None:
        """Display repositories as JSON.

        Args:
            repos: List of RepoModel instances to display.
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

    @staticmethod
    def _load_metadata(repo_path: Path) -> Optional[Dict[str, Any]]:
        """Load metadata from .chimera-lab/meta.json if it exists.

        Args:
            repo_path: Path to the repository.

        Returns:
            Dictionary with metadata or None if not found.
        """
        meta_file = repo_path / ".chimera-lab" / "meta.json"
        if not meta_file.exists():
            return None
        try:
            return json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            return None

    @staticmethod
    def _output_topic_table(repos: List[RepoModel], org_path: str) -> None:
        """Display topic repositories as a hierarchical Rich table.

        Args:
            repos: List of topic RepoModel instances.
            org_path: Path to the organization root.
        """
        table = Table(title="Topic Repositories")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Level", style="green", justify="right")
        table.add_column("Parent", style="yellow")
        table.add_column("Description", style="dim")

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            # Load metadata to get description
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)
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

    @staticmethod
    def _output_topic_json(repos: List[RepoModel], org_path: str) -> None:
        """Display topic repositories as JSON with metadata.

        Args:
            repos: List of topic RepoModel instances.
            org_path: Path to the organization root.
        """
        output_data: List[Dict[str, Any]] = []

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)

            repo_dict: Dict[str, Any] = {
                "name": repo.name,
                "level": repo.level,
                "path": repo.path,
                "parent": repo.parent or None,
                "is_template": repo.is_template,
            }

            if metadata:
                repo_dict["metadata"] = metadata

            output_data.append(repo_dict)

        console.print(json.dumps(output_data, indent=2))

    @staticmethod
    def _output_project_table(repos: List[RepoModel], org_path: str) -> None:
        """Display project repositories as a hierarchical Rich table.

        Args:
            repos: List of project RepoModel instances.
            org_path: Path to the organization root.
        """
        table = Table(title="Project Repositories")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Level", style="green", justify="right")
        table.add_column("Parent", style="yellow")
        table.add_column("Description", style="dim")

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            # Load metadata to get description
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)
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

    @staticmethod
    def _output_project_json(repos: List[RepoModel], org_path: str) -> None:
        """Display project repositories as JSON with metadata.

        Args:
            repos: List of project RepoModel instances.
            org_path: Path to the organization root.
        """
        output_data: List[Dict[str, Any]] = []

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)

            repo_dict: Dict[str, Any] = {
                "name": repo.name,
                "level": repo.level,
                "path": repo.path,
                "parent": repo.parent or None,
                "is_template": repo.is_template,
            }

            if metadata:
                repo_dict["metadata"] = metadata

            output_data.append(repo_dict)

        console.print(json.dumps(output_data, indent=2))


org = Org(
    name="org",
    invoke_without_command=True,
    no_args_is_help=True,
)
