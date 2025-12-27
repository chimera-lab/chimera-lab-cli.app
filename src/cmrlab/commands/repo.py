from pathlib import Path
from json import loads, dumps
from typing import Any, List, Optional, Dict, Set
from typing_extensions import Annotated
from typer import Typer, Argument, Option
import questionary
import subprocess
import re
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
from rich.console import Console
from rich.table import Table

console = Console()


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
            console.print(f"[green]✓[/green] Added template as submodule: .chimera-lab/.template")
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
    console.print(f"[green]✓[/green] Created {meta_path.relative_to(repo_path)}")
    
    # Create settings.json
    settings = {
        "skip_files": [],
        "custom_variables": {}
    }
    
    settings_path = get_chimera_lab_file(repo_path, "settings.json")
    save_json_file(settings_path, settings)
    console.print(f"[green]✓[/green] Created {settings_path.relative_to(repo_path)}")
    
    # Create empty issues.json
    issues = {"items": []}
    issues_path = get_chimera_lab_file(repo_path, "issues.json")
    save_json_file(issues_path, issues)
    console.print(f"[green]✓[/green] Created {issues_path.relative_to(repo_path)}")
    
    # Create empty milestones.json
    milestones = {"default": []}
    milestones_path = get_chimera_lab_file(repo_path, "milestones.json")
    save_json_file(milestones_path, milestones)
    console.print(f"[green]✓[/green] Created {milestones_path.relative_to(repo_path)}")
    
    # Create empty labels.json
    labels = {"default": []}
    labels_path = get_chimera_lab_file(repo_path, "labels.json")
    save_json_file(labels_path, labels)
    console.print(f"[green]✓[/green] Created {labels_path.relative_to(repo_path)}")


class Repo(Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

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
                
                console.print(f"[green]✓[/green] Repository created on GitHub")
                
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
                        
                        console.print(f"[green]✓[/green] Repository cloned")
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
                    console.print(f"[green]✓[/green] Initial commit created")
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
                    console.print(f"[green]✓[/green] Pushed to GitHub")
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
                        console.print(f"[green]✓[/green] Pushed to GitHub")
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
                    console.print(f"[green]✓[/green] Updated template in meta.json")
            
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
                            console.print(f"  [green]✓[/green] {missing_file}")
                        except Exception as e:
                            errors.append((missing_file, str(e)))
                            console.print(f"  [red]✗[/red] {missing_file}: {e}")
                    
                    if copied:
                        console.print(f"\n[bold green]Copied {len(copied)} file(s)[/bold green]")
                    if errors:
                        console.print(f"[bold red]Failed to copy {len(errors)} file(s)[/bold red]")
                else:
                    console.print(f"[green]✓[/green] No missing files to copy")
                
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
                    console.print(f"[green]✓[/green] All template markdown files present")
                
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
                    console.print(f"[green]✓[/green] All markdown headers match template")
                
                # 6. Summary
                console.print(f"\n[bold]Validation Summary:[/bold]")
                total_issues = len(structure_report["missing"]) + len(invalid_headers)
                
                if total_issues == 0:
                    console.print(f"[bold green]✓ Repository structure is valid![/bold green]")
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
                    table.add_row(str(rel_path), "ADD", "✓" if not dry_run else "Preview")
                elif overwrite:
                    actions.append(("update", rel_path, src, dst))
                    table.add_row(str(rel_path), "UPDATE", "✓" if not dry_run else "Preview")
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
                    table.add_row(issue.title, issue.milestone or "", labels_str, assignees_str, "✓ created")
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
                    table.add_row(ms.title, ms.due_on or "", ms.state or "open", "✓ created")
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
                    table.add_row(lbl.name, lbl.description or "", _color_hex(lbl), "✓ created/updated")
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
