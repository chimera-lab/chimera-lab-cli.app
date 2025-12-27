"""Git submodule management commands.

This module provides the Typer command group for submodule operations using
the SubmoduleService for business logic and GitClient for git interactions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

import typer
from rich.progress import Progress, SpinnerColumn, TextColumn
from typer import Option, Typer

from cmrlab.services.git_client import GitClient
from cmrlab.services.submodule_service import SubmoduleService
from cmrlab.utils.console import console, print_warning, print_error, require_repo_path


class Submodules(Typer):
    """CLI group for git submodule operations."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Ensure Typer uses rich help/markup and keeps colors on.
        context_settings = kwargs.setdefault("context_settings", {})
        context_settings.setdefault("color", True)
        kwargs.setdefault("rich_markup_mode", "rich")
        kwargs.setdefault("no_args_is_help", True)
        kwargs.setdefault("invoke_without_command", True)

        super().__init__(*args, **kwargs)
        
        # Initialize services
        self.git_client = GitClient()
        self.submodule_service = SubmoduleService(self.git_client)

        @self.callback()
        def default() -> None:
            """Manage git submodules for the current repository."""
            require_repo_path("Not in a repository. Run inside a repo to manage submodules.")

        @self.command()
        def update(
            all: bool = Option(False, "--all", help="Update all submodules recursively"),
            path: Optional[Path] = Option(None, "--path", "-p", help="Update a specific submodule path"),
        ) -> None:
            """Update git submodules.

            Runs fetch/checkout main/pull origin main for each selected submodule.
            """
            repo_path = Path(require_repo_path())

            submodule_paths = self.submodule_service.list_submodules(repo_path)
            if not submodule_paths:
                print_error("No submodules found (.gitmodules is empty)")

            targets: List[Path]
            if path:
                rel = path
                if rel.is_absolute():
                    try:
                        rel = rel.relative_to(repo_path)
                    except ValueError:
                        print_error("--path must be inside the repository")
                if rel not in submodule_paths:
                    print_error(f"Path {rel} is not a registered submodule")
                targets = [rel]
            else:
                targets = submodule_paths if all else submodule_paths

            console.print(f"[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Submodules:[/bold] {len(targets)} selected")

            results = []

            with Progress(
                SpinnerColumn(),
                TextColumn("{task.description}"),
                transient=True,
            ) as progress:
                for rel_path in targets:
                    task = progress.add_task(f"Updating {rel_path}", start=False)
                    progress.start_task(task)
                    result = self.submodule_service.update_submodule(repo_path, rel_path)
                    progress.update(task, description=f"{rel_path}: {result.status}")
                    progress.stop_task(task)
                    results.append(result)

            from rich.table import Table

            table = Table(title="Submodule Update Results")
            table.add_column("Path", style="cyan")
            table.add_column("Status", style="green")
            for result in results:
                table.add_row(str(result.path), result.status)
            console.print(table)

            errors = [r for r in results if not r.success]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]:check_mark: Submodules updated[/bold green]")

        @self.command()
        def commit(
            message: str = Option("Update submodules", "--message", "-m", help="Commit message for submodules"),
            push: bool = Option(False, "--push", help="Push submodule commits after committing"),
        ) -> None:
            """Commit changes in all submodules (if dirty)."""
            repo_path = Path(require_repo_path())

            submodule_paths = self.submodule_service.list_submodules(repo_path)
            if not submodule_paths:
                print_error("No submodules found (.gitmodules is empty)")

            console.print(f"[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Submodules:[/bold] {len(submodule_paths)}")
            console.print(f"[bold]Push after commit:[/bold] {'yes' if push else 'no'}")

            results = []
            with Progress(
                SpinnerColumn(),
                TextColumn("{task.description}"),
                transient=True,
            ) as progress:
                for rel_path in submodule_paths:
                    task = progress.add_task(f"Checking {rel_path}", start=False)
                    progress.start_task(task)
                    result = self.submodule_service.commit_submodule(repo_path, rel_path, message, push)
                    progress.update(task, description=f"{rel_path}: {result.status}")
                    progress.stop_task(task)
                    results.append(result)

            from rich.table import Table

            table = Table(title="Submodule Commit Results")
            table.add_column("Path", style="cyan")
            table.add_column("Status", style="green")
            for result in results:
                table.add_row(str(result.path), result.status)
            console.print(table)

            errors = [r for r in results if not r.success]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]:check_mark: Submodule commits processed[/bold green]")

        @self.command()
        def status() -> None:
            """Show branch, commit, dirty state, and ahead/behind for submodules."""
            repo_path = Path(require_repo_path())

            submodule_paths = self.submodule_service.list_submodules(repo_path)
            if not submodule_paths:
                print_error("No submodules found (.gitmodules is empty)")

            infos = []
            with Progress(
                SpinnerColumn(),
                TextColumn("{task.description}"),
                transient=True,
            ) as progress:
                for rel_path in submodule_paths:
                    task = progress.add_task(f"Inspecting {rel_path}", start=False)
                    progress.start_task(task)
                    info = self.submodule_service.get_submodule_status(repo_path, rel_path)
                    progress.stop_task(task)
                    infos.append(info)

            from rich.table import Table

            table = Table(title="Submodule Status")
            table.add_column("Path", style="cyan")
            table.add_column("Branch", style="magenta")
            table.add_column("Commit", style="yellow")
            table.add_column("Dirty", style="red")
            table.add_column("Ahead", style="green")
            table.add_column("Behind", style="green")
            table.add_column("Error", style="red")

            for info in infos:
                table.add_row(
                    str(info.path),
                    info.branch,
                    info.commit,
                    "yes" if info.dirty else "no",
                    str(info.ahead),
                    str(info.behind),
                    info.error,
                )

            console.print(table)

        @self.command()
        def sync(
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview update+commit+push workflow"),
            message: str = Option("Update submodules", "--message", "-m", help="Commit message used during sync"),
        ) -> None:
            """Run update -> commit -> push across all submodules."""
            repo_path = Path(require_repo_path())

            submodule_paths = self.submodule_service.list_submodules(repo_path)
            if not submodule_paths:
                print_error("No submodules found (.gitmodules is empty)")

            console.print(f"[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Submodules:[/bold] {len(submodule_paths)}")
            console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}")

            from rich.table import Table

            if dry_run:
                table = Table(title="Submodules Sync Preview")
                table.add_column("Path", style="cyan")
                table.add_column("Update", style="yellow")
                table.add_column("Commit+Push", style="green")
                for rel_path in submodule_paths:
                    table.add_row(str(rel_path), "fetch/checkout main/pull", f"commit & push (\"{message}\")")
                console.print(table)
                console.print("\n[yellow]Dry run:[/yellow] no changes applied. Use --execute to run the workflow.")
                return

            results = []
            with Progress(
                SpinnerColumn(),
                TextColumn("{task.description}"),
                transient=True,
            ) as progress:
                for rel_path in submodule_paths:
                    t = progress.add_task(f"Syncing {rel_path}", start=False)
                    progress.start_task(t)
                    result = self.submodule_service.sync_submodule(repo_path, rel_path, message)
                    progress.update(t, description=f"{rel_path}: {result.update_status}; {result.commit_status}")
                    progress.stop_task(t)
                    results.append(result)

            summary = Table(title="Submodules Sync Results")
            summary.add_column("Path", style="cyan")
            summary.add_column("Update", style="yellow")
            summary.add_column("Commit+Push", style="green")
            for result in results:
                summary.add_row(str(result.path), result.update_status, result.commit_status)
            console.print(summary)

            errors = [r for r in results if not r.success]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]:check_mark: Submodules sync completed[/bold green]")


submodules = Submodules(
    name="submodules",
    help="Manage git submodules (update, commit, status, sync)",
)
