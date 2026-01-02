"""Milestones command group extracted from repo.py.

Provides stateful milestone management (plan/create/sync/update/status)
using shared utilities.
"""

from __future__ import annotations

import re
import subprocess
from json import dumps
from pathlib import Path
from typing import Any, Dict, Optional

import questionary
import requests
import typer
from rich.table import Table
from typer import Argument, Option

from cmrlab.core.base_command import BaseCommand
from cmrlab.core.helpers import get_github_headers
from cmrlab.commands.repo_utils import load_milestone_collection, save_milestone_collection
from cmrlab.types.state import MilestoneState, MilestoneStateCollection, StateStatus
from cmrlab.utils.console import console, print_error, require_repo_path


class MilestonesCommands(BaseCommand):
    """Command group for managing milestones with state tracking."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def milestones_callback() -> None:  # type: ignore[reportUnusedFunction]
            """Manage GitHub milestones with local state tracking."""

        @self.command()
        def init() -> None:  # type: ignore[reportUnusedFunction]
            """Initialize milestones.json with state management structure."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            milestones_file = repo_path / ".chimera-lab" / "milestones.json"

            if milestones_file.exists():
                console.print(f"[yellow]Warning:[/yellow] {milestones_file} already exists")
                if not questionary.confirm("Overwrite?", default=False).ask():
                    console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)

            collection = MilestoneStateCollection()
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Initialized {milestones_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add milestones: [cyan]cmr repo milestones plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo milestones create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo milestones sync[/cyan]")

        @self.command()
        def plan(
            title: Optional[str] = Option(None, "--title", "-t", help="Milestone title"),
            description: Optional[str] = Option(None, "--description", "-d", help="Milestone description"),
            due_on: Optional[str] = Option(None, "--due-on", help="Due date (ISO 8601: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ)"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Plan a new milestone locally (status: planned)."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_milestone_collection(repo_path)

            if interactive or not title:
                if not title:
                    title = questionary.text("Milestone title:").ask()
                    if not title:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise typer.Exit(0)

                description = questionary.text("Milestone description (optional):").ask() or None
                due_on = questionary.text("Due date (YYYY-MM-DD, optional):").ask() or None

            # Validate and format due_on
            if due_on:
                if not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                    print_error("Due date must be in format YYYY-MM-DD or ISO 8601")
                    raise typer.Exit(1)
                if 'T' in due_on and not (due_on.endswith('Z') or '+' in due_on or due_on.count('-') > 2):
                    due_on = due_on + 'Z'
                elif 'T' not in due_on:
                    due_on = due_on + 'T23:59:59Z'

            milestone = MilestoneState(
                local_id=collection.get_next_local_id(),
                title=title,
                description=description,
                due_on=due_on,
                status=StateStatus.PLANNED,
            )

            collection.milestones.append(milestone)
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Planned milestone #{milestone.local_id}: {milestone.title}")
            console.print(f"[dim]Status: {milestone.status.value}[/dim]")
            if milestone.due_on:
                console.print(f"[dim]Due: {milestone.due_on}[/dim]")

        @self.command()
        def create(
            local_ids: Optional[str] = Option(None, "--ids", help="Comma-separated local IDs to create (default: all planned)"),
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Create planned milestones on GitHub."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_milestone_collection(repo_path)

            if local_ids:
                ids = [int(i.strip()) for i in local_ids.split(",")]
                milestones_to_create = [collection.get_by_local_id(i) for i in ids]
                milestones_to_create = [m for m in milestones_to_create if m]
            else:
                milestones_to_create = collection.filter_by_status(StateStatus.PLANNED)

            if not milestones_to_create:
                console.print("[yellow]No milestones to create[/yellow]")
                return

            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

                if result.returncode != 0:
                    print_error("Could not determine repository from git remote")
                    raise typer.Exit(1)

                url = result.stdout.strip()
                match = re.search(r'[:/]([^/]+)/([^/.]+)', url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)

                owner, repo = match.groups()

            except Exception as exc:
                print_error(f"Git error: {exc}")
                raise typer.Exit(1) from exc

            table = Table(title="Milestones to Create" if not dry_run else "Milestones Preview")
            table.add_column("Local ID", style="cyan")
            table.add_column("Title", style="magenta")
            table.add_column("Due Date", style="yellow")
            table.add_column("Status", style="green")

            for milestone in milestones_to_create:
                due_str = milestone.due_on[:10] if milestone.due_on else "-"
                table.add_row(
                    str(milestone.local_id),
                    milestone.title,
                    due_str,
                    "Preview" if dry_run else "Pending",
                )

            console.print(table)

            if dry_run:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(milestones_to_create)} milestones would be created")
                return

            if not questionary.confirm(f"Create {len(milestones_to_create)} milestones on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                return

            try:
                headers = get_github_headers()
            except ValueError as exc:
                print_error(str(exc))
                raise typer.Exit(1) from exc

            api_url = f"https://api.github.com/repos/{owner}/{repo}/milestones"

            created_count = 0
            for milestone in milestones_to_create:
                payload = {
                    "title": milestone.title,
                    "description": milestone.description or "",
                    "state": milestone.state,
                }
                if milestone.due_on:
                    payload["due_on"] = milestone.due_on

                try:
                    response = requests.post(api_url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()

                    data = response.json()
                    github_id = data["number"]
                    github_updated_at = data["updated_at"]

                    milestone.mark_created(github_id, github_updated_at)
                    created_count += 1

                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {milestone.title}")

                except requests.RequestException as exc:
                    console.print(f"[red]:cross_mark:[/red] Failed to create '{milestone.title}': {exc}")

            save_milestone_collection(repo_path, collection)

            console.print(f"\n[bold green]Done:[/bold green] Created {created_count}/{len(milestones_to_create)} milestones")

        @self.command()
        def sync() -> None:  # type: ignore[reportUnusedFunction]
            """Sync local milestones with GitHub."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_milestone_collection(repo_path)

            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

                if result.returncode != 0:
                    print_error("Could not determine repository from git remote")
                    raise typer.Exit(1)

                url = result.stdout.strip()
                match = re.search(r'[:/]([^/]+)/([^/.]+)', url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)

                owner, repo = match.groups()

            except Exception as exc:
                print_error(f"Git error: {exc}")
                raise typer.Exit(1) from exc

            try:
                headers = get_github_headers()
            except ValueError as exc:
                print_error(str(exc))
                raise typer.Exit(1) from exc

            api_url = f"https://api.github.com/repos/{owner}/{repo}/milestones"
            params = {"state": "all", "per_page": 100}

            console.print("[cyan]Fetching milestones from GitHub...[/cyan]")

            try:
                response = requests.get(api_url, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                github_milestones = response.json()
            except requests.RequestException as exc:
                print_error(f"Failed to fetch milestones: {exc}")
                raise typer.Exit(1) from exc

            synced_count = 0
            new_count = 0
            conflict_count = 0

            for gh_ms in github_milestones:
                github_id = gh_ms["number"]
                existing = collection.get_by_github_id(github_id)

                if existing:
                    if existing.status == StateStatus.SYNCED:
                        existing.title = gh_ms["title"]
                        existing.description = gh_ms.get("description")
                        existing.due_on = gh_ms.get("due_on")
                        existing.state = gh_ms["state"]
                        existing.open_issues = gh_ms.get("open_issues", 0)
                        existing.closed_issues = gh_ms.get("closed_issues", 0)
                        existing.mark_synced(gh_ms["updated_at"])
                        synced_count += 1
                    elif existing.status == StateStatus.UPDATED:
                        existing.mark_conflict()
                        conflict_count += 1
                else:
                    new_milestone = MilestoneState(
                        local_id=collection.get_next_local_id(),
                        github_id=github_id,
                        title=gh_ms["title"],
                        description=gh_ms.get("description"),
                        due_on=gh_ms.get("due_on"),
                        state=gh_ms["state"],
                        open_issues=gh_ms.get("open_issues", 0),
                        closed_issues=gh_ms.get("closed_issues", 0),
                        status=StateStatus.SYNCED,
                    )
                    new_milestone.sync.mark_synced(gh_ms["updated_at"])
                    collection.milestones.append(new_milestone)
                    new_count += 1

            save_milestone_collection(repo_path, collection)

            console.print(f"\n[bold]Sync Summary:[/bold]")
            console.print(f"  Synced: {synced_count}")
            console.print(f"  New from GitHub: {new_count}")
            if conflict_count > 0:
                console.print(f"  [yellow]Conflicts: {conflict_count}[/yellow]")
                console.print("  Use [cyan]cmr repo milestones status --conflicts[/cyan] to review")

        @self.command()
        def update(
            local_id: int = Argument(..., help="Local ID of milestone to update"),
            title: Optional[str] = Option(None, "--title", "-t", help="New title"),
            description: Optional[str] = Option(None, "--description", "-d", help="New description"),
            due_on: Optional[str] = Option(None, "--due-on", help="New due date (ISO 8601)"),
            state: Optional[str] = Option(None, "--state", help="New state (open/closed)"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Update a local milestone."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_milestone_collection(repo_path)
            milestone = collection.get_by_local_id(local_id)

            if not milestone:
                print_error(f"Milestone #{local_id} not found")
                raise typer.Exit(1)

            if title:
                milestone.title = title
            if description is not None:
                milestone.description = description
            if due_on is not None:
                if due_on and not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                    print_error("Due date must be in format YYYY-MM-DD or ISO 8601")
                    raise typer.Exit(1)
                if due_on and 'T' in due_on and not (due_on.endswith('Z') or '+' in due_on):
                    due_on = due_on + 'Z'
                elif due_on and 'T' not in due_on:
                    due_on = due_on + 'T23:59:59Z'
                milestone.due_on = due_on
            if state:
                if state not in ("open", "closed"):
                    print_error("State must be 'open' or 'closed'")
                    raise typer.Exit(1)
                milestone.state = state

            milestone.mark_updated()
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Updated milestone #{local_id}: {milestone.title}")
            console.print(f"[dim]Status: {milestone.status.value}[/dim]")

            if push:
                if not milestone.is_on_github():
                    print_error("Milestone not on GitHub yet. Use 'cmr repo milestones create' first.")
                    raise typer.Exit(1)

                try:
                    result = subprocess.run(
                        ["git", "remote", "get-url", "origin"],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )

                    if result.returncode != 0:
                        print_error("Could not determine repository from git remote")
                        raise typer.Exit(1)

                    url = result.stdout.strip()
                    match = re.search(r'[:/]([^/]+)/([^/.]+)', url)
                    if not match:
                        print_error(f"Could not parse repository from URL: {url}")
                        raise typer.Exit(1)

                    owner, repo = match.groups()

                    headers = get_github_headers()
                    api_url = f"https://api.github.com/repos/{owner}/{repo}/milestones/{milestone.github_id}"

                    payload = {
                        "title": milestone.title,
                        "description": milestone.description or "",
                        "state": milestone.state,
                    }
                    if milestone.due_on:
                        payload["due_on"] = milestone.due_on

                    response = requests.patch(api_url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()

                    data = response.json()
                    milestone.mark_synced(data["updated_at"])
                    save_milestone_collection(repo_path, collection)

                    console.print(f"[green]:check_mark:[/green] Pushed to GitHub: #{milestone.github_id}")

                except Exception as exc:
                    print_error(f"Failed to push to GitHub: {exc}")
                    raise typer.Exit(1) from exc

        @self.command()
        def status(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Show status of all local milestones."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_milestone_collection(repo_path)

            if conflicts:
                milestones_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            elif pending:
                milestones_to_show = collection.get_pending_sync()
            else:
                milestones_to_show = collection.milestones

            if not milestones_to_show:
                console.print("[yellow]No milestones found[/yellow]")
                return

            if json_output:
                output = {
                    "total": len(milestones_to_show),
                    "milestones": [ms.model_dump() for ms in milestones_to_show],
                }
                console.print(dumps(output, indent=2))
                return

            table = Table(title="Milestones Status")
            table.add_column("Local ID", style="cyan")
            table.add_column("GitHub ID", style="blue")
            table.add_column("Title", style="magenta")
            table.add_column("Status", style="yellow")
            table.add_column("State", style="green")
            table.add_column("Progress", style="dim")
            table.add_column("Due Date", style="dim")

            for milestone_item in milestones_to_show:
                github_id_str = str(milestone_item.github_id) if milestone_item.github_id else "-"
                status_str = milestone_item.status.value
                if milestone_item.status == StateStatus.CONFLICT:
                    status_str = f"[red]{status_str}[/red]"
                elif milestone_item.status.is_pending_sync():
                    status_str = f"[yellow]{status_str}[/yellow]"
                else:
                    status_str = f"[green]{status_str}[/green]"

                total_issues = milestone_item.open_issues + milestone_item.closed_issues
                if total_issues > 0:
                    progress_str = f"{milestone_item.closed_issues}/{total_issues} ({milestone_item.completion_percentage():.0f}%)"
                else:
                    progress_str = "-"

                due_str = milestone_item.due_on[:10] if milestone_item.due_on else "-"

                table.add_row(
                    str(milestone_item.local_id),
                    github_id_str,
                    milestone_item.title[:40],
                    status_str,
                    milestone_item.state,
                    progress_str,
                    due_str,
                )

            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(milestones_to_show)} milestones")

            by_status: Dict[StateStatus, int] = {}
            for ms in collection.milestones:
                by_status[ms.status] = by_status.get(ms.status, 0) + 1

            if len(by_status) > 1:
                console.print("\n[bold]By Status:[/bold]")
                for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                    console.print(f"  {status.value}: {count}")
