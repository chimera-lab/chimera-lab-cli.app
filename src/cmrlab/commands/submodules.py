"""Git submodule management commands.

This module provides the Typer command group for submodule operations. The
implementation stubs are placeholders; upcoming tasks will add full
functionality for update, commit, status, and sync workflows.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from typer import Option, Typer
import subprocess

from cmrlab.utils.console import print_warning, print_error, require_repo_path

console = Console()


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

            submodule_paths = _list_submodules(repo_path)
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
                    status = _update_submodule(repo_path, rel_path)
                    progress.update(task, description=f"{rel_path}: {status}")
                    progress.stop_task(task)
                    results.append((rel_path, status))

            from rich.table import Table

            table = Table(title="Submodule Update Results")
            table.add_column("Path", style="cyan")
            table.add_column("Status", style="green")
            for rel_path, status in results:
                table.add_row(str(rel_path), status)
            console.print(table)

            errors = [s for _, s in results if s.startswith("Error")]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]✓ Submodules updated[/bold green]")

        @self.command()
        def commit(
            message: str = Option("Update submodules", "--message", "-m", help="Commit message for submodules"),
            push: bool = Option(False, "--push", help="Push submodule commits after committing"),
        ) -> None:
            """Commit changes in all submodules (if dirty)."""
            repo_path = Path(require_repo_path())

            submodule_paths = _list_submodules(repo_path)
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
                    status = _commit_submodule(repo_path, rel_path, message, push)
                    progress.update(task, description=f"{rel_path}: {status}")
                    progress.stop_task(task)
                    results.append((rel_path, status))

            from rich.table import Table

            table = Table(title="Submodule Commit Results")
            table.add_column("Path", style="cyan")
            table.add_column("Status", style="green")
            for rel_path, status in results:
                table.add_row(str(rel_path), status)
            console.print(table)

            errors = [s for _, s in results if s.startswith("Error")]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]✓ Submodule commits processed[/bold green]")

        @self.command()
        def status() -> None:
            """Show branch, commit, dirty state, and ahead/behind for submodules."""
            repo_path = Path(require_repo_path())

            submodule_paths = _list_submodules(repo_path)
            if not submodule_paths:
                print_error("No submodules found (.gitmodules is empty)")

            rows = []
            with Progress(
                SpinnerColumn(),
                TextColumn("{task.description}"),
                transient=True,
            ) as progress:
                for rel_path in submodule_paths:
                    task = progress.add_task(f"Inspecting {rel_path}", start=False)
                    progress.start_task(task)
                    info = _status_submodule(repo_path, rel_path)
                    progress.stop_task(task)
                    rows.append(info)

            from rich.table import Table

            table = Table(title="Submodule Status")
            table.add_column("Path", style="cyan")
            table.add_column("Branch", style="magenta")
            table.add_column("Commit", style="yellow")
            table.add_column("Dirty", style="red")
            table.add_column("Ahead", style="green")
            table.add_column("Behind", style="green")
            table.add_column("Error", style="red")

            for info in rows:
                table.add_row(
                    str(info["path"]),
                    info["branch"],
                    info["commit"],
                    "yes" if info["dirty"] else "no",
                    str(info["ahead"]),
                    str(info["behind"]),
                    info.get("error", ""),
                )

            console.print(table)

        @self.command()
        def sync(
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview update+commit+push workflow"),
            message: str = Option("Update submodules", "--message", "-m", help="Commit message used during sync"),
        ) -> None:
            """Run update -> commit -> push across all submodules."""
            repo_path = Path(require_repo_path())

            submodule_paths = _list_submodules(repo_path)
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
                    t = progress.add_task(f"Updating {rel_path}", start=False)
                    progress.start_task(t)
                    upd_status = _update_submodule(repo_path, rel_path)
                    progress.update(t, description=f"Committing {rel_path}")
                    com_status = _commit_submodule(repo_path, rel_path, message, push=True)
                    progress.update(t, description=f"{rel_path}: update={upd_status}; commit={com_status}")
                    progress.stop_task(t)
                    results.append((rel_path, upd_status, com_status))

            summary = Table(title="Submodules Sync Results")
            summary.add_column("Path", style="cyan")
            summary.add_column("Update", style="yellow")
            summary.add_column("Commit+Push", style="green")
            for rel_path, upd, com in results:
                summary.add_row(str(rel_path), upd, com)
            console.print(summary)

            errors = [1 for _, u, c in results if u.startswith("Error") or c.startswith("Error")]
            if errors:
                print_warning(f"Completed with {len(errors)} error(s)")
            else:
                console.print("[bold green]✓ Submodules sync completed[/bold green]")


submodules = Submodules(
    name="submodules",
    help="Manage git submodules (update, commit, status, sync)",
)


def _list_submodules(repo_path: Path) -> List[Path]:
    """Return submodule paths relative to repo root."""
    result = subprocess.run(
        [
            "git",
            "-C",
            str(repo_path),
            "config",
            "--file",
            ".gitmodules",
            "--get-regexp",
            "path",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return []
    paths: List[Path] = []
    for line in result.stdout.splitlines():
        parts = line.strip().split()
        if len(parts) == 2:
            paths.append(Path(parts[1]))
    return paths


def _run_cmd(cmd: List[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run git command in submodule and return result."""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def _update_submodule(repo_path: Path, rel_path: Path) -> str:
    """Fetch, checkout main, and pull main for a submodule."""
    sub_path = repo_path / rel_path
    steps = [
        ["git", "fetch"],
        ["git", "checkout", "main"],
        ["git", "pull", "origin", "main"],
    ]
    for cmd in steps:
        result = _run_cmd(cmd, sub_path)
        if result.returncode != 0:
            return f"Error: {result.stderr.strip() or result.stdout.strip() or 'command failed'}"
    return "Updated"


def _commit_submodule(repo_path: Path, rel_path: Path, message: str, push: bool) -> str:
    """Commit and optionally push changes in a submodule."""
    sub_path = repo_path / rel_path

    status = _run_cmd(["git", "status", "--porcelain"], sub_path)
    if status.returncode != 0:
        return f"Error: {status.stderr.strip() or status.stdout.strip() or 'status failed'}"
    if not status.stdout.strip():
        return "Clean"

    # Ensure on main
    checkout = _run_cmd(["git", "checkout", "main"], sub_path)
    if checkout.returncode != 0:
        return f"Error: {checkout.stderr.strip() or checkout.stdout.strip() or 'checkout failed'}"

    add = _run_cmd(["git", "add", "."], sub_path)
    if add.returncode != 0:
        return f"Error: {add.stderr.strip() or add.stdout.strip() or 'add failed'}"

    commit = _run_cmd(["git", "commit", "-m", message], sub_path)
    if commit.returncode != 0:
        # If nothing to commit, treat as clean
        if "nothing to commit" in commit.stderr.lower() or "nothing to commit" in commit.stdout.lower():
            return "Clean"
        return f"Error: {commit.stderr.strip() or commit.stdout.strip() or 'commit failed'}"

    if push:
        push_result = _run_cmd(["git", "push", "origin", "main"], sub_path)
        if push_result.returncode != 0:
            return f"Error: {push_result.stderr.strip() or push_result.stdout.strip() or 'push failed'}"
        return "Committed & pushed"

    return "Committed"


def _status_submodule(repo_path: Path, rel_path: Path) -> dict:
    """Collect status info for a submodule."""
    sub_path = repo_path / rel_path

    def safe(cmd: List[str]) -> subprocess.CompletedProcess[str]:
        return _run_cmd(cmd, sub_path)

    branch = safe(["git", "branch", "--show-current"])
    if branch.returncode != 0:
        return {
            "path": rel_path,
            "branch": "?",
            "commit": "?",
            "dirty": False,
            "ahead": 0,
            "behind": 0,
            "error": branch.stderr.strip() or branch.stdout.strip() or "branch check failed",
        }

    commit = safe(["git", "rev-parse", "--short", "HEAD"])
    dirty = safe(["git", "status", "--porcelain"])

    ahead = behind = 0
    ab = safe(["git", "rev-list", "--left-right", "--count", "origin/main...HEAD"])
    if ab.returncode == 0 and ab.stdout.strip():
        parts = ab.stdout.strip().split()
        if len(parts) == 2:
            ahead, behind = parts[1], parts[0]

    return {
        "path": rel_path,
        "branch": branch.stdout.strip() or "?",
        "commit": commit.stdout.strip() if commit.returncode == 0 else "?",
        "dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else False,
        "ahead": int(ahead) if str(ahead).isdigit() else 0,
        "behind": int(behind) if str(behind).isdigit() else 0,
        "error": "" if dirty.returncode == 0 else (dirty.stderr.strip() or "status failed"),
    }
