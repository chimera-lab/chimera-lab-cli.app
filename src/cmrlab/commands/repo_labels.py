"""GitHub Labels management commands with local state tracking.

This module provides commands for managing GitHub labels with full lifecycle tracking:
- Plan labels locally before creation
- Create labels on GitHub
- Sync labels from GitHub
- Update labels (locally or push to GitHub)
- Show status and track changes

Labels use LabelState model from cmrlab.types.state for state management.
"""

import re
import subprocess
from json import dumps
from pathlib import Path
from typing import Any, Dict, Optional

import questionary
import requests
from rich.table import Table
from typer import Argument, Exit, Option

from cmrlab.commands.repo_utils import (
    load_label_collection,
    save_label_collection,
)
from cmrlab.core.base_command import BaseCommand
from cmrlab.core.helpers import get_github_headers
from cmrlab.types.state import LabelState, LabelStateCollection, StateStatus
from cmrlab.utils.console import console, print_error, require_repo_path


class LabelsCommands(BaseCommand):
    """Command group for managing labels with state tracking."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        @self.callback()
        def labels_callback() -> None:
            """Manage GitHub labels with local state tracking."""
        
        @self.command()
        def init() -> None:
            """Initialize labels.json with state management structure.
            
            Creates .chimera-lab/labels.json with LabelStateCollection schema.
            
            Example:
                cmr repo labels init
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            labels_file = repo_path / ".chimera-lab" / "labels.json"
            
            if labels_file.exists():
                console.print(f"[yellow]Warning:[/yellow] {labels_file} already exists")
                if not questionary.confirm("Overwrite?", default=False).ask():
                    console.print("[yellow]Cancelled[/yellow]")
                    raise Exit(0)
            
            # Create empty collection
            collection = LabelStateCollection()
            save_label_collection(repo_path, collection)
            
            console.print(f"[green]:check_mark:[/green] Initialized {labels_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add labels: [cyan]cmr repo labels plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo labels create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo labels sync[/cyan]")
        
        @self.command()
        def plan(
            name: Optional[str] = Option(None, "--name", "-n", help="Label name"),
            color: Optional[str] = Option(None, "--color", "-c", help="Label color (hex: RRGGBB or #RRGGBB)"),
            description: Optional[str] = Option(None, "--description", "-d", help="Label description"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None:
            """Plan a new label locally (status: planned).
            
            Adds label to local state without creating on GitHub.
            Use 'cmr repo labels create' to push to GitHub.
            
            Examples:
                cmr repo labels plan --name "bug" --color "d73a4a" --description "Something isn't working"
                cmr repo labels plan --interactive
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_label_collection(repo_path)
            
            # Interactive mode
            if interactive or not name:
                if not name:
                    name = questionary.text("Label name:").ask()
                    if not name:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise Exit(0)
                
                if not color:
                    color = questionary.text("Label color (hex: RRGGBB):").ask()
                    if not color:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise Exit(0)
                
                if not description:
                    description = questionary.text("Label description (optional):").ask()
            
            # Validate name is not empty
            if not name or not name.strip():
                print_error("Label name cannot be empty")
                raise Exit(1)
            
            # Validate color
            if not color:
                print_error("Label color is required")
                raise Exit(1)
            
            # Normalize color (remove # if present)
            color = color.lstrip("#")
            
            # Check for duplicates
            for label in collection.labels:
                if label.name.lower() == name.lower():
                    print_error(f"Label '{name}' already exists (local_id: {label.local_id})")
                    raise Exit(1)
            
            # Create new label state
            try:
                label = LabelState(
                    local_id=collection.get_next_local_id(),
                    github_id=None,
                    status=StateStatus.PLANNED,
                    name=name,
                    color=color,
                    description=description or None,
                )
            except Exception as e:
                print_error(f"Invalid label data: {e}")
                raise Exit(1)
            
            collection.labels.append(label)
            save_label_collection(repo_path, collection)
            
            console.print(f"[green]:check_mark:[/green] Planned label #{label.local_id}: {label.name}")
            console.print(f"  Color: #{label.color}")
            if label.description:
                console.print(f"  Description: {label.description}")
            console.print(f"  Status: {label.status.value}")
        
        @self.command()
        def create(
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None:
            """Create planned labels on GitHub (status: planned → created).
            
            Pushes labels with status='planned' to GitHub API and updates github_id.
            Requires CHIMERA_LAB_CLI_GITHUB_API environment variable.
            
            Examples:
                cmr repo labels create --dry-run
                cmr repo labels create
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_label_collection(repo_path)
            
            # Filter labels with status=planned
            planned_labels = [l for l in collection.labels if l.status == StateStatus.PLANNED]
            
            if not planned_labels:
                console.print("[yellow]No planned labels to create[/yellow]")
                raise Exit(0)
            
            # Show labels to create
            table = Table(title="Labels to Create")
            table.add_column("Local ID", style="cyan")
            table.add_column("Name", style="magenta")
            table.add_column("Color", style="green")
            table.add_column("Description")
            
            for label in planned_labels:
                table.add_row(
                    str(label.local_id),
                    label.name,
                    f"#{label.color}",
                    label.description or ""
                )
            
            console.print(table)
            
            if dry_run:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(planned_labels)} labels would be created")
                raise Exit(0)
            
            # Confirm
            if not questionary.confirm(f"Create {len(planned_labels)} labels on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                raise Exit(0)
            
            # Get GitHub API headers
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                raise Exit(1)
            
            # Get repo owner/name from git remote
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    check=True
                )
                remote_url = result.stdout.strip()
                match = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", remote_url)
                if not match:
                    print_error(f"Cannot parse GitHub owner/repo from: {remote_url}")
                    raise Exit(1)
                owner, repo_name = match.groups()
            except subprocess.CalledProcessError as e:
                print_error(f"Failed to get git remote: {e}")
                raise Exit(1)
            
            # Create labels on GitHub
            created_count = 0
            for label in planned_labels:
                try:
                    # POST to GitHub API
                    url = f"https://api.github.com/repos/{owner}/{repo_name}/labels"
                    payload = {
                        "name": label.name,
                        "color": label.color,
                    }
                    if label.description:
                        payload["description"] = label.description
                    
                    response = requests.post(url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()
                    
                    # Update label with GitHub ID
                    gh_label = response.json()
                    label.github_id = gh_label["id"]
                    label.mark_created()
                    
                    console.print(f"[green]:check_mark:[/green] Created label #{label.local_id}: {label.name} (GitHub ID: {label.github_id})")
                    created_count += 1
                    
                except requests.RequestException as e:
                    print_error(f"Failed to create label '{label.name}': {e}")
                    if hasattr(e, 'response') and e.response is not None:
                        try:
                            error_data = e.response.json()
                            print_error(f"  GitHub API error: {error_data.get('message', 'Unknown error')}")
                        except Exception:
                            pass
            
            # Save updated collection
            if created_count > 0:
                save_label_collection(repo_path, collection)
                console.print(f"\n[green]:check_mark:[/green] Created {created_count}/{len(planned_labels)} labels")
            else:
                console.print("\n[yellow]No labels were created[/yellow]")
        
        @self.command()
        def sync() -> None:
            """Sync labels from GitHub to local state.
            
            Fetches labels from GitHub API and updates local state.
            Detects conflicts where local changes differ from GitHub.
            
            Example:
                cmr repo labels sync
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_label_collection(repo_path)
            
            # Get GitHub API headers
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                raise Exit(1)
            
            # Get repo owner/name from git remote
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    check=True
                )
                remote_url = result.stdout.strip()
                match = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", remote_url)
                if not match:
                    print_error(f"Cannot parse GitHub owner/repo from: {remote_url}")
                    raise Exit(1)
                owner, repo_name = match.groups()
            except subprocess.CalledProcessError as e:
                print_error(f"Failed to get git remote: {e}")
                raise Exit(1)
            
            # Fetch labels from GitHub
            try:
                url = f"https://api.github.com/repos/{owner}/{repo_name}/labels"
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                gh_labels = response.json()
            except requests.RequestException as e:
                print_error(f"Failed to fetch labels from GitHub: {e}")
                raise Exit(1)
            
            # Build mapping of github_id -> label
            local_by_github_id: Dict[int, LabelState] = {}
            for label in collection.labels:
                if label.github_id:
                    local_by_github_id[label.github_id] = label
            
            # Sync labels
            synced_count = 0
            conflict_count = 0
            
            for gh_label in gh_labels:
                gh_id = gh_label["id"]
                
                if gh_id in local_by_github_id:
                    # Update existing label
                    label = local_by_github_id[gh_id]
                    
                    # Detect conflicts
                    if label.status == StateStatus.UPDATED:
                        if (label.name != gh_label["name"] or
                            label.color != gh_label["color"].lower()):
                            label.mark_conflict()
                            conflict_count += 1
                            console.print(f"[yellow]:warning:[/yellow] Conflict detected for label #{label.local_id}: {label.name}")
                            continue
                    
                    # Update from GitHub
                    label.name = gh_label["name"]
                    label.color = gh_label["color"].lower()
                    label.description = gh_label.get("description")
                    label.mark_synced()
                    synced_count += 1
                else:
                    # New label from GitHub (not tracked locally)
                    new_label = LabelState(
                        local_id=collection.get_next_local_id(),
                        github_id=gh_id,
                        status=StateStatus.SYNCED,
                        name=gh_label["name"],
                        color=gh_label["color"].lower(),
                        description=gh_label.get("description"),
                    )
                    new_label.mark_synced()
                    collection.labels.append(new_label)
                    synced_count += 1
            
            # Save updated collection
            save_label_collection(repo_path, collection)
            
            console.print(f"[green]:check_mark:[/green] Synced {synced_count} labels from GitHub")
            if conflict_count > 0:
                console.print(f"[yellow]:warning:[/yellow] {conflict_count} conflicts detected (status: conflict)")
        
        @self.command()
        def update(
            local_id: int = Argument(..., help="Local label ID"),
            name: Optional[str] = Option(None, "--name", "-n", help="New name"),
            color: Optional[str] = Option(None, "--color", "-c", help="New color (hex: RRGGBB or #RRGGBB)"),
            description: Optional[str] = Option(None, "--description", "-d", help="New description"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None:
            """Update a label locally (status: synced/created → updated).
            
            Modifies label in local state and marks as 'updated'.
            Use --push to immediately update on GitHub.
            
            Examples:
                cmr repo labels update 1 --name "priority:high" --color "ff0000"
                cmr repo labels update 1 --description "Critical issues" --push
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_label_collection(repo_path)
            
            # Find label
            label = collection.get_by_local_id(local_id)
            if not label:
                print_error(f"Label with local_id {local_id} not found")
                raise Exit(1)
            
            # Update fields
            if name:
                label.name = name
            if color:
                # Normalize color
                label.color = color.lstrip("#")
            if description is not None:
                label.description = description if description else None
            
            # Mark as updated
            label.mark_updated()
            
            # Push to GitHub if requested
            if push:
                if not label.github_id:
                    print_error("Cannot push: label not created on GitHub yet")
                    raise Exit(1)
                
                try:
                    headers = get_github_headers()
                except ValueError as e:
                    print_error(str(e))
                    console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                    raise Exit(1)
                
                # Get repo owner/name
                try:
                    result = subprocess.run(
                        ["git", "remote", "get-url", "origin"],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    remote_url = result.stdout.strip()
                    match = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", remote_url)
                    if not match:
                        print_error(f"Cannot parse GitHub owner/repo from: {remote_url}")
                        raise Exit(1)
                    owner, repo_name = match.groups()
                except subprocess.CalledProcessError as e:
                    print_error(f"Failed to get git remote: {e}")
                    raise Exit(1)
                
                # PATCH to GitHub API
                try:
                    url = f"https://api.github.com/repos/{owner}/{repo_name}/labels/{label.name}"
                    payload = {
                        "new_name": label.name,
                        "color": label.color,
                    }
                    if label.description:
                        payload["description"] = label.description
                    
                    response = requests.patch(url, headers=headers, json=payload, timeout=30)
                    response.raise_for_status()
                    
                    label.mark_synced()
                    console.print(f"[green]:check_mark:[/green] Pushed label #{label.local_id} to GitHub")
                except requests.RequestException as e:
                    print_error(f"Failed to push label: {e}")
                    raise Exit(1)
            
            # Save updated collection
            save_label_collection(repo_path, collection)
            
            console.print(f"[green]:check_mark:[/green] Updated label #{label.local_id}: {label.name}")
            console.print(f"  Color: #{label.color}")
            if label.description:
                console.print(f"  Description: {label.description}")
            console.print(f"  Status: {label.status.value}")
        
        @self.command()
        def status(
            pending: bool = Option(False, "--pending", help="Show only pending labels (needs sync)"),
            conflicts: bool = Option(False, "--conflicts", help="Show only labels with conflicts"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None:
            """Show labels status and state.
            
            Displays all labels with their status, GitHub ID, and color.
            Supports filtering by pending sync or conflicts.
            
            Examples:
                cmr repo labels status
                cmr repo labels status --pending
                cmr repo labels status --conflicts
                cmr repo labels status --json
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_label_collection(repo_path)
            
            if not collection.labels:
                console.print("[yellow]No labels found. Run 'cmr repo labels plan' to add labels.[/yellow]")
                raise Exit(0)
            
            # Filter labels
            labels_to_show = collection.labels
            
            if pending:
                labels_to_show = collection.get_pending_sync()
            elif conflicts:
                labels_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            
            if not labels_to_show:
                if pending:
                    console.print("[green]No pending labels[/green]")
                elif conflicts:
                    console.print("[green]No conflicts[/green]")
                raise Exit(0)
            
            # JSON output
            if json_output:
                output = {
                    "total": len(labels_to_show),
                    "labels": [
                        {
                            "local_id": label.local_id,
                            "github_id": label.github_id,
                            "status": label.status.value,
                            "sync": {
                                "created_at": label.sync.created_at,
                                "updated_at": label.sync.updated_at,
                                "synced_at": label.sync.synced_at,
                            },
                            "name": label.name,
                            "color": label.color,
                            "description": label.description,
                        }
                        for label in labels_to_show
                    ]
                }
                console.print(dumps(output, indent=2))
                raise Exit(0)
            
            # Rich table output
            table = Table(title="Labels")
            table.add_column("Local ID", style="cyan", no_wrap=True)
            table.add_column("GitHub ID", style="blue")
            table.add_column("Name", style="magenta")
            table.add_column("Status", style="yellow")
            table.add_column("Color", style="green")
            table.add_column("Description")
            
            for label in labels_to_show:
                github_id_str = str(label.github_id) if label.github_id else "-"
                
                # Color status
                status_str = label.status.value
                if label.status == StateStatus.CONFLICT:
                    status_str = f"[bold red]{status_str}[/bold red]"
                elif label.status == StateStatus.SYNCED:
                    status_str = f"[green]{status_str}[/green]"
                elif label.status == StateStatus.PLANNED:
                    status_str = f"[yellow]{status_str}[/yellow]"
                
                # Truncate description
                desc_str = label.description[:30] if label.description else ""
                if label.description and len(label.description) > 30:
                    desc_str += "..."
                
                table.add_row(
                    str(label.local_id),
                    github_id_str,
                    label.name,
                    status_str,
                    f"#{label.color}",
                    desc_str
                )
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(labels_to_show)} labels")
            
            # Summary by status
            by_status: Dict[StateStatus, int] = {}
            for label in collection.labels:
                by_status[label.status] = by_status.get(label.status, 0) + 1
            
            if len(by_status) > 1:
                console.print("\n[bold]By Status:[/bold]")
                for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                    console.print(f"  {status.value}: {count}")
