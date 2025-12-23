"""Organization management commands."""

from typing import List, Optional
from enum import Enum

import typer
from rich.console import Console
from rich.table import Table

from cmrlab.walker import Walker
from cmrlab.types.repository import RepoModel


console = Console()


class OutputFormat(str, Enum):
	"""Output format options."""
	table = "table"
	json = "json"


class Org(typer.Typer):
	"""Manage organization repositories."""

	def __init__(self, *args, **kwargs) -> None:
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
				org_path = Walker.get_org_path()
				if not org_path:
					console.print(
						"[bold red]Error:[/bold red] Unable to locate organization path. "
						"Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
					)
					raise typer.Exit(1)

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
		import json
		from typing import Dict, Any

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


org = Org(
	name="org",
	invoke_without_command=True,
	no_args_is_help=True,
)
