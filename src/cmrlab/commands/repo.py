from pathlib import Path
from json import loads, dumps
from typing import Any, List, Optional, Dict, Set
from typing_extensions import Annotated
from typer import Typer, Argument, Option
import typer
import questionary
import subprocess
import re
import os
import requests
from cmrlab.core.walker import Walker
from cmrlab.commands.template import TemplateSystem
from cmrlab.core.file_filter import get_markdown_files as get_repo_markdown_files
from cmrlab.utils.console import (
    require_org_path,
    require_repo_path,
    load_json_file,
    save_json_file,
    load_repo_metadata,
    get_template_from_metadata,
    print_error,
    print_success,
    print_warning,
    select_from_list,
    get_chimera_lab_dir,
    ensure_chimera_lab_dir,
    get_chimera_lab_file,
)
from cmrlab.types.validation import LabelModel, MilestoneModel
from cmrlab.types.issues import IssueCollection, IssueModel
from cmrlab.types.state import (
    IssueState,
    IssueStateCollection,
    MilestoneState,
    MilestoneStateCollection,
    LabelState,
    LabelStateCollection,
    StateStatus,
)
from cmrlab.types.config import get_org_config_path, get_repo_config_path
from cmrlab.core.org_config import load_org_config
from rich.table import Table
from rich.syntax import Syntax
from cmrlab.utils.console import console


def detect_template_from_suffix(name: str) -> Optional[str]:
    """Detect template from repository name suffix.
    
    Uses common suffix to template mappings:
    - .topic -> topic.template
    - .project -> project.template
    - etc.
    """
    suffix_map = {
        ".topic": "topic.template",
        ".project": "project.template",
        ".app": "app.template",
        ".package": "package.template",
        ".scaffold": "scaffold.template",
        ".overview": "overview.template",
        ".diy": "diy.template",
    }
    
    for suffix, template in suffix_map.items():
        if name.endswith(suffix):
            return template
    return None


def detect_template_from_git(repo_path: Path) -> Optional[str]:
    """Detect template from GitHub repository metadata.
    
    Tries multiple methods:
    1. GitHub API via 'gh repo view' (gets templateRepository.name)
    2. Git config 'template.name'
    3. Returns None if detection fails
    """
    try:
        # Try GitHub CLI first
        result = subprocess.run(
            ["gh", "repo", "view", "--json", "templateRepository", "--jq", ".templateRepository.name"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and result.stdout.strip() and result.stdout.strip() != "null":
            template_name = result.stdout.strip()
            console.print(f"[dim]Detected template from GitHub:[/dim] {template_name}")
            return template_name
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    try:
        # Try git config
        result = subprocess.run(
            ["git", "config", "--local", "template.name"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and result.stdout.strip():
            template_name = result.stdout.strip()
            console.print(f"[dim]Detected template from git config:[/dim] {template_name}")
            return template_name
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    return None


def is_git_repository(repo_path: Path) -> bool:
    """Check if directory is a git repository."""
    git_dir = repo_path / ".git"
    return git_dir.exists()


def add_template_as_submodule(repo_path: Path, template_name: str, template_path: Path) -> bool:
    """Add template repository as git submodule in .chimera-lab/.template/
    
    Args:
        repo_path: Path to repository
        template_name: Name of template
        template_path: Path to template in organization
        
    Returns:
        True if submodule added successfully, False otherwise
    """
    if not is_git_repository(repo_path):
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
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=template_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            console.print("[yellow]Template has no git remote, skipping submodule[/yellow]")
            return False
        
        remote_url = result.stdout.strip()
        console.print(f"[dim]Template remote URL:[/dim] {remote_url}")
        
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        console.print(f"[yellow]Could not get template remote:[/yellow] {e}")
        return False
    
    try:
        # Add as git submodule using remote URL
        result = subprocess.run(
            ["git", "submodule", "add", remote_url, ".chimera-lab/.template"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            console.print(f"[green]:check_mark:[/green] Added template as submodule: .chimera-lab/.template")
            return True
        else:
            error_msg = result.stderr.strip()
            # Don't show full error if it's just already exists
            if "already exists" in error_msg.lower():
                console.print("[dim]Template submodule already exists[/dim]")
                return True
            console.print(f"[yellow]Warning:[/yellow] Could not add submodule: {error_msg}")
            return False
            
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        console.print(f"[yellow]Warning:[/yellow] Git submodule failed: {e}")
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
    if template_path and template_path.exists() and is_git_repository(repo_path):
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


def load_template_reference(repo_path: Path) -> Optional[str]:
    """Load template reference from .chimera-lab/.template.
    
    Checks for:
    1. Git submodule directory
    2. Text file with template name
    
    Returns:
        Template name or None
    """
    chimera_lab_dir = get_chimera_lab_dir(repo_path)
    if not chimera_lab_dir:
        return None
    
    template_path = chimera_lab_dir / ".template"
    
    # Check if it's a submodule directory
    if template_path.exists() and template_path.is_dir():
        # Extract name from submodule path
        # Submodule points to template.topic/<name>
        # We need to infer the name
        try:
            result = subprocess.run(
                ["git", "config", "-f", ".gitmodules", "--get", "submodule..chimera-lab/.template.path"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                # Path is like .chimera-lab/.template, we need URL
                result = subprocess.run(
                    ["git", "config", "-f", ".gitmodules", "--get", "submodule..chimera-lab/.template.url"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    url = result.stdout.strip()
                    # Extract template name from URL path
                    # URL format: git@github.com:owner/repo.git or https://github.com/owner/repo.git
                    template_name = Path(url).name
                    # Remove .git extension if present
                    if template_name.endswith('.git'):
                        template_name = template_name[:-4]
                    if template_name:
                        console.print(f"[dim]Loaded template from submodule:[/dim] {template_name}")
                        return template_name
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # Fallback: try to read from directory name or check for meta
        return None
    
    # Check if it's a text file
    if template_path.exists() and template_path.is_file():
        return template_path.read_text().strip()
    
    return None


def get_markdown_files(directory: Path) -> Set[Path]:
    """Get all .md files in directory as relative paths.
    
    Uses the file_filter module which respects .gitignore and excludes
    files outside the repository and in ignored directories.
    
    Args:
        directory: Root directory to scan
        
    Returns:
        Set of Path objects (relative to directory) for all markdown files
    """
    # Use the file_filter module which respects .gitignore
    absolute_files = get_repo_markdown_files(directory)
    # Convert to relative paths to maintain compatibility
    return {f.relative_to(directory) for f in absolute_files}


def extract_headers(file_path: Path) -> List[str]:
    """Extract all markdown headers from a file."""
    if not file_path.exists():
        return []
    
    content = file_path.read_text()
    headers = re.findall(r'^#{1,6}\s+(.+)$', content, re.MULTILINE)
    return headers


def validate_markdown_structure(repo_path: Path, template_dir: Path) -> Dict[str, Any]:
    """Validate that repository has required .md files from template.
    
    Returns validation report with:
    - missing: files that exist in template but not in repo
    - extra: files in repo but not in template
    - matching: files that exist in both
    """
    template_md = get_markdown_files(template_dir)
    repo_md = get_markdown_files(repo_path)
    
    # Exclude .chimera-lab directory
    repo_md = {f for f in repo_md if not str(f).startswith(".chimera-lab")}
    
    missing = template_md - repo_md
    extra = repo_md - template_md
    matching = template_md & repo_md
    
    return {
        "missing": sorted(missing),
        "extra": sorted(extra),
        "matching": sorted(matching),
        "template_count": len(template_md),
        "repo_count": len(repo_md)
    }


def validate_file_headers(repo_path: Path, template_dir: Path, file_rel_path: Path) -> Dict[str, Any]:
    """Validate that a file has expected headers from template.
    
    Returns validation report with:
    - template_headers: headers from template file
    - repo_headers: headers from repo file
    - missing_headers: headers in template but not in repo
    - valid: whether file has all required headers
    """
    template_file = template_dir / file_rel_path
    repo_file = repo_path / file_rel_path
    
    template_headers = extract_headers(template_file) if template_file.exists() else []
    repo_headers = extract_headers(repo_file) if repo_file.exists() else []
    
    missing = [h for h in template_headers if h not in repo_headers]
    
    return {
        "template_headers": template_headers,
        "repo_headers": repo_headers,
        "missing_headers": missing,
        "valid": len(missing) == 0
    }


def get_available_templates() -> List[str]:
    """Get list of available templates from organization repositories.
    
    Uses Walker to find all repositories that are templates.
    """
    try:
        repos = Walker.get_repos()
        templates = [
            repo.name 
            for repo in repos 
            if repo.name.endswith(".template") or repo.is_template
        ]
        
        # Fallback to template.topic directory scan if no templates found
        if not templates:
            org_path = require_org_path()
            template_dir = Path(org_path) / "template.topic"
            if template_dir.exists():
                templates = [
                    item.name 
                    for item in template_dir.iterdir() 
                    if item.is_dir() and item.name.endswith(".template")
                ]
        
        return sorted(templates) if templates else []
    except Exception:
        # Fallback to hardcoded list if Walker fails
        return [
            "app.template",
            "diy.template",
            "overview.template",
            "package.template",
            "project.template",
            "scaffold.template",
            "topic.template",
        ]


def create_chimera_lab_structure(repo_path: Path, repo_name: str, template: str) -> None:
    """Create .chimera-lab directory structure with metadata."""
    chimera_lab_dir = ensure_chimera_lab_dir(repo_path)
    
    # Create meta.json
    meta = {
        "repo": repo_name,
        "org": "chimera-lab",
        "template": template,
        "version": "1.0.0",
        "is_template": False,
        "is_planned": False
    }
    
    meta_path = get_chimera_lab_file(repo_path, "meta.json")
    save_json_file(meta_path, meta)
    console.print(f"[green]:check_mark:[/green] Created {meta_path.relative_to(repo_path)}")
    
    # Create settings.json
    settings = {
        "skip_files": [],
        "custom_variables": {}
    }
    
    settings_path = get_chimera_lab_file(repo_path, "settings.json")
    save_json_file(settings_path, settings)
    console.print(f"[green]:check_mark:[/green] Created {settings_path.relative_to(repo_path)}")
    
    # Create empty issues.json
    issues = {"items": []}
    issues_path = get_chimera_lab_file(repo_path, "issues.json")
    save_json_file(issues_path, issues)
    console.print(f"[green]:check_mark:[/green] Created {issues_path.relative_to(repo_path)}")
    
    # Create empty milestones.json
    milestones = {"default": []}
    milestones_path = get_chimera_lab_file(repo_path, "milestones.json")
    save_json_file(milestones_path, milestones)
    console.print(f"[green]:check_mark:[/green] Created {milestones_path.relative_to(repo_path)}")
    
    # Create empty labels.json
    labels = {"default": []}
    labels_path = get_chimera_lab_file(repo_path, "labels.json")
    save_json_file(labels_path, labels)
    console.print(f"[green]:check_mark:[/green] Created {labels_path.relative_to(repo_path)}")


# ============================================================================
# Helper Functions for State Management
# ============================================================================


def get_github_headers() -> Dict[str, str]:
    """Get GitHub API headers with authentication token.
    
    Returns:
        Dict with Authorization and Accept headers
        
    Raises:
        ValueError: If CHIMERA_LAB_CLI_GITHUB_API environment variable not set
    """
    token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
    if not token:
        raise ValueError(
            "CHIMERA_LAB_CLI_GITHUB_API environment variable not set. "
            "Get a token from: https://github.com/settings/tokens"
        )
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }


def find_repo_root() -> Optional[Path]:
    """Find repository root by looking for .git directory.
    
    Returns:
        Path to repository root or None if not found
    """
    current = Path.cwd()
    while current != current.parent:
        if (current / ".git").exists():
            return current
        current = current.parent
    return None


def load_issue_collection(repo_path: Path) -> IssueStateCollection:
    """Load issue collection from .chimera-lab/issues.json.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        IssueStateCollection (empty if file doesn't exist)
    """
    issues_file = repo_path / ".chimera-lab" / "issues.json"
    
    if not issues_file.exists():
        return IssueStateCollection()
    
    try:
        data = loads(issues_file.read_text())
        return IssueStateCollection.model_validate(data)
    except Exception as e:
        console.print(f"[bold red]Error loading issues.json:[/bold red] {e}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return IssueStateCollection()


def save_issue_collection(repo_path: Path, collection: IssueStateCollection) -> None:
    """Save issue collection to .chimera-lab/issues.json.
    
    Args:
        repo_path: Path to repository
        collection: IssueStateCollection to save
    """
    ensure_chimera_lab_dir(repo_path)
    issues_file = repo_path / ".chimera-lab" / "issues.json"
    
    collection.touch()
    issues_file.write_text(collection.model_dump_json(indent=2))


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
            """Initialize issues.json with state management structure.
            
            Creates .chimera-lab/issues.json with IssueStateCollection schema.
            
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
            
            # Create empty collection
            collection = IssueStateCollection()
            save_issue_collection(repo_path, collection)
            
            console.print(f"[green]:check_mark:[/green] Initialized {issues_file.relative_to(repo_path)}")
            console.print("\n[bold]Next steps:[/bold]")
            console.print("  1. Add issues: [cyan]cmr repo issues plan[/cyan]")
            console.print("  2. Create on GitHub: [cyan]cmr repo issues create[/cyan]")
            console.print("  3. Sync with GitHub: [cyan]cmr repo issues sync[/cyan]")
        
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
            
            collection = load_issue_collection(repo_path)
            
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
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode != 0:
                    print_error("Could not determine repository from git remote")
                    raise typer.Exit(1)
                
                # Parse owner/repo from URL
                url = result.stdout.strip()
                match = re.search(r'[:/]([^/]+)/([^/.]+)', url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)
                
                owner, repo = match.groups()
                
            except Exception as e:
                print_error(f"Git error: {e}")
                raise typer.Exit(1)
            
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
            
            # Create on GitHub
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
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
                    
                    # Update issue state
                    issue.mark_created(github_id, github_updated_at)
                    created_count += 1
                    
                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {issue.title}")
                    
                except requests.RequestException as e:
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
            
            collection = load_issue_collection(repo_path)
            
            # Get repository info
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5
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
                
            except Exception as e:
                print_error(f"Git error: {e}")
                raise typer.Exit(1)
            
            # Fetch from GitHub
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                raise typer.Exit(1)
            
            api_url = f"https://api.github.com/repos/{owner}/{repo}/issues"
            params = {"state": "all", "per_page": 100}
            
            console.print("[cyan]Fetching issues from GitHub...[/cyan]")
            
            try:
                response = requests.get(api_url, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                github_issues = response.json()
            except requests.RequestException as e:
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
                    collection.issues.append(new_issue)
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
            
            collection = load_issue_collection(repo_path)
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
                    result = subprocess.run(
                        ["git", "remote", "get-url", "origin"],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=5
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
                    
                except Exception as e:
                    print_error(f"Failed to push to GitHub: {e}")
                    raise typer.Exit(1)
        
        @self.command()
        def status(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Show status of all local issues.
            
            Displays issues with their sync status, GitHub ID, and metadata.
            
            Examples:
                cmr repo issues status                  # All issues
                cmr repo issues status --conflicts      # Only conflicts
                cmr repo issues status --pending        # Only pending sync
                cmr repo issues status --json           # JSON output
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_issue_collection(repo_path)
            
            # Filter issues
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
                output = {
                    "total": len(issues_to_show),
                    "issues": [issue.model_dump() for issue in issues_to_show]
                }
                console.print(dumps(output, indent=2))
                return
            
            # Rich table output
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
                    labels_str
                )
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(issues_to_show)} issues")
            
            # Summary by status
            by_status: Dict[StateStatus, int] = {}
            for issue in collection.issues:
                by_status[issue.status] = by_status.get(issue.status, 0) + 1
            
            if len(by_status) > 1:
                console.print("\n[bold]By Status:[/bold]")
                for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                    console.print(f"  {status.value}: {count}")


# ============================================================================
# Helper Functions for Milestone State Management
# ============================================================================


def load_milestone_collection(repo_path: Path) -> MilestoneStateCollection:
    """Load milestone collection from .chimera-lab/milestones.json.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        MilestoneStateCollection (empty if file doesn't exist)
    """
    milestones_file = repo_path / ".chimera-lab" / "milestones.json"
    
    if not milestones_file.exists():
        return MilestoneStateCollection()
    
    try:
        data = loads(milestones_file.read_text())
        return MilestoneStateCollection.model_validate(data)
    except Exception as e:
        console.print(f"[bold red]Error loading milestones.json:[/bold red] {e}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return MilestoneStateCollection()


def save_milestone_collection(repo_path: Path, collection: MilestoneStateCollection) -> None:
    """Save milestone collection to .chimera-lab/milestones.json.
    
    Args:
        repo_path: Path to repository
        collection: MilestoneStateCollection to save
    """
    ensure_chimera_lab_dir(repo_path)
    milestones_file = repo_path / ".chimera-lab" / "milestones.json"
    
    collection.touch()
    milestones_file.write_text(collection.model_dump_json(indent=2))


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
            
            collection = load_milestone_collection(repo_path)
            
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
            
            collection = load_milestone_collection(repo_path)
            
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
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode != 0:
                    print_error("Could not determine repository from git remote")
                    raise typer.Exit(1)
                
                # Parse owner/repo from URL
                url = result.stdout.strip()
                match = re.search(r'[:/]([^/]+)/([^/.]+)', url)
                if not match:
                    print_error(f"Could not parse repository from URL: {url}")
                    raise typer.Exit(1)
                
                owner, repo = match.groups()
                
            except Exception as e:
                print_error(f"Git error: {e}")
                raise typer.Exit(1)
            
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
            
            # Create on GitHub
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                raise typer.Exit(1)
            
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
                    
                    # Update milestone state
                    milestone.mark_created(github_id, github_updated_at)
                    created_count += 1
                    
                    console.print(f"[green]:check_mark:[/green] Created #{github_id}: {milestone.title}")
                    
                except requests.RequestException as e:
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
            
            collection = load_milestone_collection(repo_path)
            
            # Get repository info
            try:
                result = subprocess.run(
                    ["git", "remote", "get-url", "origin"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=5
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
                
            except Exception as e:
                print_error(f"Git error: {e}")
                raise typer.Exit(1)
            
            # Fetch from GitHub
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                raise typer.Exit(1)
            
            api_url = f"https://api.github.com/repos/{owner}/{repo}/milestones"
            params = {"state": "all", "per_page": 100}
            
            console.print("[cyan]Fetching milestones from GitHub...[/cyan]")
            
            try:
                response = requests.get(api_url, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                github_milestones = response.json()
            except requests.RequestException as e:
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
                    collection.milestones.append(new_milestone)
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
            
            collection = load_milestone_collection(repo_path)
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
                
                # Push to GitHub
                try:
                    result = subprocess.run(
                        ["git", "remote", "get-url", "origin"],
                        cwd=repo_path,
                        capture_output=True,
                        text=True,
                        timeout=5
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
                    
                except Exception as e:
                    print_error(f"Failed to push to GitHub: {e}")
                    raise typer.Exit(1)
        
        @self.command()
        def status(
            conflicts: bool = Option(False, "--conflicts", help="Show only conflicts"),
            pending: bool = Option(False, "--pending", help="Show only pending sync"),
            json_output: bool = Option(False, "--json", help="Output as JSON"),
        ) -> None: # type: ignore[reportUnusedFunction]
            """Show status of all local milestones.
            
            Displays milestones with their sync status, GitHub ID, progress, and metadata.
            
            Examples:
                cmr repo milestones status                  # All milestones
                cmr repo milestones status --conflicts      # Only conflicts
                cmr repo milestones status --pending        # Only pending sync
                cmr repo milestones status --json           # JSON output
            """
            try:
                repo_path = Path(require_repo_path())
            except SystemExit:
                print_error("Not in a repository. Run from repository root.")
                raise
            
            collection = load_milestone_collection(repo_path)
            
            # Filter milestones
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
                    "milestones": [ms.model_dump() for ms in milestones_to_show]
                }
                console.print(dumps(output, indent=2))
                return
            
            # Rich table output
            table = Table(title="Milestones Status")
            table.add_column("Local ID", style="cyan")
            table.add_column("GitHub ID", style="blue")
            table.add_column("Title", style="magenta")
            table.add_column("Status", style="yellow")
            table.add_column("State", style="green")
            table.add_column("Progress", style="dim")
            table.add_column("Due Date", style="dim")
            
            for ms in milestones_to_show:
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
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(milestones_to_show)} milestones")
            
            # Summary by status
            by_status: Dict[StateStatus, int] = {}
            for ms in collection.milestones:
                by_status[ms.status] = by_status.get(ms.status, 0) + 1
            
            if len(by_status) > 1:
                console.print("\n[bold]By Status:[/bold]")
                for status, count in sorted(by_status.items(), key=lambda x: x[0].value):
                    console.print(f"  {status.value}: {count}")


# ============================================================================
# Helper Functions for Label State Management
# ============================================================================


def load_label_collection(repo_path: Path) -> LabelStateCollection:
    """Load label collection from .chimera-lab/labels.json.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        LabelStateCollection (empty if file doesn't exist)
    """
    labels_file = repo_path / ".chimera-lab" / "labels.json"
    
    if not labels_file.exists():
        return LabelStateCollection()
    
    try:
        data = loads(labels_file.read_text())
        return LabelStateCollection.model_validate(data)
    except Exception as e:
        console.print(f"[bold red]Error loading labels.json:[/bold red] {e}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return LabelStateCollection()


def save_label_collection(repo_path: Path, collection: LabelStateCollection) -> None:
    """Save label collection to .chimera-lab/labels.json.
    
    Args:
        repo_path: Path to repository
        collection: LabelStateCollection to save
    """
    ensure_chimera_lab_dir(repo_path)
    labels_file = repo_path / ".chimera-lab" / "labels.json"
    
    collection.touch()
    labels_file.write_text(collection.model_dump_json(indent=2))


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
            for label in collection.labels:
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
            planned_labels = [l for l in collection.labels if l.status == StateStatus.PLANNED]
            
            if not planned_labels:
                console.print("[yellow]No planned labels to create[/yellow]")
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
            
            # Get GitHub API headers
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                raise typer.Exit(1)
            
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
                    raise typer.Exit(1)
                owner, repo_name = match.groups()
            except subprocess.CalledProcessError as e:
                print_error(f"Failed to get git remote: {e}")
                raise typer.Exit(1)
            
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
                        except:
                            pass
            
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
            
            # Get GitHub API headers
            try:
                headers = get_github_headers()
            except ValueError as e:
                print_error(str(e))
                console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                raise typer.Exit(1)
            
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
                    raise typer.Exit(1)
                owner, repo_name = match.groups()
            except subprocess.CalledProcessError as e:
                print_error(f"Failed to get git remote: {e}")
                raise typer.Exit(1)
            
            # Fetch labels from GitHub
            try:
                url = f"https://api.github.com/repos/{owner}/{repo_name}/labels"
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                gh_labels = response.json()
            except requests.RequestException as e:
                print_error(f"Failed to fetch labels from GitHub: {e}")
                raise typer.Exit(1)
            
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
                    headers = get_github_headers()
                except ValueError as e:
                    print_error(str(e))
                    console.print("\n[yellow]Set token:[/yellow] export CHIMERA_LAB_CLI_GITHUB_API=your_token")
                    raise typer.Exit(1)
                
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
                        raise typer.Exit(1)
                    owner, repo_name = match.groups()
                except subprocess.CalledProcessError as e:
                    print_error(f"Failed to get git remote: {e}")
                    raise typer.Exit(1)
                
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
                    raise typer.Exit(1)
            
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
        ) -> None: # type: ignore[reportUnusedFunction]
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
                raise typer.Exit(0)
            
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
                raise typer.Exit(0)
            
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
                raise typer.Exit(0)
            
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
                detected = detect_template_from_suffix(name)
                if detected:
                    template = detected
                    console.print(f"[cyan]Detected template:[/cyan] {template}")
                else:
                    # Interactive template selection
                    available = get_available_templates()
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
            
            # 1. Determine template (priority order)
            if not template:
                # Check .chimera-lab/.template file
                template = load_template_reference(repo_path)
                if template:
                    console.print(f"[cyan]Loaded template from .chimera-lab/.template:[/cyan] {template}")
            
            if not template:
                # Try GitHub/git detection
                console.print("[dim]Detecting template from git/GitHub metadata...[/dim]")
                template = detect_template_from_git(repo_path)
            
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
                detected = detect_template_from_suffix(repo_name)
                if detected:
                    template = detected
                    console.print(f"[cyan]Detected template from name:[/cyan] {template}")
            
            if not template:
                # Interactive selection as last resort
                console.print("[yellow]Could not auto-detect template.[/yellow]")
                available = get_available_templates()
                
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
                    template = select_from_list(
                        "Select template:",
                        available,
                        allow_cancel=True
                    )
                    
                    if template is None:
                        console.print("[yellow]Cancelled[/yellow]")
                        raise SystemExit(130)
            
            console.print(f"[bold]Template:[/bold] {template}\n")
            
            # 2. Create .chimera-lab structure if requested
            chimera_lab_dir = get_chimera_lab_dir(repo_path)
            meta_file = chimera_lab_dir / "meta.json"
            
            if not meta_file.exists() and create_structure:
                console.print("[cyan]Creating .chimera-lab structure...[/cyan]")
                create_chimera_lab_structure(repo_path, repo_name, template)
                console.print()
            elif meta_file.exists() and create_structure:
                console.print("[dim].chimera-lab structure already exists, updating...[/dim]")
                # Update meta.json with template if different
                meta = load_repo_metadata(repo_path)
                if meta.get("template") != template:
                    meta["template"] = template
                    save_json_file(meta_file, meta)
                    console.print(f"[green]:check_mark:[/green] Updated template in meta.json")
            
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
                
                structure_report = validate_markdown_structure(repo_path, template_dir)
                
                if structure_report["missing"]:
                    console.print(f"\n[bold red]Missing {len(structure_report['missing'])} markdown files:[/bold red]")
                    for missing_file in structure_report["missing"]:
                        console.print(f"  [red]✗[/red] {missing_file}")
                else:
                    console.print(f"[green]:check_mark:[/green] All template markdown files present")
                
                if structure_report["extra"]:
                    console.print(f"\n[bold yellow]Extra markdown files (not in template):[/bold yellow]")
                    for extra_file in structure_report["extra"]:
                        console.print(f"  [yellow]•[/yellow] {extra_file}")
                
                console.print(f"\n[dim]Template files:[/dim] {structure_report['template_count']}")
                console.print(f"[dim]Repository files:[/dim] {structure_report['repo_count']}")
                console.print(f"[dim]Matching:[/dim] {len(structure_report['matching'])}")
                
                # 5. Validate headers for matching files
                console.print(f"\n[bold cyan]Validating markdown headers...[/bold cyan]")
                
                invalid_headers = []
                for file_path in structure_report["matching"]:
                    header_report = validate_file_headers(repo_path, template_dir, file_path)
                    
                    if not header_report["valid"]:
                        invalid_headers.append((file_path, header_report))
                
                if invalid_headers:
                    console.print(f"\n[bold red]Files with missing/incorrect headers:[/bold red]")
                    for file_path, report in invalid_headers:
                        console.print(f"\n[red]✗[/red] {file_path}")
                        for missing_header in report["missing_headers"]:
                            console.print(f"    Missing: [yellow]{missing_header}[/yellow]")
                else:
                    console.print(f"[green]:check_mark:[/green] All markdown headers match template")
                
                # 6. Summary
                console.print(f"\n[bold]Validation Summary:[/bold]")
                total_issues = len(structure_report["missing"]) + len(invalid_headers)
                
                if total_issues == 0:
                    console.print(f"[bold green]:check_mark: Repository structure is valid![/bold green]")
                else:
                    console.print(f"[bold yellow]⚠ Found {total_issues} issue(s):[/bold yellow]")
                    if structure_report["missing"]:
                        console.print(f"  • {len(structure_report['missing'])} missing markdown files")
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
            meta = load_repo_metadata(repo_path)
            
            console.print(f"[bold]Repository:[/bold] {repo_path.name}")
            console.print(f"[bold]Template:[/bold] {template_name}")
            console.print(f"[bold]Mode:[/bold] {'DRY RUN' if dry_run else 'EXECUTE'}\n")
            
            # Find template
            org_path = require_org_path()
            
            template_dir = Path(org_path) / "template.topic" / template_name
            if not template_dir.exists():
                console.print(f"[red]Error:[/red] Template {template_name} not found")
                raise SystemExit(1)
            
            # Load skip_files from settings
            settings_file = get_chimera_lab_file(repo_path, "settings.json")
            skip_files = []
            if settings_file.exists():
                settings = load_json_file(settings_file)
                skip_files = settings.get("skip_files", [])
            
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
            2) <repo>/.chimera-lab/issues.json
            3) <org>/.chimera-lab/config/issues.json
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
                repo_issues = repo_path / ".chimera-lab" / "issues.json"
                if repo_issues.exists():
                    issues_path = repo_issues
                else:
                    org_path = Path(require_org_path())
                    org_config = org_path / ".chimera-lab" / "config" / "issues.json"
                    org_github = org_path / ".github" / "issues.json"
                    if org_config.exists():
                        issues_path = org_config
                    elif org_github.exists():
                        issues_path = org_github

            if not issues_path or not issues_path.exists():
                print_error("issues.json not found (looked in repo and org defaults). Use --file to provide a path.")

            def _load_issues_from_file(path: Path) -> List[IssueModel]:
                raw = load_json_file(path)
                if isinstance(raw, dict) and "items" in raw:
                    raw = raw.get("items", [])
                if not isinstance(raw, list):
                    print_error("issues.json must be an array or an object with 'items' list")

                issues_list: List[IssueModel] = []
                errors: List[str] = []
                for idx, item in enumerate(raw):
                    try:
                        issues_list.append(IssueModel.model_validate(item))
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
            2) <repo>/.chimera-lab/milestones.json
            3) <org>/.chimera-lab/config/milestones.json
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
                repo_milestones = repo_path / ".chimera-lab" / "milestones.json"
                if repo_milestones.exists():
                    milestones_path = repo_milestones
                else:
                    org_path = Path(require_org_path())
                    org_config = org_path / ".chimera-lab" / "config" / "milestones.json"
                    org_github = org_path / ".github" / "milestones.json"
                    if org_config.exists():
                        milestones_path = org_config
                    elif org_github.exists():
                        milestones_path = org_github

            if not milestones_path or not milestones_path.exists():
                print_error("milestones.json not found (looked in repo and org defaults). Use --file to provide a path.")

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
            2) <repo>/.chimera-lab/labels.json
            3) <org>/.chimera-lab/config/labels.json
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
                repo_labels = repo_path / ".chimera-lab" / "labels.json"
                if repo_labels.exists():
                    labels_path = repo_labels
                else:
                    org_path = Path(require_org_path())
                    org_config = org_path / ".chimera-lab" / "config" / "labels.json"
                    org_github = org_path / ".github" / "labels.json"
                    if org_config.exists():
                        labels_path = org_config
                    elif org_github.exists():
                        labels_path = org_github

            if not labels_path or not labels_path.exists():
                print_error("labels.json not found (looked in repo and org defaults). Use --file to provide a path.")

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

repo = Repo(
    name="repo",
    invoke_without_command=True,
    no_args_is_help=True,
)
