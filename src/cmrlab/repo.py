from pathlib import Path
from json import loads, dumps
from typing import Any, List, Optional, Dict, Set
from typing_extensions import Annotated
from typer import Typer, Argument, Option
import questionary
import subprocess
import re
from cmrlab.walker import Walker
from cmrlab.template import TemplateSystem
from cmrlab.utils import (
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
from .types.issues import IssueCollection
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


def save_template_reference(repo_path: Path, template_name: str) -> None:
    """Save template reference to .chimera-lab/.template file."""
    chimera_lab_dir = ensure_chimera_lab_dir(repo_path)
    template_file = chimera_lab_dir / ".template"
    template_file.write_text(template_name)
    console.print(f"[dim]Saved template reference:[/dim] .chimera-lab/.template")


def load_template_reference(repo_path: Path) -> Optional[str]:
    """Load template reference from .chimera-lab/.template file."""
    chimera_lab_dir = get_chimera_lab_dir(repo_path)
    if not chimera_lab_dir:
        return None
    
    template_file = chimera_lab_dir / ".template"
    if template_file.exists():
        return template_file.read_text().strip()
    return None


def get_markdown_files(directory: Path) -> Set[Path]:
    """Get all .md files in directory and subdirectories."""
    md_files = set()
    for item in directory.rglob("*.md"):
        if ".git" not in str(item):
            md_files.add(item.relative_to(directory))
    return md_files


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
        def init(
            name: str = Argument(..., help="Repository name (e.g., new-feature.topic)"),
            template: Optional[str] = Argument(None, help="Template to use (auto-detected from suffix if not provided)")
        ) -> None: #type: ignore[reportUnusedFunction]
            """Initialize a new repository from template.
            
            Examples:
                cmr repo init blockchain.overview
                cmr repo init my-tool.app
                cmr repo init website.project project.template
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
            
            # Get organization path
            org_path = require_org_path()
            
            # Create repository directory
            repo_path = Path(org_path) / name
            if repo_path.exists():
                print_error(f"Repository {name} already exists")
                raise SystemExit(1)
            
            console.print(f"\n[bold]Creating repository:[/bold] {name}")
            console.print(f"[bold]Template:[/bold] {template}")
            console.print(f"[bold]Location:[/bold] {repo_path}\n")
            
            # Create directory
            repo_path.mkdir(parents=True, exist_ok=True)
            console.print(f"[green]✓[/green] Created directory")
            
            # Create .chimera-lab structure
            create_chimera_lab_structure(repo_path, name, template)
            
            # Apply template (if exists)
            template_dir = Path(org_path) / "template.topic" / template
            if template_dir.exists():
                console.print(f"\n[cyan]Applying template files...[/cyan]")
                
                # Copy basic files from template
                for item in [".gitignore", "LICENSE", "README.md"]:
                    src = template_dir / item
                    if src.exists():
                        dst = repo_path / item
                        dst.write_text(src.read_text())
                        console.print(f"[green]✓[/green] Created {item}")
                
                # Create .github directory
                github_dir = repo_path / ".github"
                github_dir.mkdir(exist_ok=True)
                
                template_github = template_dir / ".github"
                if template_github.exists():
                    for item in template_github.iterdir():
                        if item.is_file():
                            dst = github_dir / item.name
                            dst.write_text(item.read_text())
                            console.print(f"[green]✓[/green] Created .github/{item.name}")
                
                # Create docs directory
                docs_dir = repo_path / "docs"
                docs_dir.mkdir(exist_ok=True)
                console.print(f"[green]✓[/green] Created docs/")
            else:
                console.print(f"\n[yellow]Warning:[/yellow] Template {template} not found, created basic structure only")
            
            console.print(f"\n[bold green]Success![/bold green] Repository {name} initialized")
            console.print(f"\nNext steps:")
            console.print(f"  1. cd {repo_path}")
            console.print(f"  2. git init")
            console.print(f"  3. git add .")
            console.print(f"  4. git commit -m 'chore: initialize {name}'")

        @self.command()
        def create(
            name: str = Argument(..., help="Repository name (e.g., new-feature.topic)"),
            template: Optional[str] = Argument(None, help="Template to use")
        ) -> None: #type: ignore[reportUnusedFunction]
            """Alias for 'init' - creates a new repository from template."""
            # Call init with same parameters
            init(name, template)

        @self.command()
        def setup(
            path: Optional[Path] = Argument(None, help="Repository path (default: current directory)"),
            template: Optional[str] = Option(None, "--template", "-t", help="Template to apply (auto-detected if not provided)"),
            validate: bool = Option(True, "--validate/--no-validate", help="Validate markdown structure and headers"),
        ) -> None: #type: ignore[reportUnusedFunction]
            """Setup/repair repository structure ensuring all required files exist.
            
            This command dynamically:
            - Detects template from git/GitHub metadata or .chimera-lab/.template
            - Saves template reference to .chimera-lab/.template
            - Validates repository markdown structure against template
            - Validates markdown headers match template expectations
            - Reports missing files and invalid headers
            
            Use this to:
            - Discover and document repository template
            - Validate repository follows template structure
            - Check markdown files have correct headers
            - Ensure repository compliance with template
            
            Examples:
                cmr repo setup                          # Auto-detect and validate
                cmr repo setup --template topic.template  # Use specific template
                cmr repo setup --no-validate            # Skip validation
                cmr repo setup /path/to/repo           # Setup specific repository
            """
            # Determine repository path
            if path is None:
                repo_path_str = require_repo_path()
                repo_path = Path(repo_path_str)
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
            
            console.print(f"[bold]Template:[/bold] {template}\n")
            
            # 2. Save template reference
            ensure_chimera_lab_dir(repo_path)
            save_template_reference(repo_path, template)
            
            # 3. Find template directory
            org_path = require_org_path()
            template_dir = Path(org_path) / "template.topic" / template
            
            if not template_dir.exists():
                print_error(f"Template {template} not found in {template_dir}")
                console.print("[yellow]Template reference saved but cannot validate structure[/yellow]")
                raise SystemExit(1)
            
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
        def issues() -> None : # pyright: ignore[reportUnusedFunction]
            """Creates issues based on repository ./.chimera-lab/issues.json"""
            repo_path_str = require_repo_path()
            repo_path = Path(repo_path_str)
            
            issues_path = get_chimera_lab_file(repo_path, "issues.json")
            if issues_path.is_file():
                issues_data = load_json_file(issues_path)
                issues: IssueCollection = IssueCollection(items=issues_data)
                print(type(issues))
            else:
                print_error(".chimera-lab/issues.json missing from repository")
                exit(1)

        @self.command()
        def milestones() -> None : # pyright: ignore[reportUnusedFunction]
            """Creates milestones based on repository milestones (${CURRENT_REPO_PATH}.chimera-lab/milestones.json) or organization milestones (${ORG_PATH}.chimera-lab/milestones.json)"""
            print("milestones")

        @self.command()
        def labels(type: Annotated[List[str], Argument()]) -> None : # pyright: ignore[reportUnusedFunction]
            """Creates issues based on repository ./.chimera-lab/issues.json"""
            print("labels")
            print(type)

repo = Repo(
    name="repo",
    invoke_without_command=True,
    no_args_is_help=True,
)
