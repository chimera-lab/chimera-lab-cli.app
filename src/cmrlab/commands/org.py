"""Organization management commands."""

from typing import Any, Optional
from enum import Enum

import typer
from rich.console import Console

from cmrlab.services.org_service import OrgService
from cmrlab.utils.rendering import (
    render_repos_table,
    render_repos_json,
    render_topic_repos_table,
    render_topic_repos_json,
    print_error,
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
        self.org_service = OrgService()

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
            filter: Optional[str] = typer.Option(
                None,
                "--filter",
                "-f",
                help="Filter by suffix (e.g., .topic) or glob (e.g., cli*)",
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List all repositories in the organization.

            Displays all repositories discovered via Walker, including their names,
            paths, template types, and hierarchy levels. Supports table and JSON output.
            Optionally filter by suffix (e.g., .topic) or glob (e.g., cli*).
            """
            try:
                org_path = self.org_service.get_org_path()
                if not org_path:
                    print_error(
                        "Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                repos = self.org_service.get_repos_by_filter(filter)
                if not repos:
                    console.print("[yellow]No repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    render_repos_json(repos)
                else:
                    render_repos_table(repos)

            except Exception as e:
                print_error(f"{e}")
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
                org_path = self.org_service.get_org_path()
                if not org_path:
                    print_error(
                        "Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                topic_repos = self.org_service.get_topic_repos()

                if not topic_repos:
                    console.print("[yellow]No topic repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    render_topic_repos_json(
                        topic_repos,
                        metadata_loader=self.org_service.load_repo_metadata
                    )
                else:
                    render_topic_repos_table(
                        topic_repos,
                        metadata_loader=self.org_service.load_repo_metadata
                    )

            except Exception as e:
                print_error(f"{e}")
                raise typer.Exit(1)


org = Org(
    name="org",
    invoke_without_command=True,
    no_args_is_help=True,
)
