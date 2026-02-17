from pathlib import Path
from json import loads, dumps
from typing import Any, List, Optional, Dict, Set
from typer import Typer, Argument, Option
import typer
import questionary
import subprocess
import re
import shutil
import fnmatch
from cmrlab.services.git_client import GitClient
from cmrlab.services.repository_service import RepositoryService
from cmrlab.services.template_service import TemplateService
from cmrlab.services.github_operations_service import get_github_backend
from cmrlab.core.path_resolver import PathResolver
from cmrlab.core.metadata import load_repo_metadata, get_template_from_metadata, save_repo_metadata
from cmrlab.utils.console import (
    require_org_path,
    require_repo_path,
    load_json_file,
    print_error,
    select_from_list,
    get_chimera_lab_dir,
    ensure_chimera_lab_dir,
    get_chimera_lab_file,
)
from cmrlab.types.validation import LabelModel, MilestoneModel
from cmrlab.types.issues import LocalIssueModel
from cmrlab.types.state import (
    IssueState,
    IssueStateCollection,
    MilestoneState,
    MilestoneStateCollection,
    LabelState,
    LabelStateCollection,
    StateStatus,
)
from rich.table import Table
from cmrlab.utils.console import console
from cmrlab.utils.patterns import get_doc_patterns

# Initialize services (shared across commands)
_git_client = GitClient()
_repo_service = RepositoryService(_git_client)
_template_service = TemplateService()


def get_repo_owner_and_name(repo_path: Path) -> tuple[str, str]:
    """Get GitHub owner and repository name from git remote.

    Args:
        repo_path: Path to repository

    Returns:
        Tuple of (owner, repo)

    Raises:
        typer.Exit: If repository info cannot be determined
    """
    repo_info = _git_client.get_repo_info(repo_path)
    if not repo_info:
        print_error("Could not determine repository from git remote")
        raise typer.Exit(1)

    return repo_info["owner"], repo_info["repo"]


# ============================================================================



def add_template_as_submodule(repo_path: Path, template_name: str, template_path: Path) -> bool:
    """Add template repository as git submodule in .chimera-lab/.template/

    Args:
        repo_path: Path to repository
        template_name: Name of template
        template_path: Path to template in organization

    Returns:
        True if submodule added successfully, False otherwise
    """
    if not _git_client.is_git_repository(repo_path):
        console.print("[yellow]Not a git repository, skipping submodule[/yellow]")
        return False

    if not template_path.exists():
        console.print(f"[yellow]Template path not found: {template_path}[/yellow]")
        return False

    chimera_lab_dir = ensure_chimera_lab_dir(repo_path)
    submodule_path = chimera_lab_dir / ".template"

    # Remove existing .template if it's a file
    if submodule_path.exists() and submodule_path.is_file():
        submodule_path.unlink()
        console.print("[dim]Removed old .template file[/dim]")

    # Check if submodule already exists
    if submodule_path.exists() and submodule_path.is_dir():
        console.print("[dim]Template submodule already exists[/dim]")
        return True

    # Get git remote URL from template repository
    remote_url = _git_client.get_remote_url(template_path)
    if not remote_url:
        console.print("[yellow]Template has no git remote, skipping submodule[/yellow]")
        return False

    console.print(f"[dim]Template remote URL:[/dim] {remote_url}")

    # Add as git submodule using remote URL
    result = _git_client.add_submodule(repo_path, remote_url, ".chimera-lab/.template")

    if result.success:
        console.print(f"[green]:check_mark:[/green] Added template as submodule: .chimera-lab/.template")
        return True
    else:
        error_msg = result.stderr.strip()
        # Don't show full error if it's just already exists
        if "already exists" in error_msg.lower():
            console.print("[dim]Template submodule already exists[/dim]")
            return True
        else:
            console.print(f"[yellow]Warning:[/yellow] Could not add submodule: {error_msg}")
            return False


def save_template_reference(repo_path: Path, template_name: str, template_path: Optional[Path] = None) -> None:
    """Save template reference.

    If template_path exists and repo is git initialized, adds as submodule.
    Otherwise, saves name to .chimera-lab/.template file.

    Args:
        repo_path: Path to repository
        template_name: Name of template
        template_path: Path to template in organization (optional)
    """
    chimera_lab_dir = ensure_chimera_lab_dir(repo_path)

    # Try to add as submodule if template exists
    if template_path and template_path.exists() and _git_client.is_git_repository(repo_path):
        if add_template_as_submodule(repo_path, template_name, template_path):
            return

    # Fallback: save as text file
    template_file = chimera_lab_dir / ".template"

    # Don't overwrite if it's a directory (submodule)
    if template_file.exists() and template_file.is_dir():
        console.print("[dim]Template submodule exists, skipping file creation[/dim]")
        return

    template_file.write_text(template_name)
    console.print(f"[dim]Saved template reference:[/dim] .chimera-lab/.template")


def create_chimera_lab_structure(
    repo_path: Path,
    repo_name: str,
    template: Optional[str],
    skip_template_inference: bool = False
) -> None:
    """Create .chimera-lab directory structure with minimal metadata.

    Creates only essential configuration files with minimal data:
    - meta.json: Only repo name, template (or null), org (rest resolved from org defaults)
    - settings.json: Empty by default (org defaults used)

    The hierarchical resolution system will handle:
    - Group references (issues, labels, milestones)
    - Organization defaults
    - Template-specific configurations

    Args:
        repo_path: Path to repository
        repo_name: Repository name (auto-detected from path if needed)
        template: Template name (can be None if not detected)
        skip_template_inference: If True, don't auto-infer template from repo type
    """
    from cmrlab.types.metadata import ConsolidatedMetadata
    from cmrlab.types.settings import SettingsModel
    import json

    ensure_chimera_lab_dir(repo_path)

    # Infer data from path/context
    if not repo_name:
        repo_name = repo_path.name

    # Detect repository type from name suffix
    repo_type = ""
    if ".app" in repo_name:
        repo_type = "app"
    elif ".topic" in repo_name:
        repo_type = "topic"
    elif ".project" in repo_name:
        repo_type = "project"
    elif ".package" in repo_name:
        repo_type = "package"
    elif ".template" in repo_name:
        repo_type = "template"

    # Infer template from type if not provided (unless explicitly skipped)
    if not template and not skip_template_inference:
        if repo_type == "app":
            template = "app.template"
        elif repo_type == "topic":
            template = "topic.template"
        elif repo_type == "project":
            template = "project.template"
        elif repo_type == "package":
            template = "package.template"
        # If still no template, leave as None (will be null in JSON)

    # Create minimal meta.json using Pydantic (new v0.4.0+ structure)
    meta = ConsolidatedMetadata(
        repo={
            "name": repo_name,
            "template": template,  # Can be None (will be null in JSON)
            "type": repo_type,
            "issues": {"org": [], "repo": []},
            "labels": {"org": [], "repo": []},
            "milestones": {"org": [], "repo": []}
        },
        org={"name": "chimera-lab"}
    )

    # Export to dict with smart filtering
    meta_dict = meta.model_dump(mode="json", exclude_none=False)

    # Add remote_template if template is defined
    if template and ".template" in template:
        meta_dict["remote_template"] = f"https://github.com/chimera-lab/{template}"

    # Clean up empty structures for minimal JSON
    def filter_for_minimal_json(d, parent_key=None):
        """Keep only essential fields, remove empty nested structures."""
        if not isinstance(d, dict):
            return d
        result = {}
        for k, v in d.items():
            # Process nested dicts
            if isinstance(v, dict):
                filtered = filter_for_minimal_json(v, parent_key=k)
                # Keep validation with ALL its nested structure (even if empty)
                # This preserves headers, links, toc, markdown, template_files, submodules
                if k == 'validation' or parent_key == 'validation':
                    result[k] = v  # Keep original, not filtered
                # Keep issues/labels/milestones inside repo even if empty
                elif parent_key == 'repo' and k in ['issues', 'labels', 'milestones']:
                    result[k] = filtered
                # Always include repo and org
                elif k in ['repo', 'org']:
                    result[k] = filtered
                # Include other non-empty dicts
                elif filtered:
                    result[k] = filtered
            # Keep empty lists inside repo.issues/labels/milestones (org/repo arrays)
            elif isinstance(v, list):
                if parent_key in ['issues', 'labels', 'milestones']:
                    result[k] = v  # Keep even if empty
                elif v:  # Only keep non-empty lists elsewhere
                    result[k] = v
            # Keep specific fields even if empty string (name, template, type)
            elif k in ['name', 'template', 'type'] and parent_key == 'repo':
                result[k] = v  # Keep even if empty
            # Include everything else (including None, strings, etc)
            else:
                result[k] = v
        return result

    meta_dict = filter_for_minimal_json(meta_dict)

    # Save metadata using centralized function
    save_repo_metadata(repo_path, meta_dict)
    meta_path = get_chimera_lab_file(repo_path, "meta.json")
    console.print(f"[green]:check_mark:[/green] Created {meta_path.relative_to(repo_path)}")

    if template:
        console.print(f"[dim]  Template: {template}[/dim]")
    else:
        console.print(f"[yellow]  Template: null (not detected - use 'cmr repo template install' to add later)[/yellow]")

    # Create minimal settings.json (empty by default)
    settings = SettingsModel.create_default()

    # Save settings using centralized service
    from cmrlab.services.settings_service import SettingsService
    SettingsService.save_settings(repo_path, settings)

    settings_path = get_chimera_lab_file(repo_path, "settings.json")
    console.print(f"[green]:check_mark:[/green] Created {settings_path.relative_to(repo_path)}")


    console.print(f"\n[dim]ℹ Organization defaults will be resolved from:[/dim]")
    console.print(f"[dim]  • Issues: groups referenced in meta.json[/dim]")
    console.print(f"[dim]  • Labels: groups referenced in meta.json[/dim]")
    console.print(f"[dim]  • Milestones: groups referenced in meta.json[/dim]")


# ============================================================================
# Helper Functions for State Management
# ============================================================================


def load_issue_collection(repo_path: Path) -> IssueStateCollection:
    """Load issue collection from meta.json.

    Args:
        repo_path: Path to repository

    Returns:
        IssueStateCollection with state tracking

    Raises:
        FileNotFoundError: If meta.json doesn't exist
        ValueError: If meta.json is invalid
    """
    from cmrlab.services.issue_service import IssueService

    service = IssueService(repo_path)
    return service.load_issues()


def save_issue_collection(repo_path: Path, collection: IssueStateCollection) -> None:
    """Save issue collection to meta.json.

    Args:
        repo_path: Path to repository
        collection: IssueStateCollection to save
    """
    from cmrlab.services.issue_service import IssueService

    service = IssueService(repo_path)
    service.save_issues(collection)


# ============================================================================
# Issues Command Group (State-Based)
# ============================================================================


class IssuesCommands(Typer):
    """Command group for managing issues with state tracking."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def issues_callback(): # type: ignore[reportUnusedFunction]
            """Manage GitHub issues with local state tracking."""

        @self.command()
        def init() -> None: # type: ignore[reportUnusedFunction]
            """Initialize issues.json with org/local structure.

            Creates .chimera-lab/issues.json with new org/local format.

            Example:
                cmr repo issues init
            """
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

            # Create empty collection in new format
            from cmrlab.services.issue_service import IssueService
            from cmrlab.types.issues import IssueCollection

            service = IssueService(repo_path)
            collection = IssueCollection()
            service.save_issues(collection)

            console.print(f"[green]:check_mark:[/green] Initialized {issues_file.relative_to(repo_path)} with org/local format")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add issues: [cyan]cmr repo issues plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo issues create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo issues sync[/cyan]")

        @self.command()
        def info(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Display issues with sync status and GitHub synchronization state.

            Shows all issues with status tracking and indicates if repository is synchronized with GitHub.

            Examples:
                cmr repo issues info                  # All issues with sync status
                cmr repo issues info --conflicts      # Only conflicts
                cmr repo issues info --pending        # Only pending sync
                cmr repo issues info --json           # JSON output
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_issue_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Check if we have any issues (local or org groups)
            has_org_groups = len(collection.org) > 0
            has_local_issues = len(collection.local) > 0

            if not has_local_issues and not has_org_groups:
                console.print("[yellow]No issues found. Run 'cmr repo issues plan' to add issues.[/yellow]")
                raise typer.Exit(0)

            # Filter issues
            if conflicts:
                issues_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            elif pending:
                issues_to_show = collection.get_pending_sync()
            else:
                issues_to_show = collection.local

            if not issues_to_show and not has_org_groups:
                if pending:
                    console.print("[green]No pending issues[/green]")
                elif conflicts:
                    console.print("[green]No conflicts[/green]")
                raise typer.Exit(0)

            # Check sync status with GitHub
            pending_sync_count = len(collection.get_pending_sync())
            is_synced = pending_sync_count == 0

            if json_output:
                output = {
                    "total": len(issues_to_show),
                    "synced_with_remote": is_synced,
                    "pending_sync": pending_sync_count,
                    "org_groups": collection.org,
                    "issues": [issue.model_dump() for issue in issues_to_show]
                }
                console.print(dumps(output, indent=2))
                return

            # Helper function to create and populate table
            def create_issue_table(title: str, issues: List[IssueState]) -> Table:
                """Create a formatted table for issues."""
                table = Table(title=title)
                table.add_column("Local ID", style="cyan")
                table.add_column("GitHub ID", style="blue")
                table.add_column("Title", style="magenta")
                table.add_column("Status", style="yellow")
                table.add_column("State", style="green")
                table.add_column("Labels", style="dim")

                for issue in issues:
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
                        labels_str
                    )

                return table

            # Display org group issues if present
            if has_org_groups:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)

                    for group_name in collection.org:
                        # Resolve single group
                        group_issues = resolver.resolve_issue_groups([group_name])

                        if group_issues:
                            group_table = create_issue_table(
                                f":package: Organization Issues - Group: [bold]{group_name}[/bold]",
                                group_issues
                            )
                            console.print(group_table)
                            console.print(f"[dim]Total in group '{group_name}': {len(group_issues)} issues[/dim]\n")
                        else:
                            console.print(f"[yellow]Warning:[/yellow] Group '{group_name}' not found or empty\n")
                else:
                    console.print("[yellow]Warning:[/yellow] Could not determine organization root for group resolution\n")

            # Display local issues if present
            if issues_to_show:
                sync_indicator = "[green]:check_mark: Synced[/green]" if is_synced else f"[yellow]:warning: {pending_sync_count} pending[/yellow]"
                local_table = create_issue_table(
                    f":file_folder: Local Issues - {sync_indicator}",
                    issues_to_show
                )
                console.print(local_table)
                console.print(f"[dim]Total local: {len(issues_to_show)} issues[/dim]")

                # Summary by status
                by_status: Dict[StateStatus, int] = {}
                for issue in collection.local:
                    by_status[issue.status] = by_status.get(issue.status, 0) + 1

                if len(by_status) > 1:
                    console.print("\n[bold]Local Issues by Status:[/bold]")
                    for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                        console.print(f"  {status.value}: {count}")

        @self.command()
        def plan(
            title: Optional[str] = Option(None, "--title", "-t", help="Issue title"),
            body: Optional[str] = Option(None, "--body", "-b", help="Issue body/description"),
            milestone: Optional[str] = Option(None, "--milestone", "-m", help="Milestone title"),
            labels: Optional[str] = Option(None, "--labels", "-l", help="Comma-separated labels"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Plan a new issue locally (status: planned).

            Adds issue to local state without creating on GitHub.
            Use 'cmr repo issues create' to push to GitHub.

            Examples:
                cmr repo issues plan --title "Add authentication" --labels "enhancement,priority:high"
                cmr repo issues plan --interactive
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            collection = load_issue_collection(repo_path)

            # Interactive mode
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

            # Parse labels
            label_list = [l.strip() for l in labels.split(",")] if labels else []

            # Create issue state
            issue = IssueState(
                local_id=collection.get_next_local_id(),
                title=title,
                body=body,
                milestone=milestone,
                labels=label_list,
                status=StateStatus.PLANNED
            )

            collection.local.append(issue)
            save_issue_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Planned issue #{issue.local_id}: {issue.title}")
            console.print(f"[dim]Status: {issue.status.value}[/dim]")
            if issue.labels:
                console.print(f"[dim]Labels: {', '.join(issue.labels)}[/dim]")

        @self.command()
        def create(
            local_ids: Optional[str] = Option(None, "--ids", help="Comma-separated local IDs to create (default: all planned)"),
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Create planned issues on GitHub.

            Pushes issues with status 'planned' to GitHub via API.
            Updates status to 'created' and stores github_id.

            Examples:
                cmr repo issues create                  # Create all planned issues
                cmr repo issues create --ids 1,2,3      # Create specific issues
                cmr repo issues create --dry-run        # Preview
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_issue_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Determine which issues to create
            if local_ids:
                ids = [int(i.strip()) for i in local_ids.split(",")]
                issues_to_create = [collection.get_by_local_id(i) for i in ids]
                issues_to_create = [i for i in issues_to_create if i]  # Filter None
            else:
                issues_to_create = collection.filter_by_status(StateStatus.PLANNED)

            if not issues_to_create:
                console.print("[yellow]No issues to create[/yellow]")
                return

            # Get repository info from git
            owner, repo = get_repo_owner_and_name(repo_path)

            # Display table
            table = Table(title="Issues to Create" if not dry_run else "Issues Preview")
            table.add_column("Local ID", style="cyan")
            table.add_column("Title", style="magenta")
            table.add_column("Labels", style="yellow")
            table.add_column("Status", style="green")

            for issue in issues_to_create:
                labels_str = ", ".join(issue.labels) if issue.labels else ""
                table.add_row(
                    str(issue.local_id),
                    issue.title,
                    labels_str,
                    "Preview" if dry_run else "Pending"
                )

            console.print(table)

            if dry_run:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(issues_to_create)} issues would be created")
                return

            # Confirm
            if not questionary.confirm(f"Create {len(issues_to_create)} issues on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                return

            # Get GitHub backend (CLI or API)
            try:
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to initialize GitHub backend: {e}")
                raise typer.Exit(1)

            created_count = 0
            for issue in issues_to_create:
                try:
                    data = backend.create_issue(
                        title=issue.title,
                        body=issue.body or "",
                        labels=issue.labels,
                        milestone=issue.milestone
                    )

                    github_id = data["number"]
                    github_updated_at = data["updatedAt"] if "updatedAt" in data else data.get("updated_at")

                    # Update issue state
                    issue.mark_created(github_id, github_updated_at)
                    created_count += 1

                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {issue.title}")

                except Exception as e:
                    console.print(f"[red]:cross_mark:[/red] Failed to create '{issue.title}': {e}")

            # Save updated collection
            save_issue_collection(repo_path, collection)

            console.print(f"\n[bold green]Done:[/bold green] Created {created_count}/{len(issues_to_create)} issues")

        @self.command()
        def sync() -> None: # type: ignore[reportUnusedFunction]
            """Sync local issues with GitHub.

            Fetches all issues from GitHub and updates local state.
            Detects: new remote issues, updated issues, conflicts.

            Example:
                cmr repo issues sync
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_issue_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Fetch from GitHub using backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)

            console.print("[cyan]Fetching issues from GitHub...[/cyan]")

            try:
                github_issues = backend.list_issues(state="all")
            except Exception as e:
                print_error(f"Failed to fetch issues: {e}")
                raise typer.Exit(1)

            # Sync logic
            synced_count = 0
            new_count = 0
            conflict_count = 0

            for gh_issue in github_issues:
                github_id = gh_issue["number"]
                existing = collection.get_by_github_id(github_id)

                if existing:
                    # Update existing issue
                    if existing.status == StateStatus.SYNCED:
                        # Simple update
                        existing.title = gh_issue["title"]
                        existing.body = gh_issue.get("body")
                        existing.state = gh_issue["state"]
                        existing.labels = [l["name"] for l in gh_issue.get("labels", [])]
                        existing.mark_synced(gh_issue["updated_at"])
                        synced_count += 1
                    elif existing.status == StateStatus.UPDATED:
                        # Conflict: local changes + remote changes
                        existing.mark_conflict()
                        conflict_count += 1
                else:
                    # New issue from GitHub (not in local state)
                    new_issue = IssueState(
                        local_id=collection.get_next_local_id(),
                        github_id=github_id,
                        title=gh_issue["title"],
                        body=gh_issue.get("body"),
                        state=gh_issue["state"],
                        labels=[l["name"] for l in gh_issue.get("labels", [])],
                        status=StateStatus.SYNCED
                    )
                    new_issue.sync.mark_synced(gh_issue["updated_at"])
                    collection.local.append(new_issue)
                    new_count += 1

            # Save updated collection
            save_issue_collection(repo_path, collection)

            # Report
            console.print(f"\n[bold]Sync Summary:[/bold]")
            console.print(f"  Synced: {synced_count}")
            console.print(f"  New from GitHub: {new_count}")
            if conflict_count > 0:
                console.print(f"  [yellow]Conflicts: {conflict_count}[/yellow]")
                console.print("  Use [cyan]cmr repo issues status --conflicts[/cyan] to review")

        @self.command()
        def push(
            force: bool = Option(False, "--force", "-f", help="Force push, overwrite remote"),
            dry_run: bool = Option(False, "--dry-run", help="Preview changes without pushing"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Push local issues to GitHub.

            Creates/updates issues on GitHub based on local changes.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo issues push
                cmr repo issues push --dry-run
                cmr repo issues push --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.issue_service import IssueService
            service = IssueService(repo_path)

            try:
                collection = service.load_issues()
            except Exception as e:
                console.print(f"[bold red]Error loading issues:[/bold red] {e}")
                raise typer.Exit(1)

            # Get repository info
            owner, repo = get_repo_owner_and_name(repo_path)

            # Resolve org groups to actual issues
            all_issues = collection.local.copy()
            if collection.org:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)
                    org_issues = resolver.resolve_issue_groups(collection.org)
                    all_issues.extend(org_issues)

            # Check what needs to be pushed based on status
            to_create = [issue for issue in all_issues if issue.status == StateStatus.PLANNED]
            to_update = [issue for issue in all_issues if issue.status == StateStatus.UPDATED or (force and issue.github_id)]

            if not to_create and not to_update:
                console.print("[green]Nothing to push - all issues are synced[/green]")
                return

            console.print(f"[bold]Push Preview:[/bold]")
            if to_create:
                console.print(f"  • Create: {len(to_create)} new issues")
            if to_update:
                console.print(f"  • Update: {len(to_update)} existing issues")

            if dry_run:
                console.print("\n[yellow]Dry run - no changes will be made[/yellow]")
                return

            # Get GitHub backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)

            # Create new issues
            created = 0
            if to_create:
                console.print(f"\n[cyan]Creating {len(to_create)} issues...[/cyan]")

                for issue in to_create:
                    try:
                        data = backend.create_issue(
                            title=issue.title,
                            body=issue.body or "",
                            labels=issue.labels or []
                        )

                        issue.github_id = data["number"]
                        issue.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        issue.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        created += 1
                        console.print(f"[green]:check_mark:[/green] Created #{data['number']}: {issue.title}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to create '{issue.title}': {e}")

            # Update existing issues
            updated = 0
            if to_update:
                console.print(f"\n[cyan]Updating {len(to_update)} issues...[/cyan]")

                for issue in to_update:
                    try:
                        backend.update_issue(
                            number=issue.github_id,
                            title=issue.title,
                            body=issue.body or "",
                            labels=issue.labels or [],
                            state=issue.state or "open"
                        )

                        issue.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        issue.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated += 1
                        console.print(f"[green]:check_mark:[/green] Updated #{issue.github_id}: {issue.title}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to update #{issue.github_id}: {e}")

            # Save updated collection
            service.save_issues(collection)

            console.print(f"\n[bold green]Push complete:[/bold green]")
            console.print(f"  Created: {created}")
            console.print(f"  Updated: {updated}")

        @self.command()
        def pull(
            force: bool = Option(False, "--force", "-f", help="Force pull, overwrite local changes"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Pull issues from GitHub to local state.

            Fetches all issues from GitHub and updates local collection.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo issues pull
                cmr repo issues pull --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.issue_service import IssueService
            service = IssueService(repo_path)

            try:
                collection = service.load_issues()
            except Exception as e:
                console.print(f"[bold red]Error loading issues:[/bold red] {e}")
                raise typer.Exit(1)

            # Fetch from GitHub using backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
                console.print("[cyan]Fetching issues from GitHub...[/cyan]")
                github_issues = backend.list_issues(state="all")
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to fetch issues: {e}")
                raise typer.Exit(1)

            # Sync logic
            new_count = 0
            updated_count = 0
            skipped_count = 0

            for gh_issue in github_issues:
                github_id = gh_issue["number"]

                # Find existing local issue
                existing = None
                for issue in collection.local:
                    if issue.github_id == github_id:
                        existing = issue
                        break

                if existing:
                    # Update existing
                    if force or existing.status not in (StateStatus.PLANNED, StateStatus.UPDATED):
                        existing.title = gh_issue["title"]
                        existing.body = gh_issue.get("body")
                        existing.state = gh_issue["state"].lower()
                        existing.labels = [l["name"] for l in gh_issue.get("labels", [])]
                        existing.status = StateStatus.SYNCED
                        existing.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated_count += 1
                    else:
                        skipped_count += 1
                        console.print(f"[yellow]Skipped #{github_id}:[/yellow] has local modifications (use --force to overwrite)")
                else:
                    # New issue from GitHub
                    from cmrlab.types.state import IssueState, SyncMetadata
                    from datetime import datetime, timezone

                    new_id = service.get_next_local_id(collection)
                    now = datetime.now(timezone.utc).isoformat()
                    new_issue = IssueState(
                        local_id=new_id,
                        github_id=github_id,
                        status=StateStatus.SYNCED,
                        sync=SyncMetadata(
                            created_at=now,
                            updated_at=now,
                            synced_at=now
                        ),
                        title=gh_issue["title"],
                        body=gh_issue.get("body"),
                        state=gh_issue["state"].lower(),
                        labels=[l["name"] for l in gh_issue.get("labels", [])]
                    )
                    collection.local.append(new_issue)
                    new_count += 1

            # Save updated collection
            service.save_issues(collection)

            console.print(f"\n[bold green]Pull complete:[/bold green]")
            console.print(f"  New: {new_count}")
            console.print(f"  Updated: {updated_count}")
            if skipped_count > 0:
                console.print(f"  [yellow]Skipped (modified): {skipped_count}[/yellow]")

        @self.command()
        def update(
            local_id: int = Argument(..., help="Local ID of issue to update"),
            title: Optional[str] = Option(None, "--title", "-t", help="New title"),
            body: Optional[str] = Option(None, "--body", "-b", help="New body"),
            labels: Optional[str] = Option(None, "--labels", "-l", help="New labels (comma-separated)"),
            state: Optional[str] = Option(None, "--state", help="New state (open/closed)"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Update a local issue.

            Modifies local issue and marks status as 'updated'.
            Use --push to immediately sync to GitHub.

            Examples:
                cmr repo issues update 1 --title "New title"
                cmr repo issues update 2 --labels "bug,priority:high" --push
                cmr repo issues update 3 --state closed --push
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_issue_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Find issue
            issue = collection.get_by_local_id(local_id)
            if not issue:
                print_error(f"Issue #{local_id} not found")
                raise typer.Exit(1)

            # Apply updates
            if title:
                issue.title = title
            if body is not None:
                issue.body = body
            if labels:
                issue.labels = [l.strip() for l in labels.split(",")]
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

                # Push to GitHub
                try:
                    from cmrlab.services.github_operations_service import get_github_backend
                    backend = get_github_backend(repo_path)

                    backend.update_issue(
                        number=issue.github_id,
                        title=issue.title,
                        body=issue.body or "",
                        labels=issue.labels,
                        state=issue.state
                    )
                    response.raise_for_status()

                    data = response.json()
                    issue.mark_synced(data["updated_at"])
                    save_issue_collection(repo_path, collection)

                    console.print(f"[green]:check_mark:[/green] Pushed to GitHub: #{issue.github_id}")

                except Exception as e:
                    print_error(f"Failed to push to GitHub: {e}")
                    raise typer.Exit(1)

        @self.command()
        def delete(
            issue_id: int = typer.Argument(..., help="Local issue ID to delete"),
            force: bool = Option(False, "--force", "-f", help="Skip confirmation"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Delete a local issue.

            Removes issue from local state. Does not affect GitHub.

            Examples:
                cmr repo issues delete 1
                cmr repo issues delete 2 --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_issue_collection(repo_path)
            except (FileNotFoundError, ValueError):
                raise typer.Exit(1)

            # Find issue
            issue_to_delete = None
            issue_index = None
            for idx, issue in enumerate(collection.local):
                if issue.local_id == issue_id:
                    issue_to_delete = issue
                    issue_index = idx
                    break

            if not issue_to_delete:
                print_error(f"Issue #{issue_id} not found in local state")
                raise typer.Exit(1)

            # Confirmation
            if not force:
                import questionary
                confirm = questionary.confirm(
                    f"Delete issue #{issue_id}: {issue_to_delete.title}?",
                    default=False
                ).ask()

                if not confirm:
                    console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)

            # Delete from collection
            collection.local.pop(issue_index)

            # Save
            save_issue_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Deleted issue #{issue_id}: {issue_to_delete.title}")


# ============================================================================
# Helper Functions for Milestone State Management
# ============================================================================


def load_milestone_collection(repo_path: Path) -> MilestoneStateCollection:
    """Load milestone collection from .chimera-lab/meta.json.

    Args:
        repo_path: Path to repository

    Returns:
        MilestoneStateCollection

    Raises:
        FileNotFoundError: If meta.json doesn't exist
        ValueError: If meta.json is invalid
    """
    from cmrlab.services.milestone_service import MilestoneService

    service = MilestoneService(repo_path)
    return service.load_milestones()


def save_milestone_collection(repo_path: Path, collection: MilestoneStateCollection) -> None:
    """Save milestone collection to .chimera-lab/milestones.json.

    Args:
        repo_path: Path to repository
        collection: MilestoneStateCollection to save
    """
    from cmrlab.services.milestone_service import MilestoneService

    service = MilestoneService(repo_path)
    service.save_milestones(collection)


# ============================================================================
# Milestones Command Group (State-Based)
# ============================================================================


class MilestonesCommands(Typer):
    """Command group for managing milestones with state tracking."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def milestones_callback(): # type: ignore[reportUnusedFunction]
            """Manage GitHub milestones with local state tracking."""

        @self.command()
        def init() -> None: # type: ignore[reportUnusedFunction]
            """Initialize milestones.json with state management structure.

            Creates .chimera-lab/milestones.json with MilestoneStateCollection schema.

            Example:
                cmr repo milestones init
            """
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

            # Create empty collection
            collection = MilestoneStateCollection()
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Initialized {milestones_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add milestones: [cyan]cmr repo milestones plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo milestones create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo milestones sync[/cyan]")

        @self.command()
        def info(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Display milestones with sync status and GitHub synchronization state.

            Shows all milestones with status tracking and indicates if repository is synchronized with GitHub.

            Examples:
                cmr repo milestones info                  # All milestones with sync status
                cmr repo milestones info --conflicts      # Only conflicts
                cmr repo milestones info --pending        # Only pending sync
                cmr repo milestones info --json           # JSON output
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Check if we have any milestones (local or org groups)
            has_org_groups = len(collection.org) > 0
            has_local_milestones = len(collection.local) > 0

            if not has_local_milestones and not has_org_groups:
                console.print("[yellow]No milestones found. Run 'cmr repo milestones plan' to add milestones.[/yellow]")
                raise typer.Exit(0)

            # Filter milestones
            if conflicts:
                milestones_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            elif pending:
                milestones_to_show = collection.get_pending_sync()
            else:
                milestones_to_show = collection.local

            if not milestones_to_show and not has_org_groups:
                if pending:
                    console.print("[green]No pending milestones[/green]")
                elif conflicts:
                    console.print("[green]No conflicts[/green]")
                raise typer.Exit(0)

            # Check sync status with GitHub
            pending_sync_count = len(collection.get_pending_sync())
            is_synced = pending_sync_count == 0

            if json_output:
                output = {
                    "total": len(milestones_to_show),
                    "synced_with_remote": is_synced,
                    "pending_sync": pending_sync_count,
                    "org_groups": collection.org,
                    "milestones": [ms.model_dump() for ms in milestones_to_show]
                }
                console.print(dumps(output, indent=2))
                return

            # Helper function to create and populate table
            def create_milestone_table(title: str, milestones: List[MilestoneState]) -> Table:
                """Create a formatted table for milestones."""
                table = Table(title=title)
                table.add_column("Local ID", style="cyan")
                table.add_column("GitHub ID", style="blue")
                table.add_column("Title", style="magenta")
                table.add_column("Status", style="yellow")
                table.add_column("State", style="green")
                table.add_column("Progress", style="dim")
                table.add_column("Due Date", style="dim")

                for ms in milestones:
                    github_id_str = str(ms.github_id) if ms.github_id else "-"
                    status_str = ms.status.value
                    if ms.status == StateStatus.CONFLICT:
                        status_str = f"[red]{status_str}[/red]"
                    elif ms.status.is_pending_sync():
                        status_str = f"[yellow]{status_str}[/yellow]"
                    else:
                        status_str = f"[green]{status_str}[/green]"

                    # Calculate progress
                    total_issues = ms.open_issues + ms.closed_issues
                    if total_issues > 0:
                        progress_str = f"{ms.closed_issues}/{total_issues} ({ms.completion_percentage():.0f}%)"
                    else:
                        progress_str = "-"

                    due_str = ms.due_on[:10] if ms.due_on else "-"

                    table.add_row(
                        str(ms.local_id),
                        github_id_str,
                        ms.title[:40],
                        status_str,
                        ms.state,
                        progress_str,
                        due_str
                    )

                return table

            # Display org group milestones if present
            if has_org_groups:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)

                    for group_name in collection.org:
                        # Resolve single group
                        group_milestones = resolver.resolve_milestone_groups([group_name])

                        if group_milestones:
                            group_table = create_milestone_table(
                                f":package: Organization Milestones - Group: [bold]{group_name}[/bold]",
                                group_milestones
                            )
                            console.print(group_table)
                            console.print(f"[dim]Total in group '{group_name}': {len(group_milestones)} milestones[/dim]\n")
                        else:
                            console.print(f"[yellow]Warning:[/yellow] Group '{group_name}' not found or empty\n")
                else:
                    console.print("[yellow]Warning:[/yellow] Could not determine organization root for group resolution\n")

            # Display local milestones if present
            if milestones_to_show:
                sync_indicator = "[green]:check_mark: Synced[/green]" if is_synced else f"[yellow]:warning: {pending_sync_count} pending[/yellow]"
                local_table = create_milestone_table(
                    f":file_folder: Local Milestones - {sync_indicator}",
                    milestones_to_show
                )
                console.print(local_table)
                console.print(f"[dim]Total local: {len(milestones_to_show)} milestones[/dim]")

                # Summary by status
                by_status: Dict[StateStatus, int] = {}
                for ms in collection.local:
                    by_status[ms.status] = by_status.get(ms.status, 0) + 1

                if len(by_status) > 1:
                    console.print("\n[bold]Local Milestones by Status:[/bold]")
                    for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                        console.print(f"  {status.value}: {count}")

        @self.command()
        def plan(
            title: Optional[str] = Option(None, "--title", "-t", help="Milestone title"),
            description: Optional[str] = Option(None, "--description", "-d", help="Milestone description"),
            due_on: Optional[str] = Option(None, "--due-on", help="Due date (ISO 8601: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ)"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Plan a new milestone locally (status: planned).

            Adds milestone to local state without creating on GitHub.
            Use 'cmr repo milestones create' to push to GitHub.

            Examples:
                cmr repo milestones plan --title "v1.0" --due-on "2025-12-31"
                cmr repo milestones plan --interactive
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Interactive mode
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
                # Simple validation - accept YYYY-MM-DD or ISO 8601
                if not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                    print_error("Due date must be in format YYYY-MM-DD or ISO 8601")
                    raise typer.Exit(1)
                # Ensure it ends with timezone if not just date
                if 'T' in due_on and not (due_on.endswith('Z') or '+' in due_on or due_on.count('-') > 2):
                    due_on = due_on + 'Z'
                elif 'T' not in due_on:
                    due_on = due_on + 'T23:59:59Z'

            # Create milestone state
            milestone = MilestoneState(
                local_id=collection.get_next_local_id(),
                title=title,
                description=description,
                due_on=due_on,
                status=StateStatus.PLANNED
            )

            collection.local.append(milestone)
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Planned milestone #{milestone.local_id}: {milestone.title}")
            console.print(f"[dim]Status: {milestone.status.value}[/dim]")
            if milestone.due_on:
                console.print(f"[dim]Due: {milestone.due_on}[/dim]")

        @self.command()
        def create(
            local_ids: Optional[str] = Option(None, "--ids", help="Comma-separated local IDs to create (default: all planned)"),
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Create planned milestones on GitHub.

            Pushes milestones with status 'planned' to GitHub via API.
            Updates status to 'created' and stores github_id.

            Examples:
                cmr repo milestones create                  # Create all planned milestones
                cmr repo milestones create --ids 1,2        # Create specific milestones
                cmr repo milestones create --dry-run        # Preview
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Determine which milestones to create
            if local_ids:
                ids = [int(i.strip()) for i in local_ids.split(",")]
                milestones_to_create = [collection.get_by_local_id(i) for i in ids]
                milestones_to_create = [m for m in milestones_to_create if m]  # Filter None
            else:
                milestones_to_create = collection.filter_by_status(StateStatus.PLANNED)

            if not milestones_to_create:
                console.print("[yellow]No milestones to create[/yellow]")
                return

            # Get repository info from git
            owner, repo = get_repo_owner_and_name(repo_path)

            # Display table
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
                    "Preview" if dry_run else "Pending"
                )

            console.print(table)

            if dry_run:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(milestones_to_create)} milestones would be created")
                return

            # Confirm
            if not questionary.confirm(f"Create {len(milestones_to_create)} milestones on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                return

            # Get GitHub backend (CLI or API)
            try:
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to initialize GitHub backend: {e}")
                raise typer.Exit(1)

            created_count = 0
            for milestone in milestones_to_create:
                try:
                    data = backend.create_milestone(
                        title=milestone.title,
                        state=milestone.state,
                        description=milestone.description or "",
                        due_on=milestone.due_on
                    )

                    github_id = data["number"]
                    github_updated_at = data["updated_at"]

                    # Update milestone state
                    milestone.mark_created(github_id, github_updated_at)
                    created_count += 1

                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {milestone.title}")

                except Exception as e:
                    console.print(f"[red]:cross_mark:[/red] Failed to create '{milestone.title}': {e}")

            # Save updated collection
            save_milestone_collection(repo_path, collection)

            console.print(f"\n[bold green]Done:[/bold green] Created {created_count}/{len(milestones_to_create)} milestones")

        @self.command()
        def sync() -> None: # type: ignore[reportUnusedFunction]
            """Sync local milestones with GitHub.

            Fetches all milestones from GitHub and updates local state.
            Detects: new remote milestones, updated milestones, conflicts.
            Updates progress tracking (open/closed issues).

            Example:
                cmr repo milestones sync
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Get repository info
            owner, repo = get_repo_owner_and_name(repo_path)

            # Fetch from GitHub
            try:
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to initialize GitHub backend: {e}")
                raise typer.Exit(1)

            console.print("[cyan]Fetching milestones from GitHub...[/cyan]")

            try:
                github_milestones = backend.list_milestones(state="all")
            except Exception as e:
                print_error(f"Failed to fetch milestones: {e}")
                raise typer.Exit(1)

            # Sync logic
            synced_count = 0
            new_count = 0
            conflict_count = 0

            for gh_ms in github_milestones:
                github_id = gh_ms["number"]
                existing = collection.get_by_github_id(github_id)

                if existing:
                    # Update existing milestone
                    if existing.status == StateStatus.SYNCED:
                        # Simple update
                        existing.title = gh_ms["title"]
                        existing.description = gh_ms.get("description")
                        existing.due_on = gh_ms.get("due_on")
                        existing.state = gh_ms["state"]
                        existing.open_issues = gh_ms.get("open_issues", 0)
                        existing.closed_issues = gh_ms.get("closed_issues", 0)
                        existing.mark_synced(gh_ms["updated_at"])
                        synced_count += 1
                    elif existing.status == StateStatus.UPDATED:
                        # Conflict: local changes + remote changes
                        existing.mark_conflict()
                        conflict_count += 1
                else:
                    # New milestone from GitHub (not in local state)
                    new_milestone = MilestoneState(
                        local_id=collection.get_next_local_id(),
                        github_id=github_id,
                        title=gh_ms["title"],
                        description=gh_ms.get("description"),
                        due_on=gh_ms.get("due_on"),
                        state=gh_ms["state"],
                        open_issues=gh_ms.get("open_issues", 0),
                        closed_issues=gh_ms.get("closed_issues", 0),
                        status=StateStatus.SYNCED
                    )
                    new_milestone.sync.mark_synced(gh_ms["updated_at"])
                    collection.local.append(new_milestone)
                    new_count += 1

            # Save updated collection
            save_milestone_collection(repo_path, collection)

            # Report
            console.print(f"\n[bold]Sync Summary:[/bold]")
            console.print(f"  Synced: {synced_count}")
            console.print(f"  New from GitHub: {new_count}")
            if conflict_count > 0:
                console.print(f"  [yellow]Conflicts: {conflict_count}[/yellow]")
                console.print("  Use [cyan]cmr repo milestones status --conflicts[/cyan] to review")

        @self.command()
        def push(
            force: bool = Option(False, "--force", "-f", help="Force push, overwrite remote"),
            dry_run: bool = Option(False, "--dry-run", help="Preview changes without pushing"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Push local milestones to GitHub.

            Creates/updates milestones on GitHub based on local changes.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo milestones push
                cmr repo milestones push --dry-run
                cmr repo milestones push --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.milestone_service import MilestoneService
            service = MilestoneService(repo_path)

            try:
                collection = service.load_milestones()
            except Exception as e:
                console.print(f"[bold red]Error loading milestones:[/bold red] {e}")
                raise typer.Exit(1)

            # Get repository info
            owner, repo = get_repo_owner_and_name(repo_path)

            # Resolve org groups to actual milestones
            all_milestones = collection.local.copy()
            if collection.org:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)
                    org_milestones = resolver.resolve_milestone_groups(collection.org)
                    all_milestones.extend(org_milestones)

            # Check what needs to be pushed based on status
            to_create = [ms for ms in all_milestones if ms.status == StateStatus.PLANNED]
            to_update = [ms for ms in all_milestones if ms.status == StateStatus.UPDATED or (force and ms.github_id)]

            if not to_create and not to_update:
                console.print("[green]Nothing to push - all milestones are synced[/green]")
                return

            console.print(f"[bold]Push Preview:[/bold]")
            if to_create:
                console.print(f"  • Create: {len(to_create)} new milestones")
            if to_update:
                console.print(f"  • Update: {len(to_update)} existing milestones")

            if dry_run:
                console.print("\n[yellow]Dry run - no changes will be made[/yellow]")
                return

            # Get GitHub backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)

            # Create new milestones
            created = 0
            if to_create:
                console.print(f"\n[cyan]Creating {len(to_create)} milestones...[/cyan]")

                for ms in to_create:
                    try:
                        result = backend.create_milestone(
                            title=ms.title,
                            description=ms.description or "",
                            state=ms.state or "open",
                            due_on=ms.due_on
                        )

                        ms.github_id = result["number"]
                        ms.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        ms.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        created += 1
                        console.print(f"[green]:check_mark:[/green] Created #{result['number']}: {ms.title}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to create '{ms.title}': {e}")

            # Update existing milestones
            updated = 0
            if to_update:
                console.print(f"\n[cyan]Updating {len(to_update)} milestones...[/cyan]")

                for ms in to_update:
                    try:
                        backend.update_milestone(
                            number=ms.github_id,
                            title=ms.title,
                            description=ms.description or "",
                            state=ms.state or "open",
                            due_on=ms.due_on
                        )

                        ms.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        ms.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated += 1
                        console.print(f"[green]:check_mark:[/green] Updated #{ms.github_id}: {ms.title}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to update #{ms.github_id}: {e}")

            # Save updated collection
            service.save_milestones(collection)

            console.print(f"\n[bold green]Push complete:[/bold green]")
            console.print(f"  Created: {created}")
            console.print(f"  Updated: {updated}")

        @self.command()
        def pull(
            force: bool = Option(False, "--force", "-f", help="Force pull, overwrite local changes"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Pull milestones from GitHub to local state.

            Fetches all milestones from GitHub and updates local collection.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo milestones pull
                cmr repo milestones pull --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.milestone_service import MilestoneService
            service = MilestoneService(repo_path)

            try:
                collection = service.load_milestones()
            except Exception as e:
                console.print(f"[bold red]Error loading milestones:[/bold red] {e}")
                raise typer.Exit(1)

            # Fetch from GitHub using backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
                console.print("[cyan]Fetching milestones from GitHub...[/cyan]")
                github_milestones = backend.list_milestones(state="all")
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to fetch milestones: {e}")
                raise typer.Exit(1)

            # Sync logic
            new_count = 0
            updated_count = 0
            skipped_count = 0

            for gh_ms in github_milestones:
                github_id = gh_ms["number"]

                # Find existing local milestone
                existing = None
                for ms in collection.local:
                    if ms.github_id == github_id:
                        existing = ms
                        break

                if existing:
                    # Update existing
                    if force or existing.status not in (StateStatus.PLANNED, StateStatus.UPDATED):
                        existing.title = gh_ms["title"]
                        existing.description = gh_ms.get("description")
                        existing.due_on = gh_ms.get("due_on")
                        existing.state = gh_ms["state"].lower()
                        existing.open_issues = gh_ms.get("open_issues", 0)
                        existing.closed_issues = gh_ms.get("closed_issues", 0)
                        existing.status = StateStatus.SYNCED
                        existing.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated_count += 1
                    else:
                        skipped_count += 1
                        console.print(f"[yellow]Skipped #{github_id}:[/yellow] has local modifications (use --force to overwrite)")
                else:
                    # New milestone from GitHub
                    from cmrlab.types.state import MilestoneState, SyncMetadata
                    from datetime import datetime, timezone

                    new_id = service.get_next_local_id(collection)
                    now = datetime.now(timezone.utc).isoformat()
                    new_ms = MilestoneState(
                        local_id=new_id,
                        github_id=github_id,
                        status=StateStatus.SYNCED,
                        sync=SyncMetadata(
                            created_at=now,
                            updated_at=now,
                            synced_at=now
                        ),
                        title=gh_ms["title"],
                        description=gh_ms.get("description"),
                        due_on=gh_ms.get("due_on"),
                        state=gh_ms["state"].lower()
                    )
                    collection.local.append(new_ms)
                    new_count += 1

            # Save updated collection
            service.save_milestones(collection)

            console.print(f"\n[bold green]Pull complete:[/bold green]")
            console.print(f"  New: {new_count}")
            console.print(f"  Updated: {updated_count}")
            if skipped_count > 0:
                console.print(f"  [yellow]Skipped (modified): {skipped_count}[/yellow]")

        @self.command()
        def update(
            local_id: int = Argument(..., help="Local ID of milestone to update"),
            title: Optional[str] = Option(None, "--title", "-t", help="New title"),
            description: Optional[str] = Option(None, "--description", "-d", help="New description"),
            due_on: Optional[str] = Option(None, "--due-on", help="New due date (ISO 8601)"),
            state: Optional[str] = Option(None, "--state", help="New state (open/closed)"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Update a local milestone.

            Modifies local milestone and marks status as 'updated'.
            Use --push to immediately sync to GitHub.

            Examples:
                cmr repo milestones update 1 --title "v1.0 - Release"
                cmr repo milestones update 2 --due-on "2025-12-31" --push
                cmr repo milestones update 3 --state closed --push
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Find milestone
            milestone = collection.get_by_local_id(local_id)
            if not milestone:
                print_error(f"Milestone #{local_id} not found")
                raise typer.Exit(1)

            # Apply updates
            if title:
                milestone.title = title
            if description is not None:
                milestone.description = description
            if due_on is not None:
                # Validate format
                if due_on and not re.match(r'^\d{4}-\d{2}-\d{2}', due_on):
                    print_error("Due date must be in format YYYY-MM-DD or ISO 8601")
                    raise typer.Exit(1)
                # Ensure timezone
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

                # Push to GitHub using backend
                try:
                    from cmrlab.services.github_operations_service import get_github_backend
                    backend = get_github_backend(repo_path)

                    # Update milestone on GitHub
                    backend.update_milestone(
                        number=milestone.github_id,
                        title=milestone.title,
                        description=milestone.description or "",
                        state=milestone.state,
                        due_on=milestone.due_on
                    )

                    # Mark as synced (note: update_milestone doesn't return updated_at, using current time)
                    from datetime import datetime, timezone
                    milestone.mark_synced(datetime.now(timezone.utc).isoformat())
                    save_milestone_collection(repo_path, collection)

                    console.print(f"[green]:check_mark:[/green] Pushed to GitHub: #{milestone.github_id}")

                except Exception as e:
                    print_error(f"Failed to push to GitHub: {e}")
                    raise typer.Exit(1)

        @self.command()
        def delete(
            milestone_id: int = typer.Argument(..., help="Local milestone ID to delete"),
            force: bool = Option(False, "--force", "-f", help="Skip confirmation"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Delete a local milestone.

            Removes milestone from local state. Does not affect GitHub.

            Examples:
                cmr repo milestones delete 1
                cmr repo milestones delete 2 --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_milestone_collection(repo_path)
            except (FileNotFoundError, ValueError):
                raise typer.Exit(1)

            # Find milestone
            milestone_to_delete = None
            milestone_index = None
            for idx, milestone in enumerate(collection.local):
                if milestone.local_id == milestone_id:
                    milestone_to_delete = milestone
                    milestone_index = idx
                    break

            if not milestone_to_delete:
                print_error(f"Milestone #{milestone_id} not found in local state")
                raise typer.Exit(1)

            # Confirmation
            if not force:
                import questionary
                confirm = questionary.confirm(
                    f"Delete milestone #{milestone_id}: {milestone_to_delete.title}?",
                    default=False
                ).ask()

                if not confirm:
                    console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)

            # Delete from collection
            collection.local.pop(milestone_index)

            # Save
            save_milestone_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Deleted milestone #{milestone_id}: {milestone_to_delete.title}")



# ============================================================================
# Helper Functions for Label State Management
# ============================================================================


def load_label_collection(repo_path: Path) -> LabelStateCollection:
    """Load label collection from .chimera-lab/meta.json.

    Args:
        repo_path: Path to repository

    Returns:
        LabelStateCollection

    Raises:
        FileNotFoundError: If meta.json doesn't exist
        ValueError: If meta.json is invalid
    """
    from cmrlab.services.label_service import LabelService

    service = LabelService(repo_path)
    return service.load_labels()


def save_label_collection(repo_path: Path, collection: LabelStateCollection) -> None:
    """Save label collection to .chimera-lab/labels.json.

    Args:
        repo_path: Path to repository
        collection: LabelStateCollection to save
    """
    from cmrlab.services.label_service import LabelService

    service = LabelService(repo_path)
    service.save_labels(collection)


# ============================================================================
# Labels Command Group (State-Based)
# ============================================================================


class LabelsCommands(Typer):
    """Command group for managing labels with state tracking."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def labels_callback(): # type: ignore[reportUnusedFunction]
            """Manage GitHub labels with local state tracking."""

        @self.command()
        def init() -> None: # type: ignore[reportUnusedFunction]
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
                    raise typer.Exit(0)

            # Create empty collection
            collection = LabelStateCollection()
            save_label_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Initialized {labels_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add labels: [cyan]cmr repo labels plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo labels create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo labels sync[/cyan]")

        @self.command()
        def info(
            pending: bool = Option(False, "--pending", help="Show only pending labels (needs sync)"),
            conflicts: bool = Option(False, "--conflicts", help="Show only labels with conflicts"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Display labels with sync status and GitHub synchronization state.

            Shows all labels with status tracking and indicates if repository is synchronized with GitHub.

            Examples:
                cmr repo labels info                  # All labels with sync status
                cmr repo labels info --conflicts      # Only conflicts
                cmr repo labels info --pending        # Only pending sync
                cmr repo labels info --json           # JSON output
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_label_collection(repo_path)
            except (FileNotFoundError, ValueError):
                # Error message already printed by MetadataService
                raise typer.Exit(1)

            # Check if we have any labels (local or org groups)
            has_org_groups = len(collection.org) > 0
            has_local_labels = len(collection.local) > 0

            if not has_local_labels and not has_org_groups:
                console.print("[yellow]No labels found. Run 'cmr repo labels plan' to add labels.[/yellow]")
                raise typer.Exit(0)

            # Filter labels
            if conflicts:
                labels_to_show = collection.filter_by_status(StateStatus.CONFLICT)
            elif pending:
                labels_to_show = collection.get_pending_sync()
            else:
                labels_to_show = collection.local

            if not labels_to_show and not has_org_groups:
                if pending:
                    console.print("[green]No pending labels[/green]")
                elif conflicts:
                    console.print("[green]No conflicts[/green]")
                raise typer.Exit(0)

            # Check sync status with GitHub
            pending_sync_count = len(collection.get_pending_sync())
            is_synced = pending_sync_count == 0

            # JSON output
            if json_output:
                output = {
                    "total": len(labels_to_show),
                    "synced_with_remote": is_synced,
                    "pending_sync": pending_sync_count,
                    "org_groups": collection.org,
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
                raise typer.Exit(0)

            # Helper function to create and populate table
            def create_label_table(title: str, labels: List[LabelState]) -> Table:
                """Create a formatted table for labels."""
                table = Table(title=title)
                table.add_column("Local ID", style="cyan", no_wrap=True)
                table.add_column("GitHub ID", style="blue")
                table.add_column("Name", style="magenta")
                table.add_column("Status", style="yellow")
                table.add_column("Color", style="green")
                table.add_column("Description")

                for label in labels:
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

                    # Color preview block with hex code
                    color_hex = label.color.lstrip('#')
                    color_display = f"[#{color_hex}]█[/#{color_hex}] #{color_hex}"

                    table.add_row(
                        str(label.local_id),
                        github_id_str,
                        label.name,
                        status_str,
                        color_display,
                        desc_str
                    )

                return table

            # Display org group labels if present
            if has_org_groups:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)

                    for group_name in collection.org:
                        # Resolve single group
                        group_labels = resolver.resolve_label_groups([group_name])

                        if group_labels:
                            group_table = create_label_table(
                                f":package: Organization Labels - Group: [bold]{group_name}[/bold]",
                                group_labels
                            )
                            console.print(group_table)
                            console.print(f"[dim]Total in group '{group_name}': {len(group_labels)} labels[/dim]\n")
                        else:
                            console.print(f"[yellow]Warning:[/yellow] Group '{group_name}' not found or empty\n")
                else:
                    console.print("[yellow]Warning:[/yellow] Could not determine organization root for group resolution\n")

            # Display local labels if present
            if labels_to_show:
                sync_indicator = "[green]:check_mark: Synced[/green]" if is_synced else f"[yellow]:warning: {pending_sync_count} pending[/yellow]"
                local_table = create_label_table(
                    f":file_folder: Local Labels - {sync_indicator}",
                    labels_to_show
                )
                console.print(local_table)
                console.print(f"[dim]Total local: {len(labels_to_show)} labels[/dim]")

                # Summary by status
                by_status: Dict[StateStatus, int] = {}
                for label in collection.local:
                    by_status[label.status] = by_status.get(label.status, 0) + 1

                if len(by_status) > 1:
                    console.print("\n[bold]Local Labels by Status:[/bold]")
                    for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                        console.print(f"  {status.value}: {count}")

        @self.command()
        def plan(
            name: Optional[str] = Option(None, "--name", "-n", help="Label name"),
            color: Optional[str] = Option(None, "--color", "-c", help="Label color (hex: RRGGBB or #RRGGBB)"),
            description: Optional[str] = Option(None, "--description", "-d", help="Label description"),
            interactive: bool = Option(False, "--interactive", "-i", help="Interactive mode"),
        ) -> None: # type: ignore[reportUnusedFunction]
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
                        raise typer.Exit(0)

                if not color:
                    color = questionary.text("Label color (hex: RRGGBB):").ask()
                    if not color:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise typer.Exit(0)

                if not description:
                    description = questionary.text("Label description (optional):").ask()

            # Validate name is not empty
            if not name or not name.strip():
                print_error("Label name cannot be empty")
                raise typer.Exit(1)

            # Validate color
            if not color:
                print_error("Label color is required")
                raise typer.Exit(1)

            # Normalize color (remove # if present)
            color = color.lstrip("#")

            # Check for duplicates
            for label in collection.local:
                if label.name.lower() == name.lower():
                    print_error(f"Label '{name}' already exists (local_id: {label.local_id})")
                    raise typer.Exit(1)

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
                raise typer.Exit(1)

            collection.local.append(label)
            save_label_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Planned label #{label.local_id}: {label.name}")
            console.print(f"  Color: #{label.color}")
            if label.description:
                console.print(f"  Description: {label.description}")
            console.print(f"  Status: {label.status.value}")

        @self.command()
        def create(
            dry_run: bool = Option(False, "--dry-run", help="Preview without creating"),
        ) -> None: # type: ignore[reportUnusedFunction]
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
            planned_labels = [l for l in collection.local if l.status == StateStatus.PLANNED]

            if not planned_labels:
                console.print("[yellow]No labels to create[/yellow]")
                raise typer.Exit(0)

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
                raise typer.Exit(0)

            # Confirm
            if not questionary.confirm(f"Create {len(planned_labels)} labels on GitHub?", default=True).ask():
                console.print("[yellow]Cancelled[/yellow]")
                raise typer.Exit(0)

            # Get GitHub backend (CLI or API)
            try:
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to initialize GitHub backend: {e}")
                raise typer.Exit(1)

            # Create labels on GitHub
            created_count = 0
            for label in planned_labels:
                try:
                    # Create label using backend
                    gh_label = backend.create_label(
                        name=label.name,
                        color=label.color,
                        description=label.description or ""
                    )

                    # Update label with GitHub ID
                    label.github_id = gh_label["id"]
                    label.mark_created()

                    console.print(f"[green]:check_mark:[/green] Created label #{label.local_id}: {label.name} (GitHub ID: {label.github_id})")
                    created_count += 1

                except Exception as e:
                    print_error(f"Failed to create label '{label.name}': {e}")

            # Save updated collection
            if created_count > 0:
                save_label_collection(repo_path, collection)
                console.print(f"\n[green]:check_mark:[/green] Created {created_count}/{len(planned_labels)} labels")
            else:
                console.print("\n[yellow]No labels were created[/yellow]")

        @self.command()
        def sync() -> None: # type: ignore[reportUnusedFunction]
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

            # Get repo owner/name from git remote (for display purposes)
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
                    raise typer.Exit(1)
                owner, repo_name = match.groups()
            except subprocess.CalledProcessError as e:
                print_error(f"Failed to get git remote: {e}")
                raise typer.Exit(1)

            # Get GitHub backend (CLI or API)
            try:
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to initialize GitHub backend: {e}")
                raise typer.Exit(1)

            # Fetch labels from GitHub
            try:
                gh_labels = backend.list_labels()
            except Exception as e:
                print_error(f"Failed to fetch labels from GitHub: {e}")
                raise typer.Exit(1)

            # Build mapping of github_id -> label
            local_by_github_id: Dict[int, LabelState] = {}
            for label in collection.local:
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
                    collection.local.append(new_label)
                    synced_count += 1

            # Save updated collection
            save_label_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Synced {synced_count} labels from GitHub")
            if conflict_count > 0:
                console.print(f"[yellow]:warning:[/yellow] {conflict_count} conflicts detected (status: conflict)")

        @self.command()
        def push(
            force: bool = Option(False, "--force", "-f", help="Force push, overwrite remote"),
            dry_run: bool = Option(False, "--dry-run", help="Preview changes without pushing"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Push local labels to GitHub.

            Creates/updates labels on GitHub based on local changes.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo labels push
                cmr repo labels push --dry-run
                cmr repo labels push --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.label_service import LabelService
            service = LabelService(repo_path)

            try:
                collection = service.load_labels()
            except Exception as e:
                console.print(f"[bold red]Error loading labels:[/bold red] {e}")
                raise typer.Exit(1)

            # Get repository info
            owner, repo = get_repo_owner_and_name(repo_path)

            # Resolve org groups to actual labels
            all_labels = collection.local.copy()
            if collection.org:
                from cmrlab.services.group_resolution_service import GroupResolutionService
                from cmrlab.core.path_resolver import PathResolver

                org_root = PathResolver.get_org_path()
                if org_root:
                    resolver = GroupResolutionService(org_root)
                    org_labels = resolver.resolve_label_groups(collection.org)
                    all_labels.extend(org_labels)

            # Check what needs to be pushed based on status
            to_create = [label for label in all_labels if label.status == StateStatus.PLANNED]
            to_update = [label for label in all_labels if label.status == StateStatus.UPDATED or (force and label.github_id)]

            if not to_create and not to_update:
                console.print("[green]Nothing to push - all labels are synced[/green]")
                return

            console.print(f"[bold]Push Preview:[/bold]")
            if to_create:
                console.print(f"  • Create: {len(to_create)} new labels")
            if to_update:
                console.print(f"  • Update: {len(to_update)} existing labels")

            if dry_run:
                console.print("\n[yellow]Dry run - no changes will be made[/yellow]")
                return

            # Get GitHub backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)

            # Create new labels
            created = 0
            if to_create:
                console.print(f"\n[cyan]Creating {len(to_create)} labels...[/cyan]")

                for label in to_create:
                    try:
                        data = backend.create_label(
                            name=label.name,
                            color=label.color.lstrip("#"),
                            description=label.description or ""
                        )

                        label.github_id = data["id"]
                        label.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        label.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        created += 1
                        console.print(f"[green]:check_mark:[/green] Created: {label.name}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to create '{label.name}': {e}")

            # Update existing labels
            updated = 0
            if to_update:
                console.print(f"\n[cyan]Updating {len(to_update)} labels...[/cyan]")

                for label in to_update:
                    try:
                        backend.update_label(
                            name=label.name,
                            color=label.color.lstrip("#"),
                            description=label.description or ""
                        )

                        label.status = StateStatus.SYNCED
                        from datetime import datetime, timezone
                        label.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated += 1
                        console.print(f"[green]:check_mark:[/green] Updated: {label.name}")
                    except Exception as e:
                        console.print(f"[red]:cross_mark:[/red] Failed to update '{label.name}': {e}")

            # Save updated collection
            service.save_labels(collection)

            console.print(f"\n[bold green]Push complete:[/bold green]")
            console.print(f"  Created: {created}")
            console.print(f"  Updated: {updated}")

        @self.command()
        def pull(
            force: bool = Option(False, "--force", "-f", help="Force pull, overwrite local changes"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Pull labels from GitHub to local state.

            Fetches all labels from GitHub and updates local collection.
            Uses org/local structure from meta.json.

            Examples:
                cmr repo labels pull
                cmr repo labels pull --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            # Load using new format (org/local)
            from cmrlab.services.label_service import LabelService
            service = LabelService(repo_path)

            try:
                collection = service.load_labels()
            except Exception as e:
                console.print(f"[bold red]Error loading labels:[/bold red] {e}")
                raise typer.Exit(1)

            # Fetch from GitHub using backend
            try:
                from cmrlab.services.github_operations_service import get_github_backend
                backend = get_github_backend(repo_path)
                console.print("[cyan]Fetching labels from GitHub...[/cyan]")
                github_labels = backend.list_labels()
            except RuntimeError as e:
                print_error(str(e))
                raise typer.Exit(1)
            except Exception as e:
                print_error(f"Failed to fetch labels: {e}")
                raise typer.Exit(1)

            # Sync logic
            new_count = 0
            updated_count = 0
            skipped_count = 0

            for gh_label in github_labels:
                gh_id = gh_label["id"]

                # Find existing local label
                existing = None
                for label in collection.local:
                    if label.github_id == gh_id:
                        existing = label
                        break

                if existing:
                    # Update existing
                    if force or existing.status not in (StateStatus.PLANNED, StateStatus.UPDATED):
                        existing.name = gh_label["name"]
                        existing.color = gh_label["color"].lower()
                        existing.description = gh_label.get("description")
                        existing.status = StateStatus.SYNCED
                        existing.sync.synced_at = datetime.now(timezone.utc).isoformat()
                        updated_count += 1
                    else:
                        skipped_count += 1
                        console.print(f"[yellow]Skipped {existing.name}:[/yellow] has local modifications (use --force to overwrite)")
                else:
                    # New label from GitHub
                    from cmrlab.types.state import LabelState, SyncMetadata
                    from datetime import datetime, timezone

                    new_id = service.get_next_local_id(collection)
                    now = datetime.now(timezone.utc).isoformat()
                    new_label = LabelState(
                        local_id=new_id,
                        github_id=gh_id,
                        status=StateStatus.SYNCED,
                        sync=SyncMetadata(
                            created_at=now,
                            updated_at=now,
                            synced_at=now
                        ),
                        name=gh_label["name"],
                        color=gh_label["color"].lower(),
                        description=gh_label.get("description")
                    )
                    collection.local.append(new_label)
                    new_count += 1

            # Save updated collection
            service.save_labels(collection)

            console.print(f"\n[bold green]Pull complete:[/bold green]")
            console.print(f"  New: {new_count}")
            console.print(f"  Updated: {updated_count}")
            if skipped_count > 0:
                console.print(f"  [yellow]Skipped (modified): {skipped_count}[/yellow]")

        @self.command()
        def update(
            local_id: int = Argument(..., help="Local label ID"),
            name: Optional[str] = Option(None, "--name", "-n", help="New name"),
            color: Optional[str] = Option(None, "--color", "-c", help="New color (hex: RRGGBB or #RRGGBB)"),
            description: Optional[str] = Option(None, "--description", "-d", help="New description"),
            push: bool = Option(False, "--push", help="Push changes to GitHub immediately"),
        ) -> None: # type: ignore[reportUnusedFunction]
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
                raise typer.Exit(1)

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
                    raise typer.Exit(1)

                try:
                    from cmrlab.services.github_operations_service import get_github_backend
                    backend = get_github_backend(repo_path)
                except RuntimeError as e:
                    print_error(str(e))
                    raise typer.Exit(1)

                # Update on GitHub
                try:
                    backend.update_label(
                        name=label.name,
                        color=label.color.lstrip("#"),
                        description=label.description or ""
                    )

                    label.mark_synced()
                    console.print(f"[green]:check_mark:[/green] Pushed label #{label.local_id} to GitHub")
                except Exception as e:
                    print_error(f"Failed to push label: {e}")
                    raise typer.Exit(1)

            # Save updated collection
            save_label_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Updated label #{label.local_id}: {label.name}")
            console.print(f"  Color: #{label.color}")
            if label.description:
                console.print(f"  Description: {label.description}")
            console.print(f"  Status: {label.status.value}")

        @self.command()
        def delete(
            label_id: int = typer.Argument(..., help="Local label ID to delete"),
            force: bool = Option(False, "--force", "-f", help="Skip confirmation"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Delete a local label.

            Removes label from local state. Does not affect GitHub.

            Examples:
                cmr repo labels delete 1
                cmr repo labels delete 2 --force
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise

            try:
                collection = load_label_collection(repo_path)
            except (FileNotFoundError, ValueError):
                raise typer.Exit(1)

            # Find label
            label_to_delete = None
            label_index = None
            for idx, label in enumerate(collection.local):
                if label.local_id == label_id:
                    label_to_delete = label
                    label_index = idx
                    break

            if not label_to_delete:
                print_error(f"Label #{label_id} not found in local state")
                raise typer.Exit(1)

            # Confirmation
            if not force:
                import questionary
                confirm = questionary.confirm(
                    f"Delete label #{label_id}: {label_to_delete.name}?",
                    default=False
                ).ask()

                if not confirm:
                    console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)

            # Delete from collection
            collection.local.pop(label_index)

            # Save
            save_label_collection(repo_path, collection)

            console.print(f"[green]:check_mark:[/green] Deleted label #{label_id}: {label_to_delete.name}")


# ============================================================================
# Repo Command Group
# ============================================================================


class Repo(Typer):
    """Main repository management command group."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        # Register issues command group
        issues_app = IssuesCommands(name="issues", help="Manage GitHub issues with state tracking")
        self.add_typer(issues_app)

        # Register milestones command group
        milestones_app = MilestonesCommands(name="milestones", help="Manage GitHub milestones with state tracking")
        self.add_typer(milestones_app)

        # Register labels command group
        labels_app = LabelsCommands(name="labels", help="Manage GitHub labels with state tracking")
        self.add_typer(labels_app)

        @self.callback()
        def default(): #type: ignore[reportUnusedFunction]
            """Manage repositories within an organization, including issues, milestones, and labels."""

        @self.command()
        def create(
            name: str = Argument(..., help="Repository name (e.g., new-feature.topic)"),
            template: Optional[str] = Option(None, "--template", "-t", help="Template to use (auto-detected from suffix if not provided)"),
            public: bool = Option(False, "--public", help="Create public repository (default: private)"),
            org: str = Option("chimera-lab", "--org", "-o", help="GitHub organization name"),
            clone: bool = Option(True, "--clone/--no-clone", help="Clone repository after creation"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Create a new chimera-lab repository on GitHub using gh CLI.

            This command:
            - Creates repository on GitHub via gh CLI
            - Clones to organization path
            - Initializes chimera-lab structure
            - Adds template as submodule
            - Makes initial commit

            Examples:
                cmr repo create blockchain.overview
                cmr repo create my-tool.app --public
                cmr repo create website.project --template project.template
                cmr repo create api.package --org my-org
            """
            # Detect or select template
            if template is None:
                detected = _repo_service.detect_template_from_suffix(name)
                if detected:
                    template = detected
                    console.print(f"[cyan]Detected template:[/cyan] {template}")
                else:
                    # Interactive template selection
                    available = _repo_service.get_available_templates()
                    if not available:
                        print_error("No templates found in organization")
                        raise SystemExit(1)

                    template = select_from_list(
                        "Select template:",
                        available,
                        allow_cancel=True
                    )

                    if template is None:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise SystemExit(130)

            console.print(f"\n[bold]Creating repository on GitHub:[/bold] {org}/{name}")
            console.print(f"[bold]Template:[/bold] {template}")
            console.print(f"[bold]Visibility:[/bold] {'public' if public else 'private'}\n")

            # Check if gh CLI is available
            try:
                result = subprocess.run(
                    ["gh", "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode != 0:
                    print_error("GitHub CLI (gh) not found. Install: https://cli.github.com/")
                    raise SystemExit(1)
            except FileNotFoundError:
                print_error("GitHub CLI (gh) not found. Install: https://cli.github.com/")
                raise SystemExit(1)

            # Create repository on GitHub
            try:
                gh_args = [
                    "gh", "repo", "create",
                    f"{org}/{name}",
                    "--" + ("public" if public else "private"),
                ]

                if not clone:
                    gh_args.append("--clone=false")

                console.print("[cyan]Creating repository on GitHub...[/cyan]")
                result = subprocess.run(
                    gh_args,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if result.returncode != 0:
                    print_error(f"Failed to create repository: {result.stderr.strip()}")
                    raise SystemExit(1)

                console.print(f"[green]:check_mark:[/green] Repository created on GitHub")

            except subprocess.TimeoutExpired:
                print_error("GitHub CLI timeout")
                raise SystemExit(1)

            # Determine clone path
            org_path = require_org_path()
            repo_path = Path(org_path) / name

            # Clone if needed
            if clone:
                if not repo_path.exists():
                    console.print(f"\n[cyan]Cloning to:[/cyan] {repo_path}")
                    try:
                        result = subprocess.run(
                            ["gh", "repo", "clone", f"{org}/{name}", str(repo_path)],
                            capture_output=True,
                            text=True,
                            timeout=60
                        )

                        if result.returncode != 0:
                            print_error(f"Failed to clone: {result.stderr.strip()}")
                            raise SystemExit(1)

                        console.print(f"[green]:check_mark:[/green] Repository cloned")
                    except subprocess.TimeoutExpired:
                        print_error("Clone timeout")
                        raise SystemExit(1)
                else:
                    console.print(f"[yellow]Repository already exists locally:[/yellow] {repo_path}")

            # Initialize chimera-lab structure
            console.print(f"\n[cyan]Initializing chimera-lab structure...[/cyan]")
            create_chimera_lab_structure(repo_path, name, template)

            # Find template directory and add as submodule
            template_dir = Path(org_path) / "template.topic" / template
            if template_dir.exists():
                save_template_reference(repo_path, template, template_dir)
            else:
                console.print(f"[yellow]Warning:[/yellow] Template {template} not found locally")
                save_template_reference(repo_path, template, None)

            # Make initial commit
            console.print(f"\n[cyan]Creating initial commit...[/cyan]")
            try:
                # Stage all files
                subprocess.run(
                    ["git", "add", "."],
                    cwd=repo_path,
                    capture_output=True,
                    timeout=10
                )

                # Commit
                result = subprocess.run(
                    ["git", "commit", "-m", f"chore: initialize {name} from {template}"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if result.returncode == 0:
                    console.print(f"[green]:check_mark:[/green] Initial commit created")
                else:
                    console.print(f"[yellow]Warning:[/yellow] Commit failed: {result.stderr.strip()}")

                # Push to GitHub
                console.print(f"[cyan]Pushing to GitHub...[/cyan]")
                result = subprocess.run(
                    ["git", "push", "-u", "origin", "main"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if result.returncode == 0:
                    console.print(f"[green]:check_mark:[/green] Pushed to GitHub")
                else:
                    # Try master branch as fallback
                    result = subprocess.run(
                        ["git", "push", "-u", "origin", "master"],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    if result.returncode == 0:
                        console.print(f"[green]:check_mark:[/green] Pushed to GitHub")
                    else:
                        console.print(f"[yellow]Warning:[/yellow] Push failed: {result.stderr.strip()}")

            except subprocess.TimeoutExpired:
                console.print(f"[yellow]Warning:[/yellow] Git operation timeout")
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Git operation failed: {e}")

            console.print(f"\n[bold green]Success![/bold green] Repository {name} created")
            console.print(f"\n[cyan]Repository:[/cyan] https://github.com/{org}/{name}")
            console.print(f"[cyan]Local path:[/cyan] {repo_path}")
            console.print(f"[cyan]Template:[/cyan] {template}")
            console.print(f"\nNext steps:")
            console.print(f"  1. cd {repo_path}")
            console.print(f"  2. Start developing!")

        @self.command()
        def init(
            path: Optional[Path] = Argument(None, help="Repository path (default: current directory)"),
            template: Optional[str] = Option(None, "--template", "-t", help="Template to apply (auto-detected if not provided)"),
            validate: bool = Option(True, "--validate/--no-validate", help="Validate markdown structure and headers"),
            create_structure: bool = Option(True, "--create/--no-create", help="Create .chimera-lab structure if missing"),
            copy_missing: bool = Option(True, "--copy/--no-copy", help="Copy missing files from template"),
            config: bool = Option(False, "--config", help="Force re-initialize repository configuration even if exists"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Initialize chimera-lab architecture in existing repository.

            This command detects and configures chimera-lab structure for existing repositories:
            - Auto-detects template from git/GitHub metadata (gh cli or git config)
            - Prompts for template selection from organization if auto-detection fails
            - Creates .chimera-lab/ directory with required files (meta.json, settings.json, etc.)
            - Saves template reference to .chimera-lab/.template
            - Copies missing files from template to repository
            - Validates repository structure against template (optional)

            Use this when:
            - Repository exists but lacks chimera-lab structure
            - Need to document template origin for existing repo
            - Want to validate compliance with template standards
            - Need to add missing template files

            Examples:
                cmr repo init                           # Initialize current directory
                cmr repo init --template topic.template # Force specific template
                cmr repo init --no-validate             # Skip validation
                cmr repo init --no-copy                 # Don't copy missing files
                cmr repo init /path/to/repo            # Initialize specific repository
                cmr repo init --config                  # Re-initialize configuration
            """
            # Determine repository path
            if path is None:
                repo_path = Path.cwd()
            else:
                repo_path = path.resolve()
                if not repo_path.exists():
                    print_error(f"Repository path does not exist: {repo_path}")
                    raise SystemExit(1)

            repo_name = repo_path.name
            console.print(f"\n[bold]Setting up repository:[/bold] {repo_name}")
            console.print(f"[bold]Location:[/bold] {repo_path}\n")

            # Track if user explicitly selected "null" template (for skip_template_inference)
            user_selected_null = False

            # 0. Initialize repository configuration (config repo init)
            config_path = repo_path / ".chimera-lab" / "config" / "repo.json"
            if not config_path.exists() or config:
                if config and config_path.exists():
                    console.print("[cyan]Re-initializing repository configuration (--config flag)...[/cyan]")
                else:
                    console.print("[cyan]Initializing repository configuration...[/cyan]")
                try:
                    # Import config command
                    from cmrlab.commands.config import repo_init as config_repo_init

                    # Call config repo init with defaults (force if --config flag used)
                    config_repo_init(
                        repo_name=None,  # Will use folder name
                        github_repo=None,  # Will auto-detect from gh cli
                        description=None,
                        force=config,  # Force overwrite if --config flag used
                    )
                    console.print("[green]✓[/green] Repository configuration initialized\n")
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Could not initialize config: {e}")
                    console.print("[dim]Continuing with repository initialization...[/dim]\n")
            else:
                console.print("[dim]Repository configuration already exists[/dim]\n")

            # 1. Determine template (priority order)
            if not template:
                # Check .chimera-lab/.template file
                template = _repo_service.load_template_reference(repo_path)
                if template:
                    console.print(f"[cyan]Loaded template from .chimera-lab/.template:[/cyan] {template}")

            if not template:
                # Try GitHub/git detection
                console.print("[dim]Detecting template from git/GitHub metadata...[/dim]")
                result = _repo_service.detect_template_from_git(repo_path)
                template = result.template_name

            if not template:
                # Try metadata
                meta_file = get_chimera_lab_file(repo_path, "meta.json")
                if meta_file and meta_file.exists():
                    try:
                        existing_meta = load_repo_metadata(repo_path)
                        template = existing_meta.get("template")
                        if template:
                            console.print(f"[cyan]Using template from metadata:[/cyan] {template}")
                    except Exception:
                        pass

            if not template:
                # Try suffix detection
                detected = _repo_service.detect_template_from_suffix(repo_name)
                if detected:
                    template = detected
                    console.print(f"[cyan]Detected template from name:[/cyan] {template}")

            if not template:
                # Interactive selection as last resort
                console.print("[yellow]Could not auto-detect template.[/yellow]")
                available = _repo_service.get_available_templates()

                if not available:
                    # Prompt for "fake" template name
                    console.print("\n[yellow]No templates found in organization.[/yellow]")
                    console.print("You can specify a template name that will be saved in .chimera-lab/.template")
                    console.print("(This acts as a 'fake' template reference for future use)")

                    template = questionary.text(
                        "Enter template name:",
                        default="custom.template"
                    ).ask()

                    if not template:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise SystemExit(130)

                    console.print(f"[cyan]Using specified template:[/cyan] {template}")
                else:
                    # Add "Null (no template)" option to the list
                    import questionary
                    from questionary import Choice

                    template_choices = []

                    # Add Null option with emoji for visual distinction
                    template_choices.append(
                        Choice(title="∅ Null (no template)", value="null")
                    )

                    # Add all available templates
                    for tmpl in available:
                        template_choices.append(Choice(title=tmpl, value=tmpl))

                    selected = questionary.select(
                        "Select template:",
                        choices=template_choices,
                        style=questionary.Style([
                            ('question', 'bold'),
                            ('answer', 'fg:#ff0066 bold'),
                            ('pointer', 'fg:#ff0066 bold'),
                            ('highlighted', 'fg:#ff0066 bold'),
                            ('selected', 'fg:#cc5454'),
                            ('separator', 'fg:#cc5454'),
                            ('instruction', ''),
                            ('text', ''),
                        ])
                    ).ask()

                    if selected is None:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise SystemExit(130)

                    # Handle "null" selection as None
                    # Track if user explicitly selected "null" to skip auto-inference
                    user_selected_null = (selected == "null")
                    template = None if user_selected_null else selected

            # Display template message
            if template and template != "null":
                console.print(f"[bold]Template:[/bold] {template}\n")
            else:
                console.print(f"[bold]Template:[/bold] [dim]Null (no template)[/dim]\n")

            # 2. Create .chimera-lab structure if requested
            chimera_lab_dir = get_chimera_lab_dir(repo_path)
            meta_file = chimera_lab_dir / "meta.json"

            if not meta_file.exists() and create_structure:
                console.print("[cyan]Creating .chimera-lab structure...[/cyan]")
                # Skip template inference if user explicitly selected "null"
                # user_selected_null is True only when interactive selection happened
                create_chimera_lab_structure(repo_path, repo_name, template, skip_template_inference=user_selected_null)
                console.print()
            elif meta_file.exists() and create_structure:
                console.print("[dim].chimera-lab structure already exists, updating...[/dim]")
                # Update meta.json with template if different
                meta = load_repo_metadata(repo_path)
                updated = False

                # Check current template value
                current_template = meta.get("repo", {}).get("template")

                if current_template != template:
                    if "repo" not in meta:
                        meta["repo"] = {}
                    meta["repo"]["template"] = template
                    updated = True

                # Update remote_template if we can derive it
                if template and not meta.get("remote_template"):
                    # Try to derive remote_template URL from template name
                    if ".template" in template:
                        remote_template_url = f"https://github.com/chimera-lab/{template}"
                        meta["remote_template"] = remote_template_url
                        updated = True
                        console.print(f"[green]:check_mark:[/green] Added remote_template: {remote_template_url}")

                if updated:
                    save_repo_metadata(repo_path, meta)
                    console.print(f"[green]:check_mark:[/green] Updated template in meta.json")

            # Skip template-related operations if no template selected
            if template is None:
                console.print(f"\n[bold green]Setup complete![/bold green]")
                console.print(f"[cyan]Repository:[/cyan] {repo_name}")
                console.print(f"[cyan]Template:[/cyan] None (use 'cmr repo template install' to add later)")
                console.print(f"[cyan]Location:[/cyan] {repo_path}")
                return

            # 3. Find template directory
            org_path = require_org_path()
            template_dir = Path(org_path) / "template.topic" / template

            # 4. Save template reference (as submodule if possible)
            ensure_chimera_lab_dir(repo_path)
            save_template_reference(repo_path, template, template_dir if template_dir.exists() else None)

            if not template_dir.exists():
                console.print(f"[yellow]Warning:[/yellow] Template {template} not found in {template_dir}")
                console.print("[dim]Template reference saved but cannot validate structure[/dim]")
                if not validate:
                    console.print(f"\n[bold green]Setup complete![/bold green]")
                    console.print(f"[cyan]Repository:[/cyan] {repo_name}")
                    console.print(f"[cyan]Template:[/cyan] {template} (not found)")
                    console.print(f"[cyan]Location:[/cyan] {repo_path}")
                    return
                raise SystemExit(1)

            # 4.5. Copy missing files from template
            if copy_missing:
                console.print("[bold cyan]Checking for missing files...[/bold cyan]")

                # Get all files from template (not just markdown)
                template_files = set()
                for item in template_dir.rglob("*"):
                    if item.is_file() and ".git" not in str(item):
                        rel_path = item.relative_to(template_dir)
                        # Skip .chimera-lab directory
                        if not str(rel_path).startswith(".chimera-lab"):
                            template_files.add(rel_path)

                # Get all files from repo
                repo_files = set()
                for item in repo_path.rglob("*"):
                    if item.is_file() and ".git" not in str(item):
                        rel_path = item.relative_to(repo_path)
                        if not str(rel_path).startswith(".chimera-lab"):
                            repo_files.add(rel_path)

                # Find missing files
                missing_files = template_files - repo_files

                if missing_files:
                    console.print(f"\n[cyan]Copying {len(missing_files)} missing file(s) from template...[/cyan]")

                    copied = []
                    errors = []

                    for missing_file in sorted(missing_files):
                        src = template_dir / missing_file
                        dst = repo_path / missing_file

                        try:
                            # Create parent directories
                            dst.parent.mkdir(parents=True, exist_ok=True)

                            # Copy file
                            import shutil
                            shutil.copy2(src, dst)

                            copied.append(missing_file)
                            console.print(f"  [green]:check_mark:[/green] {missing_file}")
                        except Exception as e:
                            errors.append((missing_file, str(e)))
                            console.print(f"  [red]✗[/red] {missing_file}: {e}")

                    if copied:
                        console.print(f"\n[bold green]Copied {len(copied)} file(s)[/bold green]")
                    if errors:
                        console.print(f"[bold red]Failed to copy {len(errors)} file(s)[/bold red]")
                else:
                    console.print(f"[green]:check_mark:[/green] No missing files to copy")

                console.print()

            # 4. Validate markdown structure
            if validate:
                console.print("[bold cyan]Validating markdown structure...[/bold cyan]")

                structure_report = _repo_service.validate_markdown_structure(repo_path, template_dir)

                if structure_report.missing:
                    console.print(f"\n[bold red]Missing {len(structure_report.missing)} markdown files:[/bold red]")
                    for missing_file in structure_report.missing:
                        console.print(f"  [red]✗[/red] {missing_file}")
                else:
                    console.print(f"[green]:check_mark:[/green] All template markdown files present")

                if structure_report.extra:
                    console.print(f"\n[bold yellow]Extra markdown files (not in template):[/bold yellow]")
                    for extra_file in structure_report.extra:
                        console.print(f"  [yellow]•[/yellow] {extra_file}")

                console.print(f"\n[dim]Template files:[/dim] {structure_report.template_count}")
                console.print(f"[dim]Repository files:[/dim] {structure_report.repo_count}")
                console.print(f"[dim]Matching:[/dim] {len(structure_report.matching)}")

                # 5. Validate headers for matching files
                console.print(f"\n[bold cyan]Validating markdown headers...[/bold cyan]")

                invalid_headers = []
                for file_path in structure_report.matching:
                    header_report = _repo_service.validate_file_headers(repo_path, template_dir, file_path)

                    if not header_report.is_valid:
                        invalid_headers.append((file_path, header_report))

                if invalid_headers:
                    console.print(f"\n[bold red]Files with missing/incorrect headers:[/bold red]")
                    for file_path, report in invalid_headers:
                        console.print(f"\n[red]✗[/red] {file_path}")
                        for missing_header in report.missing_headers:
                            console.print(f"    Missing: [yellow]{missing_header}[/yellow]")
                else:
                    console.print(f"[green]:check_mark:[/green] All markdown headers match template")

                # 6. Summary
                console.print(f"\n[bold]Validation Summary:[/bold]")
                total_issues = len(structure_report.missing) + len(invalid_headers)

                if total_issues == 0:
                    console.print(f"[bold green]:check_mark: Repository structure is valid![/bold green]")
                else:
                    console.print(f"[bold yellow]⚠ Found {total_issues} issue(s):[/bold yellow]")
                    if structure_report.missing:
                        console.print(f"  • {len(structure_report.missing)} missing markdown files")
                    if invalid_headers:
                        console.print(f"  • {len(invalid_headers)} files with incorrect headers")

            console.print(f"\n[bold green]Setup complete![/bold green]")
            console.print(f"\n[cyan]Repository:[/cyan] {repo_name}")
            console.print(f"[cyan]Template:[/cyan] {template}")
            console.print(f"[cyan]Location:[/cyan] {repo_path}")

            if copy_missing and missing_files:
                copied_count = len([f for f in missing_files if (repo_path / f).exists()])
                console.print(f"\n[bold]Files copied:[/bold] {copied_count}/{len(missing_files)}")

            console.print(f"\n[bold]Next steps:[/bold]")
            console.print(f"  • Fix any validation issues found above")
            console.print(f"  • Run [cyan]cmr docs check[/cyan] to validate documentation links")
            console.print(f"  • Run [cyan]cmr repo sync --execute[/cyan] to sync with template updates")

        @self.command()
        def deinit(
            path: Optional[Path] = Argument(None, help="Repository path (default: current directory)"),
            remove_structure: bool = Option(False, "--remove-structure", help="Remove entire .chimera-lab directory"),
            keep_metadata: bool = Option(False, "--keep-metadata/--no-keep-metadata", help="Keep meta.json and settings.json"),
            force: bool = Option(False, "--force", "-f", help="Skip confirmation prompts"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Remove chimera-lab architecture from repository.

            This command removes chimera-lab structure from a repository:
            - Removes .chimera-lab/.template (file or submodule)
            - Removes all .chimera-lab files by default (use --keep-metadata to preserve meta.json and settings.json)
            - Optionally removes entire .chimera-lab directory (--remove-structure)
            - By default removes all files including metadata

            Use this when:
            - Need to reset chimera-lab configuration
            - Want to switch templates (run deinit then init with new template)
            - Repository no longer needs chimera-lab structure

            Examples:
                cmr repo deinit                          # Remove all .chimera-lab files
                cmr repo deinit --keep-metadata          # Keep meta.json and settings.json
                cmr repo deinit --remove-structure       # Remove entire .chimera-lab directory
                cmr repo deinit --force                  # Skip confirmation
                cmr repo deinit /path/to/repo            # Deinitialize specific repository
            """
            # Determine repository path
            if path is None:
                repo_path = Path.cwd()
            else:
                repo_path = path.resolve()
                if not repo_path.exists():
                    print_error(f"Repository path does not exist: {repo_path}")
                    raise SystemExit(1)

            repo_name = repo_path.name
            chimera_lab_dir = repo_path / ".chimera-lab"

            if not chimera_lab_dir.exists():
                console.print(f"[yellow]No .chimera-lab directory found in {repo_name}[/yellow]")
                return

            console.print(f"\n[bold]Deinitializing repository:[/bold] {repo_name}")
            console.print(f"[bold]Location:[/bold] {repo_path}\n")

            # Collect items to remove
            items_to_remove = []

            # Check for template reference (file or submodule)
            template_ref = chimera_lab_dir / ".template"
            if template_ref.exists():
                if template_ref.is_dir():
                    items_to_remove.append((".chimera-lab/.template", "submodule"))
                else:
                    items_to_remove.append((".chimera-lab/.template", "file"))

            if remove_structure:
                items_to_remove.append((".chimera-lab/", "directory"))
            else:
                # Remove metadata if requested
                if not keep_metadata:
                    for meta_file in ["meta.json", "settings.json"]:
                        meta_path = chimera_lab_dir / meta_file
                        if meta_path.exists():
                            items_to_remove.append((f".chimera-lab/{meta_file}", "file"))

            if not items_to_remove:
                console.print("[yellow]Nothing to remove[/yellow]")
                return

            # Show what will be removed
            console.print("[bold]Items to remove:[/bold]")
            for item, item_type in items_to_remove:
                console.print(f"  [red]✗[/red] {item} ({item_type})")
            console.print()

            # Confirm unless --force
            if not force:
                confirm = questionary.confirm(
                    "Are you sure you want to proceed?",
                    default=False
                ).ask()

                if not confirm:
                    console.print("[yellow]Cancelled[/yellow]")
                    return

            # Remove items
            removed = []
            errors = []

            for item, item_type in items_to_remove:
                item_path = repo_path / item

                try:
                    if item == ".chimera-lab/.template" and item_type == "submodule":
                        # Remove git submodule
                        console.print(f"[cyan]Removing submodule:[/cyan] .chimera-lab/.template")

                        # Remove from .git/config
                        subprocess.run(
                            ["git", "submodule", "deinit", "-f", ".chimera-lab/.template"],
                            cwd=repo_path,
                            check=True,
                            capture_output=True
                        )

                        # Remove from .git/modules
                        subprocess.run(
                            ["git", "rm", "-f", ".chimera-lab/.template"],
                            cwd=repo_path,
                            check=True,
                            capture_output=True
                        )

                        # Remove directory if it still exists
                        if item_path.exists():
                            shutil.rmtree(item_path)

                        removed.append(item)
                        console.print(f"  [green]:check_mark:[/green] Removed submodule")

                    elif item == ".chimera-lab/" and item_type == "directory":
                        # Remove entire directory
                        console.print(f"[cyan]Removing directory:[/cyan] .chimera-lab/")
                        shutil.rmtree(item_path)
                        removed.append(item)
                        console.print(f"  [green]:check_mark:[/green] Removed directory")

                    elif item_type == "file":
                        # Remove file
                        item_path.unlink()
                        removed.append(item)
                        console.print(f"  [green]:check_mark:[/green] Removed {item}")

                except subprocess.CalledProcessError as e:
                    errors.append((item, f"Git command failed: {e.stderr.decode() if e.stderr else str(e)}"))
                    console.print(f"  [red]✗[/red] {item}: Git command failed")
                except Exception as e:
                    errors.append((item, str(e)))
                    console.print(f"  [red]✗[/red] {item}: {e}")

            # Clean up empty .chimera-lab directory if not removing structure
            if not remove_structure and chimera_lab_dir.exists():
                try:
                    remaining = list(chimera_lab_dir.iterdir())
                    if not remaining:
                        chimera_lab_dir.rmdir()
                        console.print(f"  [dim]Removed empty .chimera-lab directory[/dim]")
                except Exception:
                    pass

            # Summary
            console.print(f"\n[bold]Summary:[/bold]")
            if removed:
                console.print(f"[bold green]Removed {len(removed)} item(s)[/bold green]")
            if errors:
                console.print(f"[bold red]Failed to remove {len(errors)} item(s)[/bold red]")
                for item, error in errors:
                    console.print(f"  • {item}: {error}")

            if removed and not errors:
                console.print(f"\n[bold green]Deinitialization complete![/bold green]")
                console.print(f"\n[cyan]Repository:[/cyan] {repo_name}")
                console.print(f"[cyan]Location:[/cyan] {repo_path}")

                if not remove_structure:
                    if keep_metadata:
                        console.print(f"\n[bold]Note:[/bold] meta.json and settings.json were preserved")
                        console.print(f"Run without [cyan]--keep-metadata[/cyan] to remove all files")
                    else:
                        console.print(f"\n[bold]Note:[/bold] All .chimera-lab files were removed")
                        console.print(f"Run with [cyan]--keep-metadata[/cyan] to preserve meta.json and settings.json")

        @self.command()
        def status(
            path: Optional[Path] = Argument(None, help="Repository path (default: current directory)"),
            verbose: bool = Option(False, "--verbose", "-v", help="Show detailed information"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Show repository status and chimera-lab configuration.

            Displays comprehensive information about repository status:
            - Basic repository information (name, location, template)
            - Chimera-lab structure status (initialized, files present)
            - Template synchronization status (missing files, outdated)
            - Documentation validation status (links, headers, structure)
            - Git repository information (if available)

            Use --verbose for detailed breakdown of issues and missing files.

            Examples:
                cmr repo status                    # Show status for current directory
                cmr repo status /path/to/repo      # Show status for specific repository
                cmr repo status --verbose          # Show detailed information
            """
            # Determine repository path
            if path is None:
                repo_path = Path.cwd()
            else:
                repo_path = path.resolve()
                if not repo_path.exists():
                    print_error(f"Repository path does not exist: {repo_path}")
                    raise SystemExit(1)

            repo_name = repo_path.name
            chimera_lab_dir = repo_path / ".chimera-lab"

            console.print(f"\n📊 [bold]Repository Status[/bold]: {repo_name}")
            console.print(f"[dim]Location:[/dim] {repo_path}\n")

            # 1. Basic Repository Information
            console.print("[bold cyan]📂 Repository Information[/bold cyan]")

            # Git repository check
            is_git_repo = _git_client.is_git_repository(repo_path)
            git_status = "[green]✓ Git repository[/green]" if is_git_repo else "[yellow]⚠ Not a git repository[/yellow]"
            console.print(f"  Git: {git_status}")

            # Git remote info
            if is_git_repo:
                repo_info = _git_client.get_repo_info(repo_path)
                if repo_info:
                    console.print(f"  Remote: [cyan]{repo_info['owner']}/{repo_info['repo']}[/cyan]")
                else:
                    console.print("  Remote: [yellow]No remote configured[/yellow]")

            # 2. Chimera-lab Structure Status
            console.print(f"\n[bold cyan]🏗️ Chimera-lab Structure[/bold cyan]")

            if not chimera_lab_dir.exists():
                console.print("  Status: [red]✗ Not initialized[/red]")
                console.print("  Run [cyan]cmr repo init[/cyan] to initialize chimera-lab structure")
                return

            console.print("  Status: [green]✓ Initialized[/green]")

            # Check for key files
            key_files = {
                "meta.json": "Repository metadata",
                "settings.json": "Repository settings",
                ".template": "Template reference",
            }

            for filename, description in key_files.items():
                file_path = chimera_lab_dir / filename
                if file_path.exists():
                    if filename == ".template" and file_path.is_dir():
                        console.print(f"  {description}: [green]✓ Submodule[/green]")
                    else:
                        console.print(f"  {description}: [green]✓ Present[/green]")
                else:
                    console.print(f"  {description}: [red]✗ Missing[/red]")

            # 3. Template Information
            console.print(f"\n[bold cyan]🎯 Template Information[/bold cyan]")

            try:
                template_name = get_template_from_metadata(repo_path)
                if template_name:
                    console.print(f"  Template: [cyan]{template_name}[/cyan]")

                    # Check if template exists in organization
                    org_path = require_org_path()
                    template_dir = Path(org_path) / "template.topic" / template_name

                    if template_dir.exists():
                        console.print(f"  Template found: [green]✓ {template_dir}[/green]")

                        # Check template synchronization
                        structure_report = _repo_service.validate_markdown_structure(repo_path, template_dir)
                        missing_count = len(structure_report.missing)
                        extra_count = len(structure_report.extra)

                        if missing_count == 0:
                            console.print("  Synchronization: [green]✓ All template files present[/green]")
                        else:
                            console.print(f"  Synchronization: [yellow]⚠ {missing_count} file(s) missing[/yellow]")
                            if verbose:
                                for missing_file in structure_report.missing[:10]:  # Show max 10
                                    console.print(f"    [red]✗[/red] {missing_file}")
                                if missing_count > 10:
                                    console.print(f"    [dim]... and {missing_count - 10} more[/dim]")

                        if extra_count > 0:
                            console.print(f"  Extra files: [blue]ℹ {extra_count} additional file(s)[/blue]")
                            if verbose:
                                for extra_file in structure_report.extra[:5]:  # Show max 5
                                    console.print(f"    [blue]•[/blue] {extra_file}")
                                if extra_count > 5:
                                    console.print(f"    [dim]... and {extra_count - 5} more[/dim]")

                    else:
                        console.print(f"  Template found: [red]✗ Not found in organization[/red]")
                        console.print(f"    [dim]Expected: {template_dir}[/dim]")
                else:
                    console.print("  Template: [yellow]⚠ Not specified in metadata[/yellow]")
            except Exception as e:
                console.print(f"  Template: [red]✗ Error reading metadata: {e}[/red]")

            # 4. Documentation Status
            console.print(f"\n[bold cyan]📝 Documentation Status[/bold cyan]")

            try:
                from cmrlab.core.file_filter import get_markdown_files

                # Get markdown files count
                md_files = get_markdown_files(repo_path)
                console.print(f"  Markdown files: [cyan]{len(md_files)}[/cyan]")
                console.print("  [dim]Run 'cmr docs validate' for detailed validation[/dim]")

            except Exception as e:
                console.print(f"  Status: [red]✗ Error: {e}[/red]")

            # 5. Data Storage Status
            meta_path = chimera_lab_dir / "meta.json"

            if meta_path.exists():
                try:
                    meta_data = loads(meta_path.read_text())
                    has_issues = "issues" in meta_data and meta_data["issues"]
                    has_milestones = "milestones" in meta_data and meta_data["milestones"]
                    has_labels = "labels" in meta_data and meta_data["labels"]

                    console.print(f"\n[bold cyan]💾 Data Storage (meta.json)[/bold cyan]")
                    console.print(f"  Issues data: [green]{'Yes' if has_issues else 'Empty'}[/green]")
                    console.print(f"  Milestones data: [green]{'Yes' if has_milestones else 'Empty'}[/green]")
                    console.print(f"  Labels data: [green]{'Yes' if has_labels else 'Empty'}[/green]")
                except Exception:
                    console.print(f"\n[bold cyan]💾 Data Storage[/bold cyan]")
                    console.print(f"  meta.json: [red]Invalid JSON[/red]")
            else:
                console.print(f"\n[bold cyan]💾 Data Storage[/bold cyan]")
                console.print(f"  meta.json: [yellow]Missing[/yellow]")

            # 6. Overall Status Summary
            console.print(f"\n[bold]📋 Summary[/bold]")

            # Determine overall status
            status_items = []

            if not is_git_repo:
                status_items.append("⚠ Not a git repository")

            if not chimera_lab_dir.exists():
                status_items.append("✗ Not initialized")
            else:
                # Check critical files
                if not (chimera_lab_dir / "meta.json").exists():
                    status_items.append("✗ Missing metadata")
                if not (chimera_lab_dir / ".template").exists():
                    status_items.append("✗ Missing template reference")

                # Check template sync if possible
                try:
                    template_name = get_template_from_metadata(repo_path)
                    if template_name:
                        org_path = require_org_path()
                        template_dir = Path(org_path) / "template.topic" / template_name
                        if template_dir.exists():
                            structure_report = _repo_service.validate_markdown_structure(repo_path, template_dir)
                            if structure_report.missing:
                                status_items.append(f"⚠ {len(structure_report.missing)} template file(s) missing")
                except Exception:
                    pass

                # Check documentation validation
                try:
                    validator = DocsValidator(repo_path)
                    summary = validator.get_summary()
                    if summary.get('errors', 0) > 0:
                        status_items.append(f"✗ {summary['errors']} documentation error(s)")
                    elif summary.get('warnings', 0) > 0:
                        status_items.append(f"⚠ {summary['warnings']} documentation warning(s)")
                except Exception:
                    pass

            if not status_items:
                console.print("  [bold green]✅ Repository is healthy[/bold green]")
                console.print("  All systems operational")
            else:
                console.print(f"  [bold yellow]Issues found:[/bold yellow]")
                for item in status_items:
                    console.print(f"    {item}")

            # Suggested actions
            console.print(f"\n[bold]🔧 Suggested Actions[/bold]")
            actions = []

            if not chimera_lab_dir.exists():
                actions.append("Run [cyan]cmr repo init[/cyan] to initialize chimera-lab structure")
            else:
                try:
                    template_name = get_template_from_metadata(repo_path)
                    if template_name:
                        org_path = require_org_path()
                        template_dir = Path(org_path) / "template.topic" / template_name
                        if template_dir.exists():
                            structure_report = _repo_service.validate_markdown_structure(repo_path, template_dir)
                            if structure_report.missing:
                                actions.append("Run [cyan]cmr repo sync --execute[/cyan] to sync with template")

                        # Check validation
                        validator = DocsValidator(repo_path)
                        summary = validator.get_summary()
                        if summary.get('total', 0) > 0:
                            actions.append("Run [cyan]cmr docs check --verbose[/cyan] to see detailed validation issues")
                            if summary.get('errors', 0) > 0:
                                actions.append("Run [cyan]cmr docs fix --dry-run[/cyan] to preview automatic fixes")
                except Exception:
                    pass

            if not actions:
                actions.append("Repository appears to be in good state! 🎉")

            for action in actions:
                console.print(f"  • {action}")

        @self.command()
        def sync(
            path: Optional[Path] = Argument(None, help="Repository path (default: current directory)"),
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview changes without applying"),
            overwrite: bool = Option(False, "--overwrite", help="Overwrite existing files"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Synchronize repository with its template.

            Examples:
                cmr repo sync                    # Preview changes
                cmr repo sync --execute          # Apply changes
                cmr repo sync --overwrite --execute  # Force update
            """
            # Determine repository path
            if path is None:
                repo_path_str = require_repo_path()
                repo_path = Path(repo_path_str)
            else:
                repo_path = path.resolve()

            # Load repository metadata
            template_name = get_template_from_metadata(repo_path)
            load_repo_metadata(repo_path)

            console.print(f"[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Template:[/bold] {template_name}")
            console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}\n")

            # Find template
            org_path = require_org_path()

            template_dir = Path(org_path) / "template.topic" / template_name
            if not template_dir.exists():
                console.print(f"[red]Error:[/red] Template {template_name} not found")
                raise SystemExit(1)

            # Load skip_files from settings with strict typing
            from cmrlab.services.settings_service import SettingsService
            skip_files = SettingsService.get_skip_files(repo_path)

            # Scan template files
            template_files = []
            for item in template_dir.rglob("*"):
                if item.is_file() and ".git" not in str(item):
                    rel_path = item.relative_to(template_dir)
                    if str(rel_path) not in skip_files:
                        template_files.append(rel_path)

            # Analyze changes
            table = Table(title="Sync Preview" if dry_run else "Applied Changes")
            table.add_column("File", style="cyan")
            table.add_column("Action", style="yellow")
            table.add_column("Status", style="green")

            actions = []
            for rel_path in template_files:
                src = template_dir / rel_path
                dst = repo_path / rel_path

                if not dst.exists():
                    actions.append(("add", rel_path, src, dst))
                    table.add_row(str(rel_path), "ADD", ":check_mark:" if not dry_run else "Preview")
                elif overwrite:
                    actions.append(("update", rel_path, src, dst))
                    table.add_row(str(rel_path), "UPDATE", ":check_mark:" if not dry_run else "Preview")
                else:
                    table.add_row(str(rel_path), "SKIP", "Exists")

            console.print(table)

            if not dry_run:
                # Apply changes
                for action, rel_path, src, dst in actions:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_text(src.read_text())

                console.print(f"\n[bold green]Success![/bold green] Synchronized {len(actions)} files")
            else:
                console.print(f"\n[yellow]Dry run:[/yellow] {len(actions)} files would be modified")
                console.print("Run with [cyan]--execute[/cyan] to apply changes")

        @self.command()
        def issues(
            file: Optional[Path] = Option(None, "--file", "-f", help="Path to issues.json (default: .chimera-lab/issues.json or org-level config)"),
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview issue creation without applying changes"),
        ) -> None: # pyright: ignore[reportUnusedFunction]
            """Create GitHub issues from issues.json.

            Sources (priority):
            1) --file path provided
            2) <repo>/.chimera-lab/meta.json
            3) <org>/.chimera-lab/settings.json
            4) <org>/.github/issues.json

            Examples:
                cmr repo issues --dry-run
                cmr repo issues --execute
                cmr repo issues --file /tmp/issues.json --execute
            """

            try:
                result = subprocess.run([
                    "gh", "--version"
                ], capture_output=True, text=True, timeout=5)
                if result.returncode != 0:
                    print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")
            except FileNotFoundError:
                print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")

            repo_path = Path(require_repo_path())

            issues_path: Optional[Path] = None
            if file:
                issues_path = file.resolve()
            else:
                repo_meta = repo_path / ".chimera-lab" / "meta.json"
                if repo_meta.exists():
                    issues_path = repo_meta
                else:
                    org_path = Path(require_org_path())
                    org_settings = org_path / ".chimera-lab" / "settings.json"
                    org_github = org_path / ".github" / "issues.json"
                    if org_settings.exists():
                        issues_path = org_settings
                    elif org_github.exists():
                        issues_path = org_github

            if not issues_path or not issues_path.exists():
                print_error("Issues data not found (looked in repo meta.json and org defaults). Use --file to provide a path.")

            def _load_issues_from_file(path: Path) -> List[LocalIssueModel]:
                raw = load_json_file(path)
                if isinstance(raw, dict) and "items" in raw:
                    raw = raw.get("items", [])
                if not isinstance(raw, list):
                    print_error("issues.json must be an array or an object with 'items' list")

                issues_list: List[LocalIssueModel] = []
                errors: List[str] = []
                for idx, item in enumerate(raw):
                    try:
                        issues_list.append(LocalIssueModel.model_validate(item))
                    except Exception as e:
                        errors.append(f"Item {idx}: {e}")
                if errors:
                    console.print("[bold red]Invalid issues.json:[/bold red]")
                    for msg in errors:
                        console.print(f"  • {msg}")
                    raise typer.Exit(1)
                return issues_list

            issues_data = _load_issues_from_file(issues_path)

            # Fetch existing issues to avoid duplicates by title
            existing_titles: Set[str] = set()
            existing_result = subprocess.run(
                [
                    "gh",
                    "issue",
                    "list",
                    "--state",
                    "all",
                    "--limit",
                    "200",
                    "--json",
                    "title",
                    "--jq",
                    ".[].title",
                ],
                cwd=repo_path,
                capture_output=True,
                text=True,
            )
            if existing_result.returncode == 0:
                existing_titles = {line.strip() for line in existing_result.stdout.splitlines() if line.strip()}

            table = Table(title="Issues Preview" if dry_run else "Issues Applied")
            table.add_column("Title", style="cyan")
            table.add_column("Milestone", style="magenta")
            table.add_column("Labels", style="yellow")
            table.add_column("Assignees", style="blue")
            table.add_column("Status", style="green")

            if dry_run:
                for issue in issues_data:
                    status = "Exists" if issue.title in existing_titles else "Preview"
                    labels_str = ", ".join(issue.labels) if issue.labels else ""
                    assignees_str = ", ".join(issue.assignees) if issue.assignees else ""
                    table.add_row(issue.title, issue.milestone or "", labels_str, assignees_str, status)
                console.print(table)
                console.print("\n[yellow]Dry run:[/yellow] no changes applied. Use --execute to create issues.")
                return

            for issue in issues_data:
                if issue.title in existing_titles:
                    labels_str = ", ".join(issue.labels) if issue.labels else ""
                    assignees_str = ", ".join(issue.assignees) if issue.assignees else ""
                    table.add_row(issue.title, issue.milestone or "", labels_str, assignees_str, "Exists")
                    continue

                args = [
                    "gh", "issue", "create",
                    "--title", issue.title,
                ]
                if issue.milestone:
                    args.extend(["--milestone", issue.milestone])
                if issue.labels:
                    for lbl in issue.labels:
                        args.extend(["--label", lbl])
                if issue.assignees:
                    for user in issue.assignees:
                        args.extend(["--assignee", user])
                # Attach estimate to body if provided
                if issue.estimate_hours is not None:
                    body_text = f"Estimate: {issue.estimate_hours}h"
                    args.extend(["--body", body_text])
                else:
                    args.extend(["--body", ""])

                result = subprocess.run(
                    args,
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )

                labels_str = ", ".join(issue.labels) if issue.labels else ""
                assignees_str = ", ".join(issue.assignees) if issue.assignees else ""

                if result.returncode == 0:
                    table.add_row(issue.title, issue.milestone or "", labels_str, assignees_str, ":check_mark: created")
                else:
                    error_msg = result.stderr.strip() or "unknown error"
                    table.add_row(issue.title, issue.milestone or "", labels_str, assignees_str, f"Error: {error_msg}")

            console.print(table)
            console.print("\n[bold green]Done[/bold green] issues processed.")

        @self.command()
        def milestones(
            set_name: Optional[str] = Option("default", "--set", "-s", help="Milestone set name inside milestones.json"),
            file: Optional[Path] = Option(None, "--file", "-f", help="Path to milestones.json (default: .chimera-lab/milestones.json or org-level config)"),
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview milestone creation without applying changes"),
        ) -> None: # pyright: ignore[reportUnusedFunction]
            """Create GitHub milestones from milestones.json.

            Sources (priority):
            1) --file path provided
            2) <repo>/.chimera-lab/meta.json
            3) <org>/.chimera-lab/settings.json
            4) <org>/.github/milestones.json

            Examples:
                cmr repo milestones --set default           # dry-run
                cmr repo milestones --execute               # apply default set
                cmr repo milestones --set release --execute
                cmr repo milestones --file /tmp/custom.json --set default --execute
            """

            try:
                result = subprocess.run([
                    "gh", "--version"
                ], capture_output=True, text=True, timeout=5)
                if result.returncode != 0:
                    print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")
            except FileNotFoundError:
                print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")

            repo_path = Path(require_repo_path())

            milestones_path: Optional[Path] = None
            if file:
                milestones_path = file.resolve()
            else:
                repo_meta = repo_path / ".chimera-lab" / "meta.json"
                if repo_meta.exists():
                    milestones_path = repo_meta
                else:
                    org_path = Path(require_org_path())
                    org_settings = org_path / ".chimera-lab" / "settings.json"
                    org_github = org_path / ".github" / "milestones.json"
                    if org_settings.exists():
                        milestones_path = org_settings
                    elif org_github.exists():
                        milestones_path = org_github

            if not milestones_path or not milestones_path.exists():
                print_error("Milestones data not found (looked in repo meta.json and org defaults). Use --file to provide a path.")

            def _load_milestones_from_file(path: Path) -> Dict[str, List[MilestoneModel]]:
                raw = load_json_file(path)
                if isinstance(raw, list):
                    raw = {"default": raw}
                if not isinstance(raw, dict):
                    print_error("milestones.json must be an object or array of milestones")

                validated: Dict[str, List[MilestoneModel]] = {}
                issues: List[str] = []
                for key, value in raw.items():
                    if not isinstance(value, list):
                        issues.append(f"Milestone set '{key}' is not a list")
                        continue
                    entries: List[MilestoneModel] = []
                    for idx, item in enumerate(value):
                        try:
                            entries.append(MilestoneModel.model_validate(item))
                        except Exception as e:
                            issues.append(f"Set '{key}' item {idx}: {e}")
                    if entries:
                        validated[key] = entries
                if issues:
                    console.print("[bold red]Invalid milestones.json:[/bold red]")
                    for msg in issues:
                        console.print(f"  • {msg}")
                    raise typer.Exit(1)
                return validated

            milestone_sets = _load_milestones_from_file(milestones_path)

            available_sets = sorted(milestone_sets.keys())
            if set_name and set_name not in milestone_sets:
                print_error(f"Milestone set '{set_name}' not found. Available: {', '.join(available_sets)}")

            target_set = set_name or "default"
            milestones_to_apply = milestone_sets[target_set]

            console.print(f"\n[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Milestones file:[/bold] {milestones_path}")
            console.print(f"[bold]Set:[/bold] {target_set}")
            console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}\n")

            table = Table(title="Milestones Preview" if dry_run else "Milestones Applied")
            table.add_column("Title", style="cyan")
            table.add_column("Due On", style="magenta")
            table.add_column("State", style="yellow")
            table.add_column("Status", style="green")

            repo_full_name: Optional[str] = None
            try:
                view_result = subprocess.run(
                    ["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )
                if view_result.returncode == 0:
                    repo_full_name = view_result.stdout.strip()
            except Exception:
                repo_full_name = None

            existing_titles: Set[str] = set()
            if repo_full_name:
                existing_result = subprocess.run(
                    [
                        "gh",
                        "api",
                        f"repos/{repo_full_name}/milestones",
                        "--paginate",
                        "--jq",
                        ".[].title",
                    ],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )
                if existing_result.returncode == 0:
                    existing_titles = {line.strip() for line in existing_result.stdout.splitlines() if line.strip()}

            if dry_run:
                for ms in milestones_to_apply:
                    status = "Exists" if ms.title in existing_titles else "Preview"
                    table.add_row(ms.title, ms.due_on or "", ms.state or "open", status)
                console.print(table)
                console.print("\n[yellow]Dry run:[/yellow] no changes applied. Use --execute to create milestones.")
                return

            for ms in milestones_to_apply:
                if ms.title in existing_titles:
                    table.add_row(ms.title, ms.due_on or "", ms.state or "open", "Exists")
                    continue

                args = [
                    "gh",
                    "api",
                    f"repos/{repo_full_name}/milestones" if repo_full_name else "repos/:owner/:repo/milestones",
                    "-X",
                    "POST",
                    "-f",
                    f"title={ms.title}",
                ]
                if ms.description:
                    args.extend(["-f", f"description={ms.description}"])
                if ms.due_on:
                    args.extend(["-f", f"due_on={ms.due_on}"])
                if ms.state:
                    args.extend(["-f", f"state={ms.state}"])

                result = subprocess.run(
                    args,
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )

                if result.returncode == 0:
                    table.add_row(ms.title, ms.due_on or "", ms.state or "open", ":check_mark: created")
                else:
                    error_msg = result.stderr.strip() or "unknown error"
                    table.add_row(ms.title, ms.due_on or "", ms.state or "open", f"Error: {error_msg}")

            console.print(table)
            console.print("\n[bold green]Done[/bold green] milestones processed.")

        @self.command()
        def labels(
            set_name: Optional[str] = Option("default", "--set", "-s", help="Label set name inside labels.json"),
            file: Optional[Path] = Option(None, "--file", "-f", help="Path to labels.json (default: .chimera-lab/labels.json or org-level config)"),
            dry_run: bool = Option(True, "--dry-run/--execute", help="Preview label creation without applying changes"),
            force: bool = Option(True, "--force/--no-force", help="Use gh --force to upsert labels"),
        ) -> None: # pyright: ignore[reportUnusedFunction]
            """Create GitHub labels from labels.json.

            Sources (priority):
            1) --file path provided
            2) <repo>/.chimera-lab/meta.json
            3) <org>/.chimera-lab/settings.json
            4) <org>/.github/labels.json

            Examples:
                cmr repo labels --set default           # dry-run
                cmr repo labels --execute               # apply default set
                cmr repo labels --set priority --execute
                cmr repo labels --file /tmp/custom.json --set default --execute
            """

            # Ensure gh CLI is available
            try:
                result = subprocess.run([
                    "gh", "--version"
                ], capture_output=True, text=True, timeout=5)
                if result.returncode != 0:
                    print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")
            except FileNotFoundError:
                print_error("GitHub CLI (gh) not available. Install from https://cli.github.com/")

            repo_path = Path(require_repo_path())

            # Resolve labels file
            labels_path: Optional[Path] = None
            if file:
                labels_path = file.resolve()
            else:
                repo_meta = repo_path / ".chimera-lab" / "meta.json"
                if repo_meta.exists():
                    labels_path = repo_meta
                else:
                    org_path = Path(require_org_path())
                    org_settings = org_path / ".chimera-lab" / "settings.json"
                    org_github = org_path / ".github" / "labels.json"
                    if org_settings.exists():
                        labels_path = org_settings
                    elif org_github.exists():
                        labels_path = org_github

            if not labels_path or not labels_path.exists():
                print_error("Labels data not found (looked in repo meta.json and org defaults). Use --file to provide a path.")

            # Load and validate labels
            def _load_labels_from_file(path: Path) -> Dict[str, List[LabelModel]]:
                raw = load_json_file(path)
                # Accept list or dict
                if isinstance(raw, list):
                    raw = {"default": raw}
                if not isinstance(raw, dict):
                    print_error("labels.json must be an object or array of labels")

                validated: Dict[str, List[LabelModel]] = {}
                issues: List[str] = []
                for key, value in raw.items():
                    if not isinstance(value, list):
                        issues.append(f"Label set '{key}' is not a list")
                        continue
                    entries: List[LabelModel] = []
                    for idx, item in enumerate(value):
                        try:
                            entries.append(LabelModel.model_validate(item))
                        except Exception as e:
                            issues.append(f"Set '{key}' item {idx}: {e}")
                    if entries:
                        validated[key] = entries
                if issues:
                    console.print("[bold red]Invalid labels.json:[/bold red]")
                    for msg in issues:
                        console.print(f"  • {msg}")
                    raise typer.Exit(1)
                return validated

            label_sets = _load_labels_from_file(labels_path)

            available_sets = sorted(label_sets.keys())
            if set_name and set_name not in label_sets:
                print_error(f"Label set '{set_name}' not found. Available: {', '.join(available_sets)}")

            target_set = set_name or "default"
            labels_to_apply = label_sets[target_set]

            console.print(f"\n[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Labels file:[/bold] {labels_path}")
            console.print(f"[bold]Set:[/bold] {target_set}")
            console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}\n")

            table = Table(title="Labels Preview" if dry_run else "Labels Applied")
            table.add_column("Name", style="cyan")
            table.add_column("Description", style="magenta")
            table.add_column("Color", style="yellow")
            table.add_column("Status", style="green")

            def _color_hex(label: LabelModel) -> str:
                """Return hex color without leading # and with fallback."""
                color_value = getattr(label, "color", None)
                if color_value is None:
                    return "ededed"
                color_str = str(color_value).lstrip("#")
                return color_str.lower() or "ededed"

            if dry_run:
                for lbl in labels_to_apply:
                    table.add_row(lbl.name, lbl.description or "", _color_hex(lbl), "Preview")
                console.print(table)
                console.print("\n[yellow]Dry run:[/yellow] no changes applied. Use --execute to create/update labels.")
                return

            # Execute creation via gh
            for lbl in labels_to_apply:
                args = [
                    "gh", "label", "create", lbl.name,
                    "--color", _color_hex(lbl),
                ]
                if lbl.description:
                    args.extend(["--description", lbl.description])
                if force:
                    args.append("--force")

                result = subprocess.run(
                    args,
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )

                if result.returncode == 0:
                    table.add_row(lbl.name, lbl.description or "", _color_hex(lbl), ":check_mark: created/updated")
                else:
                    error_msg = result.stderr.strip() or "unknown error"
                    table.add_row(lbl.name, lbl.description or "", _color_hex(lbl), f"Error: {error_msg}")

            console.print(table)
            console.print("\n[bold green]Done[/bold green] labels processed.")

# ============================================================================
# Template Management Subgroup
# ============================================================================

# Documentation file patterns are now configurable via settings.json
# See src/cmrlab/utils/patterns.py for default patterns and configuration


def _relpath(path: Path) -> Path:
    """Return path relative to CWD when possible for user-friendly output."""
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path.resolve()


def _has_template(repo_path: Path) -> tuple[bool, Optional[str]]:
    """Check if repository has a template defined.

    Uses TemplateService to discover template and automatically add submodule if needed.

    Returns:
        Tuple of (has_template, template_name)
        - (False, None) if no template or template is null
        - (True, name) if template is defined
    """
    from cmrlab.services.metadata_service import MetadataService

    # Load meta.json to check template field
    meta_service = MetadataService(repo_path)
    meta = meta_service.load_metadata()

    if not meta or not hasattr(meta, 'repo'):
        return False, None

    template_name = meta.repo.template if hasattr(meta.repo, 'template') else None

    # Check if template is null, empty, or not present
    if not template_name or template_name == "null" or template_name.strip() == "":
        return False, None

    # Try to discover template directory (includes automatic submodule addition)
    try:
        template_dir = _template_service.discover_template_dir(repo_path)
        if not template_dir:
            return False, None
    except Exception:
        return False, None

    return True, template_name


def _load_template_update_config(repo_path: Path) -> Dict[str, Any]:
    """Load template_update configuration from settings.json.
    
    Returns:
        Dict with template_update config, or empty dict if not configured.
        Expected keys: interactive_delete, never_delete, always_delete
    """
    settings_file = repo_path / ".chimera-lab" / "settings.json"
    if not settings_file.exists():
        return {}
    
    try:
        import json
        data = json.loads(settings_file.read_text())
        return data.get("template_update", {})
    except Exception:
        return {}


def _match_delete_pattern(file_path: str, patterns: set[str]) -> bool:
    """Check if file_path matches any pattern in patterns set.
    
    Supports:
    - Exact match: "pyproject.toml"
    - Glob patterns: "*.md", "docs/*"
    """
    from fnmatch import fnmatch
    
    for pattern in patterns:
        if fnmatch(file_path, pattern) or file_path == pattern:
            return True
    return False


def _find_template_dir(template_name: str, repo_path: Path) -> Path:
    """Locate the template directory for a repository.

    Uses the local 'template' name from meta.json to find:
    1. Checked-out template submodule in .chimera-lab/.template or .github/.template
    2. Template in organization's template.topic/<template_name> directory

    Args:
        template_name: Local template name from meta.json 'template' field
        repo_path: Path to repository

    Returns:
        Path to template directory
    """
    # Check .chimera-lab/.template first (submodule)
    local_template_dir = repo_path / ".chimera-lab" / ".template"
    if local_template_dir.exists() and local_template_dir.is_dir():
        return local_template_dir

    # Check .github/.template (alternative submodule location)
    github_template_dir = repo_path / ".github" / ".template"
    if github_template_dir.exists() and github_template_dir.is_dir():
        return github_template_dir

    # Fallback to organization template.topic/<template_name>
    org_path = Path(require_org_path())
    candidate = org_path / "template.topic" / template_name

    # Support text reference file storing the template name
    reference_file = local_template_dir
    if reference_file.exists() and reference_file.is_file():
        declared = reference_file.read_text().strip()
        declared_path = org_path / "template.topic" / declared
        if declared and declared_path.exists():
            return declared_path

    if candidate.exists():
        return candidate

    raise ValueError(
        f"Template '{template_name}' not found. Checked:"
        f"\n  - {local_template_dir} (submodule)"
        f"\n  - {github_template_dir} (submodule)"
        f"\n  - {candidate} (organization template)"
    )


def _get_remote_template_url(repo_path: Path) -> Optional[str]:
    """Get remote template URL from meta.json.

    Args:
        repo_path: Path to repository

    Returns:
        Remote template URL or None if not defined
    """
    meta = load_repo_metadata(repo_path)
    if not meta:
        return None

    return meta.get("remote_template")


def _update_template_metadata(repo_path: Path, template_name: Optional[str] = None, remote_url: Optional[str] = None):
    """Update template-related fields in meta.json.

    Args:
        repo_path: Path to repository
        template_name: Local template name (updates 'template' field)
        remote_url: Remote template URL (updates 'remote_template' field)
    """
    meta = load_repo_metadata(repo_path)
    if not meta:
        meta = {}

    if template_name is not None:
        if "repo" not in meta:
            meta["repo"] = {}
        meta["repo"]["template"] = template_name

    if remote_url is not None:
        meta["remote_template"] = remote_url

    save_repo_metadata(repo_path, meta)


def _collect_template_docs(template_dir: Path, include_github: bool = False, repo_path: Optional[Path] = None) -> List[Path]:
    """Collect documentation files from a template directory using configurable patterns.

    Returns relative paths for markdown and common policy files, optionally
    including .github assets.

    Args:
        template_dir: Directory containing template files
        include_github: Whether to include .github patterns
        repo_path: Repository path to load patterns from (uses template_dir parent if None)
    """
    collected: List[Path] = []
    seen = set()

    # Determine repository path for pattern loading
    if repo_path is None:
        repo_path = template_dir.parent

    patterns = get_doc_patterns(repo_path, include_github=include_github)

    for pattern in patterns:
        for item in template_dir.glob(pattern):
            if not item.is_file():
                continue

            rel = item.relative_to(template_dir)
            if rel not in seen:
                seen.add(rel)
                collected.append(rel)

    return sorted(collected)


template_app = Typer(
    name="template",
    help="Manage repository template files",
    no_args_is_help=True,
)


@template_app.command()
def install(
    template_name: str = typer.Argument(
        ...,
        help="Template name to install (e.g., app.template, topic.template)"
    ),
    remote_url: Optional[str] = typer.Option(
        None,
        "--remote",
        "-r",
        help="Remote template URL (defaults to chimera-lab GitHub organization)"
    ),
    submodule: bool = typer.Option(
        True,
        "--submodule/--no-submodule",
        help="Add template as git submodule"
    ),
    copy_docs: bool = typer.Option(
        False,
        "--copy-docs",
        help="Copy documentation files from template after installation"
    ),
) -> None:
    """Install a template for this repository.

    Updates meta.json with template information and optionally adds the template
    as a git submodule. This allows repositories without templates to adopt one.

    Examples:
        # Install app template
        cmr repo template install app.template

        # Install custom template with remote URL
        cmr repo template install my.template --remote https://github.com/user/my.template

        # Install and copy documentation files
        cmr repo template install app.template --copy-docs

        # Install without submodule (use org template directory)
        cmr repo template install app.template --no-submodule
    """
    try:
        from cmrlab.services.metadata_service import MetadataService
        import json

        repo_path = Path.cwd()

        # Verify .chimera-lab exists
        chimera_lab_dir = repo_path / ".chimera-lab"
        if not chimera_lab_dir.exists():
            console.print("[bold red]Error:[/bold red] Not a chimera-lab repository")
            console.print("[dim]Run 'cmr repo init' first[/dim]")
            raise typer.Exit(1)

        # Load current metadata
        meta_service = MetadataService(repo_path)
        meta = meta_service.load_metadata()

        if not meta:
            console.print("[bold red]Error:[/bold red] Could not load meta.json")
            raise typer.Exit(1)

        # Check if template already exists
        current_template = meta.repo.template if hasattr(meta.repo, 'template') else None
        if current_template and current_template != "null" and current_template.strip():
            console.print(f"[yellow]Repository already has template:[/yellow] {current_template}")
            confirm = typer.confirm("Replace existing template?", default=False)
            if not confirm:
                console.print("[yellow]Cancelled by user[/yellow]")
                return

        # Generate remote URL if not provided
        if not remote_url:
            if ".template" in template_name:
                remote_url = f"https://github.com/chimera-lab/{template_name}"
            else:
                console.print(f"[yellow]Warning:[/yellow] Template name '{template_name}' doesn't follow .template convention")
                console.print("[dim]Defaulting to chimera-lab organization[/dim]")
                remote_url = f"https://github.com/chimera-lab/{template_name}"

        # Update meta.json
        meta.repo.template = template_name
        meta.remote_template = remote_url

        # Save updated metadata using centralized function
        meta_dict = meta.to_dict_smart()
        save_repo_metadata(repo_path, meta_dict)

        console.print(f"\n[bold green]:check_mark: Template installed:[/bold green]")
        console.print(f"  Template: [cyan]{template_name}[/cyan]")
        console.print(f"  Remote: [blue]{remote_url}[/blue]")

        # Add submodule if requested
        if submodule:
            console.print(f"\n[dim]Adding template as git submodule...[/dim]")
            submodule_path = chimera_lab_dir / ".template"

            try:
                import subprocess
                result = subprocess.run(
                    ["git", "submodule", "add", "-f", remote_url, str(submodule_path)],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    check=False
                )

                if result.returncode == 0:
                    console.print(f"[green]:check_mark: Submodule added at {submodule_path.relative_to(repo_path)}[/green]")
                else:
                    # Check if submodule already exists
                    if "already exists" in result.stderr.lower():
                        console.print(f"[yellow]Submodule already exists at {submodule_path.relative_to(repo_path)}[/yellow]")
                    else:
                        console.print(f"[yellow]Warning:[/yellow] Could not add submodule")
                        console.print(f"[dim]{result.stderr.strip()}[/dim]")
                        console.print(f"[dim]You can add it manually: git submodule add {remote_url} {submodule_path}[/dim]")
            except FileNotFoundError:
                console.print("[yellow]Warning:[/yellow] git command not found")
                console.print("[dim]Submodule not added - install git to use this feature[/dim]")

        # Copy docs if requested
        if copy_docs:
            console.print(f"\n[dim]Copying documentation files...[/dim]")
            try:
                # Check if template is available
                has_template, _ = _has_template(repo_path)
                if has_template:
                    template_dir = _find_template_dir(template_name, repo_path)
                    doc_paths = _collect_template_docs(template_dir, include_github=False, repo_path=repo_path)

                    copied = 0
                    for rel_path in doc_paths:
                        src = template_dir / rel_path
                        dst = repo_path / rel_path

                        if dst.exists():
                            console.print(f"[yellow]Skip[/yellow] {rel_path} (exists)")
                            continue

                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, dst)
                        console.print(f":check_mark: {rel_path}")
                        copied += 1

                    console.print(f"\n[green]Copied {copied} documentation file(s)[/green]")
                else:
                    console.print("[yellow]Template not yet available - run 'git submodule update --init' first[/yellow]")
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Could not copy docs: {e}")

        console.print("\n[bold green]✨ Template installation complete![/bold green]")
        console.print("\n[dim]Next steps:[/dim]")
        if submodule:
            console.print("[dim]  • Run 'git submodule update --init' to fetch template files[/dim]")
        console.print("[dim]  • Use 'cmr repo template list' to see available files[/dim]")
        console.print("[dim]  • Use 'cmr repo template reset' to copy documentation[/dim]")

    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(1)


@template_app.command("list")
def list_files() -> None:
    """List files available in the repository's template.

    Shows all documentation and template files from the template associated
    with the current repository (from .chimera-lab/meta.json).

    Examples:
        cmr repo template list
    """
    try:
        repo_path = Path.cwd()

        # Check if repository has template
        has_template, template_name = _has_template(repo_path)
        if not has_template:
            console.print("[yellow]This repository does not have a template configured[/yellow]")
            console.print("[dim]Use 'cmr repo template install <name>' to add a template[/dim]")
            raise typer.Exit(0)

        # Find template directory
        template_dir = _find_template_dir(template_name, repo_path)

        # Get remote template URL if available
        remote_template_url = _get_remote_template_url(repo_path)

        # Collect all template files
        files = _collect_template_docs(template_dir, include_github=True, repo_path=repo_path)

        if not files:
            console.print(f"[yellow]No template files found in {template_name}[/yellow]")
            return

        # Display template information
        console.print(f"\n[bold]Template Information:[/bold]")
        console.print(f"  Local template: [cyan]{template_name}[/cyan]")
        if remote_template_url:
            console.print(f"  Remote template: [blue]{remote_template_url}[/blue]")
        else:
            console.print(f"  Remote template: [dim]Not specified[/dim]")
        console.print(f"  Location: [dim]{_relpath(template_dir)}[/dim]")

        # Display as table
        table = Table(title=f"Template Files: {template_name}")
        table.add_column("File", style="cyan")
        table.add_column("Path", style="dim")

        for file in files:
            table.add_row(file.name, str(file.parent) if file.parent != Path(".") else ".")

        console.print(table)

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@template_app.command()
def reset(
    path: str = typer.Argument(
        ".",
        help="Path to repository to reset documentation for"
    ),
    path_option: Optional[str] = typer.Option(
        None,
        "--path",
        "-d",
        help="Repository path override (defaults to current directory)"
    ),
    template: Optional[str] = typer.Option(
        None,
        "--template",
        help="Override template name (defaults to detected template)"
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Overwrite existing documentation files"
    ),
    include_github: bool = typer.Option(
        False,
        "--include-github",
        help="Include .github documentation assets"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview actions without writing files"
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        help="Proceed without confirmation (non-interactive)"
    ),
    pattern: Optional[str] = typer.Option(
        None,
        "--pattern",
        "-p",
        help="Glob to select which template docs to copy (e.g., README.md or docs/*.md)"
    ),
) -> None:
    """Reset documentation files from the repository template.

    Copies documentation assets from the detected template repository into the
    target repository. This is useful when local docs drift from the template
    and need to be recreated.

    Examples:
        cmr repo template reset
        cmr repo template reset --overwrite
        cmr repo template reset --pattern "README.md"
    """
    try:
        # Use PathResolver to find repo root if not explicitly provided
        if path_option or path != ".":
            # User provided an explicit path
            target_path = path_option or path
            resolved_path = Path(target_path).resolve()

            if not resolved_path.exists():
                console.print(f"[bold red]Error:[/bold red] Path not found: {target_path}")
                raise typer.Exit(1)

            repo_path = resolved_path if resolved_path.is_dir() else resolved_path.parent
        else:
            # No explicit path, use PathResolver to find repo root
            repo_path = PathResolver.get_repo_path()
            if not repo_path:
                console.print("[bold red]Error:[/bold red] Not in a repository")
                console.print("[dim]Run this command from within a repository or use --path to specify one[/dim]")
                raise typer.Exit(1)

        # Check if repository has template
        has_template, template_name_from_meta = _has_template(repo_path)
        if not has_template and not template:
            console.print("[yellow]This repository does not have a template configured[/yellow]")
            console.print("[dim]Use 'cmr repo template install <name>' to add a template first[/dim]")
            raise typer.Exit(0)

        # Use override or detected template
        template_name = template or template_name_from_meta

        template_dir = _find_template_dir(template_name, repo_path)
        doc_paths = _collect_template_docs(template_dir, include_github=include_github, repo_path=repo_path)

        if pattern:
            doc_paths = [p for p in doc_paths if fnmatch.fnmatch(str(p), pattern)]

        if not doc_paths:
            console.print("[yellow]No documentation files found in template[/yellow]")
            return

        console.print(
            f"\n🧹 [bold]Reset Documentation[/bold]\n"
            f"   Repo: {_relpath(repo_path)}\n"
            f"   Template: {template_name}\n"
            f"   Source: {_relpath(template_dir)}\n"
            f"   Mode: {'DRY-RUN' if dry_run else 'APPLY'}\n"
        )

        if not dry_run and not yes:
            confirm = typer.confirm(
                f"Reset documentation by copying {len(doc_paths)} file(s) from the template?",
                default=False,
            )
            if not confirm:
                console.print("[yellow]Cancelled by user[/yellow]")
                return

        copied: List[Path] = []
        skipped: List[Path] = []

        for rel_path in doc_paths:
            src = template_dir / rel_path
            dst = repo_path / rel_path

            if dst.exists() and not overwrite:
                skipped.append(rel_path)
                console.print(f"[yellow]Skip[/yellow] {rel_path} (exists)")
                continue

            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

            copied.append(rel_path)
            console.print(f":check_mark: {rel_path}")

        console.print("\n[bold]Summary:[/bold]")
        console.print(f"  Copied: {len(copied)}")
        console.print(f"  Skipped: {len(skipped)}")

        if dry_run:
            console.print("\n[cyan]No files were written (dry-run)[/cyan]")
        else:
            console.print("\n[bold green]✅ Documentation reset complete[/bold green]")

    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@template_app.command()
def update(
    manifest: Optional[Path] = typer.Argument(None, help="Path to template manifest (JSON/YAML); if omitted, auto-discover"),
    dest: Optional[Path] = typer.Argument(None, help="Destination root (defaults to current directory)"),
    template_root: Optional[Path] = typer.Option(
        None, "--template-root", help="Root directory containing template source files"
    ),
    var: Optional[List[str]] = typer.Option(
        None, "--var", help="Variable overrides as key=value (repeatable)",
    ),
    dry_run: bool = typer.Option(False, "--dry-run/--no-dry-run", help="Do not write files; report actions"),
    push: bool = typer.Option(True, "--push/--no-push", help="Commit and push template submodule update"),
    skip_submodule_update: bool = typer.Option(
        False, "--skip-submodule-update", help="Skip updating the template submodule"
    ),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompts"),
    delete: bool = typer.Option(True, "--delete/--no-delete", help="Delete files removed from template"),
    delete_path: Optional[List[str]] = typer.Option(
        None, "--delete-path", help="Specific paths to delete (bypasses confirmation)"
    ),
    no_delete_path: Optional[List[str]] = typer.Option(
        None, "--no-delete-path", help="Specific paths to never delete"
    ),
    interactive_delete: Optional[bool] = typer.Option(
        None, "--interactive-delete/--no-interactive-delete",
        help="Ask for confirmation before each deletion (default: from config or False)"
    ),
    force: bool = typer.Option(False, "--force", "-f", help="Force update even with uncommitted changes"),
) -> None:
    """Update template submodule and apply changes to repository.

    Fetches the latest template from remote, updates the submodule pointer,
    commits and pushes the update, then applies template files to the repository.

    Prerequisites:
    - Repository must have no uncommitted changes (use --force to override)

    Steps performed:
    1. Check for uncommitted changes (abort if found, unless --force)
    2. Fetch latest template from remote
    3. Update submodule to latest commit
    4. Commit and push submodule update (unless --no-push)
    5. Show preview of changes (add/update/delete)
    6. Apply changes after confirmation (unless --yes or --dry-run)
    7. Run validation to show sync status

    File discovery includes hidden files (.github/, .gitattributes, etc.)
    but excludes .git/ and .chimera-lab/ directories.

    Delete behavior (default: enabled):
    - Only deletes from template-managed directories
    - Never deletes .gitmodules, .gitconfig, or .git files
    - Respects --no-delete-path and settings.json never_delete list
    - With --interactive-delete: asks for each file individually
    - With --delete-path: deletes specified paths without confirmation
    - Safe for repository-specific files outside template structure

    Configuration (settings.json):
        "template_update": {
            "interactive_delete": false,
            "never_delete": ["pyproject.toml"],
            "always_delete": []
        }

    Example:
        cmr repo template update                          # Update with confirmation
        cmr repo template update --yes                    # Skip confirmation
        cmr repo template update --dry-run                # Preview changes only
        cmr repo template update --no-delete              # Don't delete any files
        cmr repo template update --interactive-delete     # Ask for each deletion
        cmr repo template update --no-delete-path pyproject.toml  # Keep specific file
        cmr repo template update --delete-path old.md     # Force delete specific file
        cmr repo template update --no-push                # Update locally only
        cmr repo template update --force                  # Update with uncommitted changes
    """
    try:
        dest_root = dest or Path.cwd()

        # Check if repository has template
        has_template, template_name = _has_template(dest_root)
        if not has_template:
            console.print("[yellow]This repository does not have a template configured[/yellow]")
            console.print("[dim]Use 'cmr repo template install <name>' to add a template first[/dim]")
            raise typer.Exit(0)

        console.print(f"[bold cyan]:gear: Template Update[/bold cyan]")
        console.print(f"[dim]Repository template: {template_name}[/dim]")

        # Load template_update config from settings.json
        template_update_config = _load_template_update_config(dest_root)
        
        # Resolve interactive_delete: CLI > config > default (False)
        use_interactive_delete = interactive_delete
        if use_interactive_delete is None:
            use_interactive_delete = template_update_config.get("interactive_delete", False)
        
        # Build never_delete set from config + CLI
        never_delete_set: set[str] = set(template_update_config.get("never_delete", []))
        if no_delete_path:
            never_delete_set.update(no_delete_path)
        
        # Build always_delete set from config + CLI
        always_delete_set: set[str] = set(template_update_config.get("always_delete", []))
        if delete_path:
            always_delete_set.update(delete_path)

        # Check for uncommitted changes (unless --force or --dry-run)
        if not force and not dry_run:
            git_client = GitClient()
            status_result = git_client.run_git_command(
                ["status", "--porcelain"],
                cwd=dest_root,
                timeout=10
            )
            if status_result.returncode == 0 and status_result.stdout.strip():
                console.print("\n[bold red]:cross_mark: Repository has uncommitted changes[/bold red]")
                console.print("[dim]Commit or stash your changes before updating template[/dim]")
                console.print("[dim]Use --force to update anyway, or --dry-run to preview changes[/dim]")
                raise typer.Exit(1)

        # Step 1: Update template submodule (unless skipped)
        if not skip_submodule_update:
            template_dir = _find_template_dir(template_name, dest_root)
            template_submodule_path = None

            # Find which submodule path contains the template
            for potential_path in [".chimera-lab/.template", ".github/.template"]:
                full_path = dest_root / potential_path
                if full_path.exists() and full_path.is_dir():
                    # Check if this is a git submodule
                    gitmodules_file = dest_root / ".gitmodules"
                    if gitmodules_file.exists():
                        gitmodules_content = gitmodules_file.read_text()
                        if potential_path in gitmodules_content:
                            template_submodule_path = potential_path
                            break

            if template_submodule_path:
                console.print(f"[yellow]:arrows_counterclockwise:[/yellow] Updating template submodule: {template_submodule_path}")

                git_client = GitClient()

                # First, fetch latest changes from remote
                fetch_result = git_client.run_git_command(
                    ["fetch", "--all"],
                    cwd=dest_root / template_submodule_path,
                    timeout=30
                )

                if not fetch_result.success:
                    console.print(f"[yellow]:warning:[/yellow] Failed to fetch from remote:")
                    console.print(f"[dim]{fetch_result.stderr}[/dim]")

                # Update submodule to latest from remote branch
                update_result = git_client.update_submodule(
                    repo_path=dest_root,
                    submodule_path=template_submodule_path,
                    remote=True,
                    recursive=False
                )

                if update_result.success:
                    console.print(f"[green]:check_mark:[/green] Template submodule updated to latest")

                    # Show what changed
                    try:
                        status_result = git_client.run_git_command(
                            ["log", "-1", "--oneline"],
                            cwd=dest_root / template_submodule_path,
                            timeout=5
                        )
                        if status_result.success and status_result.stdout:
                            console.print(f"[dim]Latest commit: {status_result.stdout.strip()}[/dim]")
                    except:
                        pass

                    # Commit and push submodule update if requested
                    if push and not dry_run:
                        # Stage the submodule update
                        stage_result = git_client.run_git_command(
                            ["add", template_submodule_path],
                            cwd=dest_root,
                            timeout=10
                        )

                        if stage_result.success:
                            # Check if there's anything to commit
                            diff_result = git_client.run_git_command(
                                ["diff", "--cached", "--quiet"],
                                cwd=dest_root,
                                timeout=5
                            )

                            if not diff_result.success:  # Non-zero exit means there are changes
                                # Commit the submodule update
                                commit_result = git_client.run_git_command(
                                    ["commit", "-m", f"chore: update {template_name} template to latest"],
                                    cwd=dest_root,
                                    timeout=15
                                )

                                if commit_result.success:
                                    console.print(f"[green]:check_mark:[/green] Committed template submodule update")

                                    # Push to remote
                                    push_result = git_client.run_git_command(
                                        ["push"],
                                        cwd=dest_root,
                                        timeout=60
                                    )

                                    if push_result.success:
                                        console.print(f"[green]:check_mark:[/green] Pushed template update to remote")
                                    else:
                                        console.print(f"[yellow]:warning:[/yellow] Failed to push:")
                                        console.print(f"[dim]{push_result.stderr}[/dim]")
                                else:
                                    console.print(f"[yellow]:warning:[/yellow] Failed to commit:")
                                    console.print(f"[dim]{commit_result.stderr}[/dim]")
                            else:
                                console.print(f"[dim]No submodule changes to commit[/dim]")
                        else:
                            console.print(f"[yellow]:warning:[/yellow] Failed to stage submodule update")
                else:
                    console.print(f"[yellow]:warning:[/yellow] Failed to update template submodule:")
                    console.print(f"[dim]{update_result.stderr}[/dim]")
                    console.print("[dim]Continuing with current template version...[/dim]")
            else:
                console.print("[dim]No template submodule found, skipping submodule update[/dim]")
        else:
            console.print("[dim]Skipping template submodule update (--skip-submodule-update)[/dim]")

        # Step 2: Get template configuration and directory
        template_config = _template_service.get_template_config(dest_root)
        template_dir = _template_service.discover_template_dir(dest_root)

        if not template_dir:
            console.print("[bold red]Error:[/bold red] No template directory found.")
            console.print("Template configuration should be in:")
            console.print("  - .chimera-lab/meta.json (template field)")
            console.print("  - .chimera-lab/settings.json (custom_variables)")
            console.print("  - Repository template submodule or organization template")
            console.print("")
            console.print("Use 'cmr repo init --template <name>' to initialize template configuration.")
            raise typer.Exit(1)

        console.print(f"[cyan]Template directory:[/cyan] {template_dir}")

        # Step 3: Apply template - copy files from template to repository
        overrides: Dict[str, str] = {}
        if var:
            for item in var:
                if "=" not in item:
                    console.print(f"[yellow]Warning:[/yellow] Ignoring invalid var '{item}', expected key=value")
                    continue
                k, v = item.split("=", 1)
                overrides[k] = v

        # Simple file copying with variable substitution
        skip_files = template_config.get("skip_files", [])
        custom_variables = template_config.get("custom_variables", {})
        custom_variables.update(overrides)  # Command line overrides

        # Get all template files (including hidden like .github/)
        # Exclude only .git directory and .chimera-lab
        template_files: List[Path] = []
        for item in template_dir.rglob("*"):
            if not item.is_file():
                continue

            rel_path = item.relative_to(template_dir)
            rel_parts = rel_path.parts

            # Skip .git directory (but NOT .github, .gitignore, etc)
            if any(part == '.git' for part in rel_parts):
                continue

            # Skip .chimera-lab in template
            if any(part == '.chimera-lab' for part in rel_parts):
                continue

            # Skip .gitmodules (repository-specific submodule configuration)
            if rel_path.name == '.gitmodules':
                continue

            # Skip files in skip_files list
            if str(rel_path) in skip_files:
                continue

            template_files.append(rel_path)

        # Categorize files: new, modified, unchanged, to_delete
        files_to_add: List[Path] = []
        files_to_update: List[Path] = []
        files_unchanged: List[Path] = []
        files_to_delete: List[Path] = []

        # Check each template file
        for rel_path in template_files:
            src_file = template_dir / rel_path
            dst_file = dest_root / rel_path

            try:
                # Read and process source content
                src_content = src_file.read_text(encoding='utf-8')
                for var_name, var_value in custom_variables.items():
                    src_content = src_content.replace(f"{{{{{var_name}}}}}", var_value)

                if not dst_file.exists():
                    files_to_add.append(rel_path)
                else:
                    try:
                        existing_content = dst_file.read_text(encoding='utf-8')
                        if existing_content != src_content:
                            files_to_update.append(rel_path)
                        else:
                            files_unchanged.append(rel_path)
                    except:
                        files_to_update.append(rel_path)
            except:
                # Binary file or encoding issue - compare bytes
                try:
                    if not dst_file.exists():
                        files_to_add.append(rel_path)
                    elif src_file.read_bytes() != dst_file.read_bytes():
                        files_to_update.append(rel_path)
                    else:
                        files_unchanged.append(rel_path)
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Could not compare {rel_path}: {e}")

        # Find files to delete (exist in repo but not in template)
        if delete:
            # Files that should never be deleted (built-in + config + CLI)
            builtin_never_delete = {'.gitmodules', '.gitconfig', '.git'}

            # Directories that are template-managed (only delete from these)
            template_dirs = set()
            for rel_path in template_files:
                template_dirs.add(rel_path.parent)

            # Collect files in template-managed directories that don't exist in template
            seen_dirs = set()
            for rel_path in template_files:
                parent_dir = dest_root / rel_path.parent
                dir_key = str(rel_path.parent)

                if dir_key in seen_dirs or not parent_dir.exists():
                    continue
                seen_dirs.add(dir_key)

                for repo_file in parent_dir.iterdir():
                    if not repo_file.is_file():
                        continue

                    # Skip built-in never-delete files
                    if repo_file.name in builtin_never_delete:
                        continue

                    repo_rel = repo_file.relative_to(dest_root)
                    repo_rel_str = str(repo_rel)

                    # Skip if file exists in template
                    if (template_dir / repo_rel).exists():
                        continue

                    # Skip files in never_delete_set (from config + CLI)
                    if _match_delete_pattern(repo_rel_str, never_delete_set):
                        continue

                    # Skip hidden files that aren't template-managed
                    if repo_file.name.startswith('.') and not any(
                        str(tf).startswith(str(repo_rel.parent) + '/.')
                        for tf in template_files
                    ):
                        continue

                    files_to_delete.append(repo_rel)

        # Show preview
        console.print(f"\n[bold]Changes to apply:[/bold]")
        console.print(f"  [green]+ Add:[/green] {len(files_to_add)} file(s)")
        console.print(f"  [cyan]~ Update:[/cyan] {len(files_to_update)} file(s)")
        console.print(f"  [red]- Delete:[/red] {len(files_to_delete)} file(s)")
        console.print(f"  [dim]= Unchanged:[/dim] {len(files_unchanged)} file(s)")

        # Show details
        if files_to_add:
            console.print(f"\n[green]Files to add:[/green]")
            for f in files_to_add[:10]:
                console.print(f"  + {f}")
            if len(files_to_add) > 10:
                console.print(f"  ... and {len(files_to_add) - 10} more")

        if files_to_update:
            console.print(f"\n[cyan]Files to update:[/cyan]")
            for f in files_to_update[:10]:
                console.print(f"  ~ {f}")
            if len(files_to_update) > 10:
                console.print(f"  ... and {len(files_to_update) - 10} more")

        if files_to_delete:
            console.print(f"\n[red]Files to delete:[/red]")
            for f in files_to_delete[:10]:
                console.print(f"  - {f}")
            if len(files_to_delete) > 10:
                console.print(f"  ... and {len(files_to_delete) - 10} more")

        # Check if there are changes to apply
        total_changes = len(files_to_add) + len(files_to_update) + len(files_to_delete)
        if total_changes == 0:
            console.print(f"\n[bold green]:check_mark: Template is already up to date[/bold green]")
            return

        # Confirm unless --yes or --dry-run
        if dry_run:
            console.print(f"\n[yellow]:information: Dry run - no changes applied[/yellow]")
            return

        if not yes:
            console.print(f"\n[yellow]Proceed with {total_changes} change(s)?[/yellow]")
            confirm = typer.confirm("Apply changes?", default=True)
            if not confirm:
                console.print("[dim]Cancelled[/dim]")
                raise typer.Exit(0)

        # Apply changes
        errors = 0

        # Add and update files
        for rel_path in files_to_add + files_to_update:
            src_file = template_dir / rel_path
            dst_file = dest_root / rel_path

            try:
                # Create parent directory if needed
                dst_file.parent.mkdir(parents=True, exist_ok=True)

                # Try text with variable substitution first
                try:
                    src_content = src_file.read_text(encoding='utf-8')
                    for var_name, var_value in custom_variables.items():
                        src_content = src_content.replace(f"{{{{{var_name}}}}}", var_value)
                    dst_file.write_text(src_content, encoding='utf-8')
                except UnicodeDecodeError:
                    # Binary file - copy directly
                    dst_file.write_bytes(src_file.read_bytes())

            except Exception as e:
                errors += 1
                console.print(f"[red]ERROR[/red] {rel_path}: {e}")

        # Delete files with interactive mode support
        deleted_count = 0
        skipped_count = 0
        auto_deleted_count = 0
        
        for rel_path in files_to_delete:
            rel_path_str = str(rel_path)
            dst_file = dest_root / rel_path
            
            # Check if this file is in always_delete (auto-delete, no prompt)
            force_delete = _match_delete_pattern(rel_path_str, always_delete_set)
            
            if force_delete:
                # Auto-delete: matched --delete-path or always_delete config
                try:
                    if dst_file.exists():
                        dst_file.unlink()
                        console.print(f"[red]Deleted (auto):[/red] {rel_path}")
                        auto_deleted_count += 1
                except Exception as e:
                    errors += 1
                    console.print(f"[red]ERROR deleting[/red] {rel_path}: {e}")
                continue
            
            # Interactive mode: ask for each file (only for files not handled by options)
            if use_interactive_delete and not yes:
                console.print(f"\n[yellow]Delete:[/yellow] {rel_path}")
                confirm = typer.confirm("Delete this file?", default=False)
                if not confirm:
                    console.print(f"[dim]Skipped:[/dim] {rel_path}")
                    skipped_count += 1
                    continue
            
            try:
                if dst_file.exists():
                    dst_file.unlink()
                    console.print(f"[red]Deleted:[/red] {rel_path}")
                    deleted_count += 1
            except Exception as e:
                errors += 1
                console.print(f"[red]ERROR deleting[/red] {rel_path}: {e}")

        # Summarize results
        console.print(f"\n[bold]Applied:[/bold]")
        console.print(f"  [green]+ Added:[/green] {len(files_to_add)} file(s)")
        console.print(f"  [cyan]~ Updated:[/cyan] {len(files_to_update)} file(s)")
        total_deleted = deleted_count + auto_deleted_count
        console.print(f"  [red]- Deleted:[/red] {total_deleted} file(s)")
        if auto_deleted_count > 0:
            console.print(f"    [dim](auto: {auto_deleted_count})[/dim]")
        if skipped_count > 0:
            console.print(f"  [dim]= Skipped deletes:[/dim] {skipped_count} file(s)")

        if errors:
            console.print(f"[bold red]Errors:[/bold red] {errors}")
            raise typer.Exit(1)

        console.print("[bold green]:check_mark: Template applied successfully[/bold green]")

        # Update meta.json with remote_template
        try:
            meta = load_repo_metadata(dest_root)
            updated = False

            # Check current template value
            current_template = meta.get("repo", {}).get("template")

            # Ensure template field is set
            if current_template != template_name:
                if "repo" not in meta:
                    meta["repo"] = {}
                meta["repo"]["template"] = template_name
                updated = True

            # Add or update remote_template if missing
            if not meta.get("remote_template") and template_name and ".template" in template_name:
                remote_template_url = f"https://github.com/chimera-lab/{template_name}"
                meta["remote_template"] = remote_template_url
                updated = True
                console.print(f"[green]:check_mark:[/green] Updated remote_template: {remote_template_url}")

            if updated:
                save_repo_metadata(dest_root, meta)

        except Exception as meta_error:
            console.print(f"[yellow]:warning: Failed to update meta.json:[/yellow] {meta_error}")

        # Run validation after applying template
        console.print("\n[bold cyan]:mag: Running Post-Update Validation[/bold cyan]")

        try:
            # Find template directory again (might have been updated)
            template_dir = _find_template_dir(template_name, dest_root)

            # Collect template files (same logic as validate command)
            template_files = _collect_template_docs(template_dir, include_github=True, repo_path=dest_root)

            if template_files:
                # Compare files (same logic as validate command)
                missing: List[Path] = []
                modified: List[Path] = []
                present: List[Path] = []

                for rel_path in template_files:
                    repo_file = dest_root / rel_path
                    template_file = template_dir / rel_path

                    if not repo_file.exists():
                        missing.append(rel_path)
                    elif repo_file.read_bytes() != template_file.read_bytes():
                        modified.append(rel_path)
                    else:
                        present.append(rel_path)

                # Display validation summary
                console.print(f"\n[bold]Validation Summary:[/bold]")
                console.print(f"  Missing files: {len(missing)}")
                console.print(f"  Modified files: {len(modified)}")
                console.print(f"  Synchronized files: {len(present)}")
                console.print(f"  Total files: {len(template_files)}")

                if missing:
                    console.print(f"\n[yellow]:warning: Missing Files ({len(missing)}):[/yellow]")
                    for file_path in missing[:5]:  # Show first 5
                        console.print(f"  - {file_path}")
                    if len(missing) > 5:
                        console.print(f"  ... and {len(missing) - 5} more")

                if modified:
                    console.print(f"\n[cyan]:information: Modified Files ({len(modified)}):[/cyan]")
                    for file_path in modified[:3]:  # Show first 3
                        console.print(f"  ~ {file_path}")
                    if len(modified) > 3:
                        console.print(f"  ... and {len(modified) - 3} more")

                if missing or modified:
                    console.print(f"\n[dim]Tip: Run 'cmr repo template validate' for detailed comparison[/dim]")
                    console.print(f"[dim]Tip: Run 'cmr repo template reset --overwrite' to sync all files[/dim]")
                else:
                    console.print(f"\n[bold green]:sparkles: All template files are synchronized![/bold green]")
            else:
                console.print(f"\n[dim]No template files found for validation[/dim]")

        except Exception as validation_error:
            console.print(f"\n[yellow]:warning: Validation failed:[/yellow] {validation_error}")
            console.print("[dim]Template was applied successfully, but post-validation encountered an error[/dim]")
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@template_app.command()
def validate(
    list_new_files: bool = typer.Option(
        False, "--list-new-files", help="List files in repository that don't exist in template"
    ),
    list_new_files_pattern: Optional[str] = typer.Option(
        None, "--list-new-files-pattern", help="Filter new files by glob pattern (e.g., '*.md', 'docs/**')"
    ),
) -> None:
    """Validate repository files against template.

    Compares files in the current repository with the template to identify:
    - Missing files that should exist
    - Modified files that differ from template
    - Extra files not in template (with --list-new-files)

    Examples:
        cmr repo template validate
        cmr repo template validate --list-new-files
        cmr repo template validate --list-new-files --list-new-files-pattern "*.md"
        cmr repo template validate --list-new-files --list-new-files-pattern "docs/**"
    """
    try:
        repo_path = Path.cwd()

        # Check if repository has template
        has_template, template_name = _has_template(repo_path)
        if not has_template:
            console.print("[yellow]This repository does not have a template configured[/yellow]")
            console.print("[dim]Use 'cmr repo template install <name>' to add a template first[/dim]")
            console.print("[dim]Nothing to validate[/dim]")
            raise typer.Exit(0)

        # Find template directory
        template_dir = _find_template_dir(template_name, repo_path)

        # Get remote template URL if available
        remote_template_url = _get_remote_template_url(repo_path)

        # Display template information
        console.print(f"\n📋 [bold]Template Validation[/bold]")
        console.print(f"  Local template: [cyan]{template_name}[/cyan]")
        if remote_template_url:
            console.print(f"  Remote template: [blue]{remote_template_url}[/blue]")
        else:
            console.print(f"  Remote template: [dim]Not specified[/dim]")
        console.print(f"  Location: [dim]{_relpath(template_dir)}[/dim]\n")

        # Collect template files
        template_files = _collect_template_docs(template_dir, include_github=True, repo_path=repo_path)

        if not template_files:
            console.print(f"[yellow]No template files found in {template_name}[/yellow]")
            return

        # Compare files
        missing: List[Path] = []
        modified: List[Path] = []
        present: List[Path] = []

        for rel_path in template_files:
            repo_file = repo_path / rel_path
            template_file = template_dir / rel_path

            if not repo_file.exists():
                missing.append(rel_path)
            elif repo_file.read_bytes() != template_file.read_bytes():
                modified.append(rel_path)
            else:
                present.append(rel_path)

        # Find new files (in repo but not in template)
        new_files: List[Path] = []
        if list_new_files or list_new_files_pattern:
            import fnmatch
            template_files_set = set(str(f) for f in template_files)
            
            # Collect repo files with same filtering as template
            for item in repo_path.rglob("*"):
                if not item.is_file():
                    continue
                
                rel_path = item.relative_to(repo_path)
                rel_parts = rel_path.parts
                
                # Skip .git directory
                if any(part == '.git' for part in rel_parts):
                    continue
                
                # Skip .chimera-lab directory
                if any(part == '.chimera-lab' for part in rel_parts):
                    continue
                
                # Skip __pycache__ and other common excludes
                if any(part in ('__pycache__', '.pytest_cache', 'node_modules', '.venv', 'venv') for part in rel_parts):
                    continue
                
                # Skip if file exists in template
                if str(rel_path) in template_files_set:
                    continue
                
                # Apply pattern filter if specified
                if list_new_files_pattern:
                    if not fnmatch.fnmatch(str(rel_path), list_new_files_pattern):
                        continue
                
                new_files.append(rel_path)
            
            new_files.sort()

        # Display results
        console.print(f"[bold]Validation Results:[/bold]\n")

        if missing:
            console.print(f"[bold red]Missing Files ({len(missing)}):[/bold red]")
            for f in missing:
                console.print(f"  [red]✗[/red] {f}")

        if modified:
            console.print(f"\n[bold yellow]Modified Files ({len(modified)}):[/bold yellow]")
            for f in modified:
                console.print(f"  [yellow]~[/yellow] {f}")

        if present:
            console.print(f"\n[bold green]Synchronized Files ({len(present)}):[/bold green]")
            for f in present[:5]:  # Show first 5
                console.print(f"  [green]✓[/green] {f}")
            if len(present) > 5:
                console.print(f"  [dim]... and {len(present) - 5} more[/dim]")

        if list_new_files or list_new_files_pattern:
            if new_files:
                pattern_note = f" matching '{list_new_files_pattern}'" if list_new_files_pattern else ""
                console.print(f"\n[bold cyan]New Files ({len(new_files)}){pattern_note}:[/bold cyan]")
                for f in new_files:
                    console.print(f"  [cyan]+[/cyan] {f}")
            else:
                pattern_note = f" matching '{list_new_files_pattern}'" if list_new_files_pattern else ""
                console.print(f"\n[dim]No new files found{pattern_note}[/dim]")

        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Missing: {len(missing)}")
        console.print(f"  Modified: {len(modified)}")
        console.print(f"  Synchronized: {len(present)}")
        if list_new_files or list_new_files_pattern:
            console.print(f"  New (not in template): {len(new_files)}")
        console.print(f"  Total template files: {len(template_files)}")

        if missing or modified:
            console.print(f"\n[yellow]Tip:[/yellow] Run 'cmr repo template reset --overwrite' to sync all files")
            raise typer.Exit(1)
        else:
            console.print(f"\n[bold green]✅ All files synchronized with template[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


repo = Repo(
    name="repo",
    invoke_without_command=True,
    no_args_is_help=True,
)

# Add template subgroup to repo
repo.add_typer(template_app, name="template")
