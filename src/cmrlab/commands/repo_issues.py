"""Issues command group extracted from repo.py.

Provides stateful issue management (plan/create/sync/update/status)
using shared utilities and ConfigService.
"""

from __future__ import annotations

import re
import subprocess
from json import dumps
from pathlib import Path
from typing import Any, Dict, List, Optional

import questionary
import requests
import typer
from rich.table import Table
from typer import Argument, Option

from cmrlab.core.base_command import BaseCommand
from cmrlab.core.helpers import get_github_headers
from cmrlab.commands.repo_utils import load_issue_collection, save_issue_collection
from cmrlab.services.config_service import ConfigService
from cmrlab.types.state import IssueState, IssueStateCollection, StateStatus
from cmrlab.utils.console import console, print_error, print_success, print_warning, require_repo_path

_config_service = ConfigService()


class IssuesCommands(BaseCommand):
    """Command group for managing issues with state tracking."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def issues_callback() -> None:  # type: ignore[reportUnusedFunction]
            """Manage GitHub issues with local state tracking."""

        @self.command()
        def init() -> None:  # type: ignore[reportUnusedFunction]
            """Initialize issues.json with state management structure."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            issues_file = repo_path / ".chimera-lab" / "issues.json"

            if issues_file.exists():
                console.print(f"[yellow]Warning:[/yellow] {issues_file} already exists")
                if not questionary.confirm("Overwrite?", default=False).ask():
                    console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)

            collection = IssueStateCollection()
            save_issue_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Initialized {issues_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add issues: [cyan]cmr repo issues plan[/cyan]")
            console.print("  2. Or load from config: [cyan]cmr repo issues from-config[/cyan]")
            console.print("  3. Create on GitHub: [cyan]cmr repo issues create[/cyan]")
            console.print("  4. Sync with GitHub: [cyan]cmr repo issues sync[/cyan]")

        @self.command()
        def from_config(
            merge: bool = Option(True, "--merge/--replace", help="Merge with existing or replace"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Load issues from settings references (org groups + repo items)."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                merged_config = _config_service.merge_repo_config(repo_path)
            except Exception as exc:  # pragma: no cover - defensive
                print_error(f"Failed to load settings/hierarchical config: {exc}")
                console.print("\n[yellow]Ensure .chimera-lab/settings.json or hierarchical config is present[/yellow]")
                console.print("  cmr repo config setup-hierarchical")
                raise typer.Exit(1)

            if not merged_config.issues:
                console.print("[yellow]No issues found in merged config[/yellow]")
                raise typer.Exit(0)

            collection = load_issue_collection(repo_path) if merge else IssueStateCollection()

            added_count = 0
            for issue_data in merged_config.issues:
                title = issue_data.get("title", "")
                if not title:
                    continue

                existing = next((i for i in collection.issues if i.title == title), None)
                if existing:
                    console.print(f"[dim]Skipping existing:[/dim] {title}")
                    continue

                issue = IssueState(
                    local_id=collection.get_next_local_id(),
                    title=title,
                    body=issue_data.get("body"),
                    milestone=issue_data.get("milestone"),
                    labels=issue_data.get("labels", []),
                    state=issue_data.get("state", "open"),
                    status=StateStatus.PLANNED,
                )
                collection.add_issue(issue)
                added_count += 1
                console.print(f"[green]:check_mark:[/green] Added: {title}")

            save_issue_collection(repo_path, collection)

            console.print(f"\n[bold green]Done:[/bold green] Added {added_count} issues from config")
            console.print("\n[cyan]Next steps:[/cyan]")
            console.print("  1. Review: [cyan]cmr repo issues list[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo issues create[/cyan]")

        @self.command()
        def plan(
            title: Optional[str] = Option(None, "--title", "-t", help="Issue title"),
            body: Optional[str] = Option(None, "--body", "-b", help="Issue body/description"),
            milestone: Optional[str] = Option(None, "--milestone", "-m", help="Milestone title"),
            labels: Optional[str] = Option(None, "--labels", "-l", help="Comma-separated labels"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Plan a new issue locally (status: planned)."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)

            if interactive or not title:
                if not title:
                    title = questionary.text("Issue title:").ask()
                    if not title:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise typer.Exit(0)

                body = questionary.text("Issue body (optional):").ask() or None
                milestone = questionary.text("Milestone (optional):").ask() or None
                labels_input = questionary.text("Labels (comma-separated, optional):").ask()
                labels = labels_input if labels_input else None

            label_list = [lbl.strip() for lbl in labels.split(",")] if labels else []

            issue = IssueState(
                local_id=collection.get_next_local_id(),
                title=title,
                body=body,
                milestone=milestone,
                labels=label_list,
                status=StateStatus.PLANNED,
            )

            collection.issues.append(issue)
            save_issue_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Planned issue #{issue.local_id}: {issue.title}")
            console.print(f"[dim]Status: {issue.status.value}[/dim]")
            if issue.labels:
                console.print(f"[dim]Labels: {', '.join(issue.labels)}[/dim]")

        @self.command()
        def create(
            local_ids: Optional[str] = Option(None, "--ids", help="Comma-separated local IDs to create (default: all planned)"),
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Create planned issues on GitHub."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)

            if local_ids:
                ids = [int(i.strip()) for i in local_ids.split(",")]
                issues_to_create = [collection.get_by_local_id(i) for i in ids]
                issues_to_create = [i for i in issues_to_create if i]
            else:
                issues_to_create = collection.filter_by_status(StateStatus.PLANNED)

            if not issues_to_create:
                console.print("[yellow]No issues to create[/yellow]")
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
                match = re.search(r"[:/]([^/]+)/([^/.]+)", url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)

                owner, repo = match.groups()
            except Exception as exc:  # pragma: no cover - defensive
                print_error(f"Git error: {exc}")
                raise typer.Exit(1)

            table = Table(title="Issues to Create" if not dry_run else "Issues Preview")
            table.add_column("Local ID", style="cyan")
            table.add_column("Title", style="magenta")
            table.add_column("Labels", style="yellow")
            table.add_column("Status", style="green")

            for issue in issues_to_create:
                labels_str = ", ".join(issue.labels) if issue.labels else ""
                table.add_row(str(issue.local_id), issue.title, labels_str, "Preview" if dry_run else "Pending")

            console.print(table)

            if dry_run:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(issues_to_create)} issues would be created")
                return

            if not questionary.confirm(f"Create {len(issues_to_create)} issues on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                return

            try:
                headers = get_github_headers()
            except ValueError as exc:
                print_error(str(exc))
                raise typer.Exit(1)

            api_url = f"https://api.github.com/repos/{owner}/{repo}/issues"

            created_count = 0
            for issue in issues_to_create:
                payload = {
                    "title": issue.title,
                    "body": issue.body or "",
                    "labels": issue.labels,
                }
                if issue.milestone:
                    payload["milestone"] = issue.milestone

                try:
                    response = requests.post(api_url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()

                    data = response.json()
                    github_id = data["number"]
                    github_updated_at = data["updated_at"]

                    issue.mark_created(github_id, github_updated_at)
                    created_count += 1
                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {issue.title}")
                except requests.RequestException as exc:
                    console.print(f"[red]:cross_mark:[/red] Failed to create '{issue.title}': {exc}")

            save_issue_collection(repo_path, collection)
            console.print(f"\n[bold green]Done:[/bold green] Created {created_count}/{len(issues_to_create)} issues")

        @self.command()
        def sync() -> None:  # type: ignore[reportUnusedFunction]
            """Sync local issues with GitHub."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)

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
                match = re.search(r"[:/]([^/]+)/([^/.]+)", url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)

                owner, repo = match.groups()
            except Exception as exc:  # pragma: no cover - defensive
                print_error(f"Git error: {exc}")
                raise typer.Exit(1)

            try:
                headers = get_github_headers()
            except ValueError as exc:
                print_error(str(exc))
                raise typer.Exit(1)

            api_url = f"https://api.github.com/repos/{owner}/{repo}/issues"
            params = {"state": "all", "per_page": 100}

            console.print("[cyan]Fetching issues from GitHub...[/cyan]")

            try:
                response = requests.get(api_url, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                github_issues = response.json()
            except requests.RequestException as exc:
                print_error(f"Failed to fetch issues: {exc}")
                raise typer.Exit(1)

            synced_count = 0
            new_count = 0
            conflict_count = 0

            for gh_issue in github_issues:
                github_id = gh_issue["number"]
                existing = collection.get_by_github_id(github_id)

                if existing:
                    if existing.status == StateStatus.SYNCED:
                        existing.title = gh_issue["title"]
                        existing.body = gh_issue.get("body")
                        existing.state = gh_issue["state"]
                        existing.labels = [l["name"] for l in gh_issue.get("labels", [])]
                        existing.mark_synced(gh_issue["updated_at"])
                        synced_count += 1
                    elif existing.status == StateStatus.UPDATED:
                        existing.mark_conflict()
                        conflict_count += 1
                else:
                    new_issue = IssueState(
                        local_id=collection.get_next_local_id(),
                        github_id=github_id,
                        title=gh_issue["title"],
                        body=gh_issue.get("body"),
                        state=gh_issue["state"],
                        labels=[l["name"] for l in gh_issue.get("labels", [])],
                        status=StateStatus.SYNCED,
                    )
                    new_issue.sync.mark_synced(gh_issue["updated_at"])
                    collection.issues.append(new_issue)
                    new_count += 1

            save_issue_collection(repo_path, collection)

            console.print("\n[bold]Sync Summary:[/bold]")
            console.print(f"  Synced: {synced_count}")
            console.print(f"  New from GitHub: {new_count}")
            if conflict_count > 0:
                console.print(f"  [yellow]Conflicts: {conflict_count}[/yellow]")
                console.print("  Use [cyan]cmr repo issues status --conflicts[/cyan] to review")

        @self.command()
        def update(
            local_id: int = Argument(..., help="Local ID of issue to update"),
            title: Optional[str] = Option(None, "--title", "-t", help="New title"),
            body: Optional[str] = Option(None, "--body", "-b", help="New body"),
            labels: Optional[str] = Option(None, "--labels", "-l", help="New labels (comma-separated)"),
            state: Optional[str] = Option(None, "--state", help="New state (open/closed)"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Update a local issue."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)
            issue = collection.get_by_local_id(local_id)

            if not issue:
                print_error(f"Issue #{local_id} not found")
                raise typer.Exit(1)

            if title:
                issue.title = title
            if body is not None:
                issue.body = body
            if labels:
                issue.labels = [lbl.strip() for lbl in labels.split(",")]
            if state:
                if state not in ("open", "closed"):
                    print_error("State must be 'open' or 'closed'")
                    raise typer.Exit(1)
                issue.state = state

            issue.mark_updated()
            save_issue_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Updated issue #{local_id}: {issue.title}")
            console.print(f"[dim]Status: {issue.status.value}[/dim]")

            if push:
                if not issue.is_on_github():
                    print_error("Issue not on GitHub yet. Use 'cmr repo issues create' first.")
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
                    match = re.search(r"[:/]([^/]+)/([^/.]+)", url)
                    if not match:
                        print_error(f"Could not parse repository from URL: {url}")
                        raise typer.Exit(1)

                    owner, repo = match.groups()

                    headers = get_github_headers()
                    api_url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue.github_id}"

                    payload = {
                        "title": issue.title,
                        "body": issue.body or "",
                        "labels": issue.labels,
                        "state": issue.state,
                    }

                    response = requests.patch(api_url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()

                    data = response.json()
                    issue.mark_synced(data["updated_at"])
                    save_issue_collection(repo_path, collection)

                    console.print(f"[green]:check_mark:[/green] Pushed to GitHub: #{issue.github_id}")

                except Exception as exc:  # pragma: no cover - defensive
                    print_error(f"Failed to push to GitHub: {exc}")
                    raise typer.Exit(1)

        @self.command()
        def status(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None:  # type: ignore[reportUnusedFunction]
            """Show status of all local issues."""
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)

            if conflicts:
                issues_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            elif pending:
                issues_to_show = collection.get_pending_sync()
            else:
                issues_to_show = collection.issues

            if not issues_to_show:
                console.print("[yellow]No issues found[/yellow]")
                return

            if json_output:
                output = {"total": len(issues_to_show), "issues": [issue.model_dump() for issue in issues_to_show]}
                console.print(dumps(output, indent=2))
                return

            table = Table(title="Issues Status")
            table.add_column("Local ID", style="cyan")
            table.add_column("GitHub ID", style="blue")
            table.add_column("Title", style="magenta")
            table.add_column("Status", style="yellow")
            table.add_column("State", style="green")
            table.add_column("Labels", style="dim")

            for issue in issues_to_show:
                github_id_str = str(issue.github_id) if issue.github_id else "-"
                status_str = issue.status.value
                if issue.status == StateStatus.CONFLICT:
                    status_str = f"[red]{status_str}[/red]"
                elif issue.status.is_pending_sync():
                    status_str = f"[yellow]{status_str}[/yellow]"
                else:
                    status_str = f"[green]{status_str}[/green]"

                labels_str = ", ".join(issue.labels[:3]) if issue.labels else ""
                if len(issue.labels) > 3:
                    labels_str += "..."

                table.add_row(
                    str(issue.local_id),
                    github_id_str,
                    issue.title[:50],
                    status_str,
                    issue.state,
                    labels_str,
                )

            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(issues_to_show)} issues")

            by_status: Dict[StateStatus, int] = {}
            for issue in collection.issues:
                by_status[issue.status] = by_status.get(issue.status, 0) + 1

            if len(by_status) > 1:
                console.print("\n[bold]By Status:[/bold]")
                for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                    console.print(f"  {status.value}: {count}")
