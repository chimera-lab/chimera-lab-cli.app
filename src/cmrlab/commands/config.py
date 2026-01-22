"""Configuration management commands.

Commands for managing organization and repository configurations:
- cmr config org init/show/edit/validate
- cmr config repo init/show/edit/validate

Configurations are stored in:
- Organization: {org_root}/.chimera-lab/settings.json
- Repository: {repo}/.chimera-lab/settings.json (config section)
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Optional

import typer
from rich.table import Table


from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.config import (
    AgentsDefaults,
    DocsDefaults,
    EffectiveConfig,
    IssuesDefaults,
    KnowledgeDefaults,
    LabelsDefaults,
    MilestonesDefaults,
    OrgConfig,
    OrgDefaults,
    PromptsDefaults,
    RepoConfig,
    RepoInitDefaults,
    get_org_config_path,
    get_repo_config_path,
)
from cmrlab.utils.console import console

app = typer.Typer(help="Manage organization and repository configurations")

# Sub-command groups
org_app = typer.Typer(help="Manage organization configuration")
repo_app = typer.Typer(help="Manage repository configuration")
github_app = typer.Typer(help="Manage GitHub authentication and backend status")
headers_app = typer.Typer(help="Manage header validation configuration")

app.add_typer(org_app, name="org")
app.add_typer(repo_app, name="repo")
app.add_typer(github_app, name="github")
app.add_typer(headers_app, name="headers")


# ============================================================================
# Helper Functions
# ============================================================================


def find_org_root() -> Optional[Path]:
    """Find organization root by looking for .chimera-lab/ directory.
    
    Searches upward from current directory.
    
    Returns:
        Organization root path or None if not found
    """
    current = Path.cwd()
    
    # Check current directory and parents
    for parent in [current] + list(current.parents):
        chimera_lab_dir = parent / ".chimera-lab"
        if chimera_lab_dir.exists() and chimera_lab_dir.is_dir():
            # Check if it has config directory (org level)
            config_dir = chimera_lab_dir / "config"
            try:
                if config_dir.exists():
                    return parent
            except PermissionError:
                # Directory exists but we can't read it - still an org
                return parent
    
    return None


def load_org_config(org_root: Path, silent: bool = False) -> Optional[OrgConfig]:
    """Load organization configuration.
    
    Args:
        org_root: Organization root path
        silent: If True, suppress error messages (default: False)
        
    Returns:
        OrgConfig instance or None if not found/invalid
    """
    config_path = get_org_config_path(org_root)
    
    if not config_path.exists():
        return None
    
    try:
        data = json.loads(config_path.read_text())
        return OrgConfig.model_validate(data)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        # For service functions, we return None instead of raising
        if not silent:
            console.print(f"[bold red]Error loading org config:[/bold red] {e}")
        return None
    except Exception as e:
        if not silent:
            console.print(f"[bold red]Error validating org config:[/bold red] {e}")
        return None


def save_org_config(org_root: Path, config: OrgConfig) -> bool:
    """Save organization configuration.
    
    Args:
        org_root: Organization root path
        config: OrgConfig instance
        
    Returns:
        True if successful, False otherwise
    """
    config_path = get_org_config_path(org_root)
    
    try:
        # Create directory if needed
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Touch to update timestamp
        config.touch()
        
        # Save JSON
        data = config.model_dump(mode="json", exclude_none=True)
        config_path.write_text(json.dumps(data, indent=2))
        
        return True
    except Exception as e:
        console.print(f"[bold red]Error saving org config:[/bold red] {e}")
        return False


def load_repo_config(repo_root: Path) -> Optional[RepoConfig]:
    """Load repository configuration.
    
    Args:
        repo_root: Repository root path
        
    Returns:
        RepoConfig instance or None if not found
    """
    config_path = get_repo_config_path(repo_root)
    
    if not config_path.exists():
        return None
    
    try:
        data = json.loads(config_path.read_text())
        return RepoConfig.model_validate(data)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        console.print(f"[bold red]Error loading repo config:[/bold red] {e}")
        return None
    except Exception as e:
        console.print(f"[bold red]Error validating repo config:[/bold red] {e}")
        return None


def save_repo_config(repo_root: Path, config: RepoConfig) -> bool:
    """Save repository configuration.
    
    Args:
        repo_root: Repository root path
        config: RepoConfig instance
        
    Returns:
        True if successful, False otherwise
    """
    config_path = get_repo_config_path(repo_root)
    
    try:
        # Create directory if needed
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Touch to update timestamp
        config.touch()
        
        # Save JSON
        data = config.model_dump(mode="json", exclude_none=True)
        config_path.write_text(json.dumps(data, indent=2))
        
        return True
    except Exception as e:
        console.print(f"[bold red]Error saving repo config:[/bold red] {e}")
        return False


def open_in_editor(file_path: Path) -> bool:
    """Open file in user's preferred editor.
    
    Uses $EDITOR environment variable, falls back to common editors.
    
    Args:
        file_path: Path to file to edit
        
    Returns:
        True if successful, False otherwise
    """
    editor = os.environ.get("EDITOR")
    
    if not editor:
        # Try common editors
        for cmd in ["nano", "vim", "vi", "emacs", "code", "gedit"]:
            try:
                result = subprocess.run(
                    ["which", cmd],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    editor = cmd
                    break
            except Exception:
                continue
    
    if not editor:
        console.print(
            "[bold yellow]Warning:[/bold yellow] No editor found. "
            "Set $EDITOR environment variable."
        )
        return False
    
    try:
        subprocess.run([editor, str(file_path)], check=True)
        return True
    except Exception as e:
        console.print(f"[bold red]Error opening editor:[/bold red] {e}")
        return False


# ============================================================================
# Organization Config Commands
# ============================================================================


@org_app.command("init")
def org_init(
    org_name: str = typer.Option(..., "--name", help="Organization name"),
    github_org: str = typer.Option(..., "--github", help="GitHub organization"),
    slogan: Optional[str] = typer.Option(None, "--slogan", help="Organization slogan"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing config"),
):
    """Initialize organization configuration.
    
    Creates .chimera-lab/settings.json with organization defaults and settings.
    
    Example:
        cmr config org init --name "Chimera Lab" --github chimera-lab
    """
    org_root = find_org_root()
    
    if not org_root:
        # Create in current directory
        org_root = Path.cwd()
        console.print(
            f"[yellow]Creating new organization in:[/yellow] {org_root}"
        )
    
    config_path = get_org_config_path(org_root)
    
    # Check if config exists (handle permission errors)
    config_exists = False
    try:
        config_exists = config_path.exists()
    except PermissionError:
        console.print(f"[bold red]Error:[/bold red] Permission denied accessing {config_path}")
        raise typer.Exit(1)
    
    if config_exists and not force:
        console.print(
            f"[bold red]Error:[/bold red] Configuration already exists at {config_path}\n"
            f"Use --force to overwrite."
        )
        raise typer.Exit(1)
    
    # Create config with defaults
    config = OrgConfig(
        org_name=org_name,
        github_org=github_org,
        slogan=slogan,
        defaults=OrgDefaults(
            issues=IssuesDefaults(),
            milestones=MilestonesDefaults(),
            labels=LabelsDefaults(),
            docs=DocsDefaults(),
            agents=AgentsDefaults(),
            prompts=PromptsDefaults(),
            knowledge=KnowledgeDefaults(),
            repo_init=RepoInitDefaults(),
        )
    )
    
    if save_org_config(org_root, config):
        # Create config directory for organization-level configs
        config_dir = org_root / ".chimera-lab" / "config"
        config_dir.mkdir(exist_ok=True)
        
        console.print(
            f"[bold green]Success:[/bold green] Organization config created at {config_path}"
        )
    else:
        raise typer.Exit(1)


@org_app.command("show")
def org_show(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show organization configuration.
    
    Displays current organization configuration with all defaults.
    
    Example:
        cmr config org show
        cmr config org show --json
    """
    org_root = find_org_root()
    
    if not org_root:
        console.print(
            "[bold red]Error:[/bold red] Not in an organization directory.\n"
            "Run 'cmr config org init' to create one."
        )
        raise typer.Exit(1)
    
    config = load_org_config(org_root)
    
    if not config:
        console.print(
            f"[bold red]Error:[/bold red] No configuration found.\n"
            f"Run 'cmr config org init' to create one."
        )
        raise typer.Exit(1)
    
    if json_output:
        # JSON output
        data = config.model_dump(mode="json", exclude_none=True)
        console.print(json.dumps(data, indent=2))
    else:
        # Rich formatted output
        console.print(f"\n[bold]Organization Configuration[/bold]")
        console.print(f"Location: {get_org_config_path(org_root)}\n")
        
        # Organization identity
        table = Table(title="Organization Identity", show_header=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="magenta")
        
        table.add_row("Name", config.org_name)
        table.add_row("GitHub", config.github_org)
        if config.slogan:
            table.add_row("Slogan", config.slogan)
        if config.contact_email:
            table.add_row("Email", config.contact_email)
        if config.contact_url:
            table.add_row("Contact URL", config.contact_url)
        table.add_row("Version", str(config.version))
        table.add_row("Updated", str(config.updated_at))
        
        console.print(table)
        console.print()
        
        # Show defaults summary
        console.print("[bold]Defaults Configured:[/bold]")
        defaults_map = {
            "Issues": config.defaults.issues is not None,
            "Milestones": config.defaults.milestones is not None,
            "Labels": config.defaults.labels is not None,
            "Docs": config.defaults.docs is not None,
            "Agents": config.defaults.agents is not None,
            "Prompts": config.defaults.prompts is not None,
            "Knowledge": config.defaults.knowledge is not None,
            "Repo Init": config.defaults.repo_init is not None,
        }
        
        for name, configured in defaults_map.items():
            icon = ":check_mark:" if configured else ":cross_mark:"
            console.print(f"  {icon} {name}")


@org_app.command("edit")
def org_edit():
    """Edit organization configuration in $EDITOR.
    
    Opens org.json in your preferred text editor.
    
    Example:
        cmr config org edit
    """
    org_root = find_org_root()
    
    if not org_root:
        console.print(
            "[bold red]Error:[/bold red] Not in an organization directory."
        )
        raise typer.Exit(1)
    
    config_path = get_org_config_path(org_root)
    
    if not config_path.exists():
        console.print(
            f"[bold red]Error:[/bold red] No configuration found.\n"
            f"Run 'cmr config org init' first."
        )
        raise typer.Exit(1)
    
    console.print(f"Opening {config_path} in editor...")
    
    if open_in_editor(config_path):
        # Validate after editing
        try:
            config = load_org_config(org_root)
            if config:
                console.print("[bold green]Success:[/bold green] Configuration updated")
            else:
                console.print(
                    "[bold yellow]Warning:[/bold yellow] Configuration may have validation errors"
                )
        except Exception as e:
            console.print(f"[bold red]Validation error:[/bold red] {e}")
    else:
        raise typer.Exit(1)


@org_app.command("validate")
def org_validate():
    """Validate organization configuration.
    
    Checks configuration for errors and displays validation results.
    
    Example:
        cmr config org validate
    """
    org_root = find_org_root()
    
    if not org_root:
        console.print(
            "[bold red]Error:[/bold red] Not in an organization directory."
        )
        raise typer.Exit(1)
    
    config_path = get_org_config_path(org_root)
    
    if not config_path.exists():
        console.print(
            f"[bold red]Error:[/bold red] No configuration found at {config_path}"
        )
        raise typer.Exit(1)
    
    console.print(f"Validating {config_path}...")
    
    try:
        data = json.loads(config_path.read_text())
        config = OrgConfig.model_validate(data)
        
        console.print("[bold green]:check_mark: Configuration is valid[/bold green]")
        console.print(f"\nOrganization: {config.org_name}")
        console.print(f"GitHub: {config.github_org}")
        console.print(f"Version: {config.version}")
        
    except json.JSONDecodeError as e:
        console.print(f"[bold red]:cross_mark: JSON syntax error:[/bold red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[bold red]:cross_mark: Validation failed:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Repository Config Commands
# ============================================================================


@repo_app.command("init")
def repo_init(
    repo_name: Optional[str] = typer.Option(None, "--name", help="Repository name (defaults to folder name)"),
    github_repo: Optional[str] = typer.Option(None, "--github", help="GitHub repository (auto-detected from gh cli)"),
    description: Optional[str] = typer.Option(None, "--description", help="Description"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing config"),
):
    """Initialize repository configuration.
    
    Creates .chimera-lab/settings.json with repository settings and overrides.
    
    Defaults:
    - repo_name: Current directory name
    - github_repo: Auto-detected from 'gh repo view --json nameWithOwner'
    
    Example:
        cmr config repo init                        # Use defaults
        cmr config repo init --name "my-repo"      # Custom name
        cmr config repo init --github owner/repo   # Custom GitHub repo
    """
    repo_root = PathResolver.find_repo_root()
    
    if not repo_root:
        console.print(
            "[bold red]Error:[/bold red] Not in a git repository.\n"
            "Initialize git first: git init"
        )
        raise typer.Exit(1)
    
    # Default repo_name to folder name
    if not repo_name:
        repo_name = repo_root.name
        console.print(f"[dim]Using default repo name:[/dim] {repo_name}")
    
    # Auto-detect GitHub repo using gh cli
    if not github_repo:
        try:
            result = subprocess.run(
                ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                github_repo = result.stdout.strip()
                console.print(f"[dim]Auto-detected GitHub repo:[/dim] {github_repo}")
            else:
                console.print(
                    "[yellow]Warning:[/yellow] Could not auto-detect GitHub repo.\n"
                    "Make sure 'gh' CLI is installed and authenticated, or use --github option."
                )
                github_repo = f"UNKNOWN/{repo_name}"
        except FileNotFoundError:
            console.print(
                "[yellow]Warning:[/yellow] 'gh' CLI not found.\n"
                "Install GitHub CLI or use --github option."
            )
            github_repo = f"UNKNOWN/{repo_name}"
    
    config_path = get_repo_config_path(repo_root)
    
    if config_path.exists() and not force:
        console.print(
            f"[bold red]Error:[/bold red] Configuration already exists at {config_path}\n"
            f"Use --force to overwrite."
        )
        raise typer.Exit(1)
    
    # Create config
    config = RepoConfig(
        repo_name=repo_name,
        github_repo=github_repo,
        description=description,
    )
    
    if save_repo_config(repo_root, config):
        console.print(
            f"[bold green]Success:[/bold green] Repository config created at {config_path}"
        )
        
        # Check for org config (suppress errors since it's just informative)
        org_root = find_org_root()
        if org_root:
            org_config = load_org_config(org_root, silent=True)
            if org_config:
                console.print(
                    f"\n[cyan]Organization:[/cyan] {org_config.org_name}"
                )
                console.print(
                    "[dim]Repository will inherit organization defaults[/dim]"
                )
    else:
        raise typer.Exit(1)


@repo_app.command("show")
def repo_show(
    effective: bool = typer.Option(
        False,
        "--effective",
        help="Show effective config (merged with org defaults)"
    ),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show repository configuration.
    
    Displays repository configuration, optionally with org defaults merged.
    
    Example:
        cmr config repo show
        cmr config repo show --effective
        cmr config repo show --json
    """
    repo_root = PathResolver.find_repo_root()
    
    if not repo_root:
        console.print(
            "[bold red]Error:[/bold red] Not in a git repository."
        )
        raise typer.Exit(1)
    
    repo_config = load_repo_config(repo_root)
    
    if not repo_config:
        console.print(
            f"[bold red]Error:[/bold red] No repository configuration found.\n"
            f"Run 'cmr config repo init' to create one."
        )
        raise typer.Exit(1)
    
    if effective:
        # Show effective config (merged with org)
        org_root = find_org_root()
        org_config = load_org_config(org_root) if org_root else None
        
        if not org_config:
            console.print(
                "[bold yellow]Warning:[/bold yellow] No org config found, "
                "showing repo config only"
            )
            config_to_show = repo_config
        else:
            config_to_show = EffectiveConfig.from_configs(org_config, repo_config)
    else:
        config_to_show = repo_config
    
    if json_output:
        # JSON output
        data = config_to_show.model_dump(mode="json", exclude_none=True)
        console.print(json.dumps(data, indent=2))
    else:
        # Rich formatted output
        title = "Effective Configuration" if effective else "Repository Configuration"
        console.print(f"\n[bold]{title}[/bold]")
        console.print(f"Location: {get_repo_config_path(repo_root)}\n")
        
        # Repository identity
        table = Table(title="Repository Identity", show_header=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="magenta")
        
        # Get repo name - handle both RepoConfig and EffectiveConfig
        if isinstance(config_to_show, EffectiveConfig):
            repo_name = config_to_show.repo.repo_name if config_to_show.repo else "Unknown"
            description = config_to_show.repo.description if config_to_show.repo else None
            template = config_to_show.repo.template if config_to_show.repo else None
            version = config_to_show.repo.version if config_to_show.repo else 1
            updated_at = config_to_show.repo.updated_at if config_to_show.repo else None
        else:
            repo_name = config_to_show.repo_name
            description = getattr(config_to_show, "description", None)
            template = getattr(config_to_show, "template", None)
            version = config_to_show.version
            updated_at = config_to_show.updated_at
        
        table.add_row("Name", repo_name)
        if description:
            table.add_row("Description", description)
        if template:
            table.add_row("Template", template)
        table.add_row("Version", str(version))
        table.add_row("Updated", str(updated_at))
        
        console.print(table)
        
        if effective and isinstance(config_to_show, EffectiveConfig):
            console.print("\n[dim]Configuration merged from org and repo[/dim]")


@repo_app.command("edit")
def repo_edit():
    """Edit repository configuration in $EDITOR.
    
    Opens repo.json in your preferred text editor.
    
    Example:
        cmr config repo edit
    """
    repo_root = PathResolver.find_repo_root()
    
    if not repo_root:
        console.print(
            "[bold red]Error:[/bold red] Not in a git repository."
        )
        raise typer.Exit(1)
    
    config_path = get_repo_config_path(repo_root)
    
    if not config_path.exists():
        console.print(
            f"[bold red]Error:[/bold red] No configuration found.\n"
            f"Run 'cmr config repo init' first."
        )
        raise typer.Exit(1)
    
    console.print(f"Opening {config_path} in editor...")
    
    if open_in_editor(config_path):
        # Validate after editing
        try:
            config = load_repo_config(repo_root)
            if config:
                console.print("[bold green]Success:[/bold green] Configuration updated")
            else:
                console.print(
                    "[bold yellow]Warning:[/bold yellow] Configuration may have validation errors"
                )
        except Exception as e:
            console.print(f"[bold red]Validation error:[/bold red] {e}")
    else:
        raise typer.Exit(1)


@repo_app.command("validate")
def repo_validate(
    check_org: bool = typer.Option(
        True,
        "--check-org/--no-check-org",
        help="Validate against org config"
    ),
):
    """Validate repository configuration.
    
    Checks configuration for errors and displays validation results.
    
    Example:
        cmr config repo validate
        cmr config repo validate --no-check-org
    """
    repo_root = PathResolver.find_repo_root()
    
    if not repo_root:
        console.print(
            "[bold red]Error:[/bold red] Not in a git repository."
        )
        raise typer.Exit(1)
    
    config_path = get_repo_config_path(repo_root)
    
    if not config_path.exists():
        console.print(
            f"[bold red]Error:[/bold red] No configuration found at {config_path}"
        )
        raise typer.Exit(1)
    
    console.print(f"Validating {config_path}...")
    
    try:
        data = json.loads(config_path.read_text())
        repo_config = RepoConfig.model_validate(data)
        
        console.print("[bold green]:check_mark: Repository config is valid[/bold green]")
        console.print(f"\nRepository: {repo_config.repo_name}")
        console.print(f"GitHub: {repo_config.github_repo}")
        console.print(f"Version: {repo_config.version}")
        
        # Check org config if requested
        if check_org:
            org_root = find_org_root()
            if org_root:
                org_config = load_org_config(org_root)
                if org_config:
                    console.print(f"\n[cyan]Organization:[/cyan] {org_config.org_name}")
                    console.print("[dim]Repository inherits org defaults[/dim]")
                    
                    # Create effective config to test merging
                    try:
                        EffectiveConfig.from_configs(org_config, repo_config)
                        console.print(
                            "[bold green]:check_mark: Merges successfully with org config[/bold green]"
                        )
                    except Exception as e:
                        console.print(
                            f"[bold yellow]:warning: Merge warning:[/bold yellow] {e}"
                        )
            else:
                console.print(
                    "\n[yellow]No org config found (standalone repository)[/yellow]"
                )
        
    except json.JSONDecodeError as e:
        console.print(f"[bold red]:cross_mark: JSON syntax error:[/bold red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[bold red]:cross_mark: Validation failed:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# GitHub Status Commands
# ============================================================================


@github_app.command("status")
def github_status(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed information"),
):
    """Show GitHub CLI and backend status.
    
    Displays:
    - gh CLI installation and authentication status
    - Current backend in use (CLI or API)
    - Environment variables configuration
    - Rate limit information (if available)
    
    Useful for:
    - Debugging authentication issues
    - Verifying gh CLI setup
    - Checking which backend will be used
    """
    import shutil
    
    console.print("\n[bold cyan]GitHub Backend Status[/bold cyan]\n")
    
    # Check gh CLI availability
    gh_path = shutil.which("gh")
    if gh_path:
        console.print(f"[green]:check_mark:[/green] gh CLI found: {gh_path}")
        
        # Check authentication
        try:
            result = subprocess.run(
                ["gh", "auth", "status"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                console.print("[green]:check_mark:[/green] gh CLI authenticated")
                
                if verbose:
                    # Show auth details
                    console.print("\n[dim]Authentication details:[/dim]")
                    for line in result.stdout.strip().split('\n'):
                        console.print(f"  {line}")
                    if result.stderr:
                        for line in result.stderr.strip().split('\n'):
                            console.print(f"  {line}")
            else:
                console.print("[red]:cross_mark:[/red] gh CLI not authenticated")
                console.print("\n[yellow]Run:[/yellow] gh auth login")
                
                if verbose and result.stderr:
                    console.print("\n[dim]Error details:[/dim]")
                    console.print(f"  {result.stderr.strip()}")
                    
        except subprocess.TimeoutExpired:
            console.print("[yellow]:warning:[/yellow] gh auth status timed out")
        except Exception as e:
            console.print(f"[yellow]:warning:[/yellow] Could not check gh auth: {e}")
    else:
        console.print("[red]:cross_mark:[/red] gh CLI not found")
        console.print("\n[yellow]Install:[/yellow] https://cli.github.com/")
    
    # Check API token
    api_token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
    if api_token:
        token_preview = api_token[:4] + "..." + api_token[-4:] if len(api_token) > 8 else "***"
        console.print(f"\n[green]:check_mark:[/green] API token found: {token_preview}")
    else:
        console.print("\n[yellow]:warning:[/yellow] CHIMERA_LAB_CLI_GITHUB_API not set")
    
    # Check backend override
    backend_override = os.getenv("CHIMERA_LAB_GITHUB_BACKEND")
    if backend_override:
        console.print(f"\n[cyan]Backend Override:[/cyan] {backend_override}")
    
    # Try to determine which backend will be used
    console.print("\n[bold]Backend Selection:[/bold]")
    
    try:
        # Try to get backend (without repo_path for detection only)
        # This will use the selection logic
        if backend_override:
            if backend_override.lower() == "cli":
                if gh_path:
                    backend_type = "CLI (forced)"
                else:
                    backend_type = "API (CLI unavailable)"
            elif backend_override.lower() == "api":
                backend_type = "API (forced)"
            else:
                backend_type = f"Unknown ({backend_override})"
        elif gh_path:
            # Check if authenticated
            try:
                result = subprocess.run(
                    ["gh", "auth", "status"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    backend_type = "CLI (auto-detected)"
                else:
                    if api_token:
                        backend_type = "API (gh not authenticated)"
                    else:
                        backend_type = "None (not configured)"
            except:
                if api_token:
                    backend_type = "API (gh check failed)"
                else:
                    backend_type = "None (not configured)"
        elif api_token:
            backend_type = "API (gh not available)"
        else:
            backend_type = "None (not configured)"
        
        console.print(f"  {backend_type}")
        
    except Exception as e:
        console.print(f"  [red]Could not determine backend:[/red] {e}")
    
    # Show rate limit if using gh CLI
    if gh_path and verbose:
        console.print("\n[bold]Rate Limit:[/bold]")
        try:
            result = subprocess.run(
                ["gh", "api", "rate_limit"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                import json
                rate_data = json.loads(result.stdout)
                core = rate_data.get("resources", {}).get("core", {})
                
                limit = core.get("limit", 0)
                remaining = core.get("remaining", 0)
                used = limit - remaining
                
                console.print(f"  Used: {used}/{limit}")
                console.print(f"  Remaining: {remaining}")
                
                if remaining < 100:
                    console.print("\n[yellow]:warning: Low rate limit remaining[/yellow]")
            else:
                console.print("  [dim]Could not fetch rate limit[/dim]")
                
        except Exception as e:
            console.print(f"  [dim]Could not check rate limit: {e}[/dim]")
    
    # Summary and recommendations
    console.print("\n[bold]Recommendations:[/bold]")
    
    if not gh_path:
        console.print("  [yellow]:bulb:[/yellow] Install gh CLI for better experience")
    elif gh_path and not subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0:
        console.print("  [yellow]:bulb:[/yellow] Run 'gh auth login' to authenticate")
    elif gh_path and subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0:
        console.print("  [green]:check_mark:[/green] All set! Using gh CLI backend")
    
    if api_token and gh_path:
        console.print("  [cyan]:information:[/cyan] API token available as fallback")
    
    console.print()  # Empty line for spacing


@repo_app.command()
def clean_settings(
    force: bool = typer.Option(False, "--force", help="Skip confirmation prompt"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be cleaned without doing it")
) -> None:
    """Clean extra/unused fields from repository settings.json.
    
    Removes unused fields from settings.json, keeping only fields used by the CLI:
    - skip_files: Files/directories to skip in operations  
    - custom_variables: Custom template variables
    - patterns: File pattern configuration
    
    Example extra fields that will be removed:
    - documentation: Unused configuration section
    - Any other undocumented fields
    """
    try:
        repo_path = PathResolver.find_repo_root()
        settings_file = repo_path / ".chimera-lab" / "settings.json"
        
        if not settings_file.exists():
            console.print("[yellow]No settings.json file found[/yellow]")
            return
        
        from cmrlab.services.settings_service import SettingsService
        
        # Check what would be cleaned
        raw_settings = SettingsService.load_settings_raw(repo_path)
        if not raw_settings:
            console.print("[yellow]Settings file is empty or invalid[/yellow]")
            return
        
        from cmrlab.types.settings import SettingsModel
        settings, extra_fields = SettingsModel.load_and_clean(raw_settings)
        
        if not extra_fields:
            console.print("[green]:check_mark:[/green] Settings file is already clean")
            return
        
        # Show what will be cleaned
        console.print(f"[bold]Found {len(extra_fields)} extra field(s):[/bold]")
        for field in extra_fields:
            console.print(f"  - {field}")
        
        if dry_run:
            console.print("\n[cyan]Dry run mode - no changes made[/cyan]")
            console.print("Run without --dry-run to apply changes")
            return
        
        # Confirm with user unless --force
        if not force:
            confirm = typer.confirm(
                "\nRemove these extra fields from settings.json?",
                default=False
            )
            if not confirm:
                console.print("Operation cancelled")
                return
        
        # Clean the file
        SettingsService._clean_settings_file(repo_path, settings)
        console.print(f"[green]:check_mark:[/green] Removed {len(extra_fields)} extra field(s)")
        console.print(f"Settings cleaned: [cyan]{settings_file}[/cyan]")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Headers Configuration Commands
# ============================================================================

@headers_app.command()
def show(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show all configuration details including defaults")
) -> None:
    """Show current header validation configuration.
    
    Displays the active header validation configuration with information about
    where each setting comes from (template, org, or repo level).
    
    Configuration cascade:
    1. Template defaults (repository.template/.chimera-lab/settings.json)
    2. Organization overrides (org/.chimera-lab/settings.json)
    3. Repository overrides (repo/.chimera-lab/settings.json)
    
    Example:
        cmr config headers show          # Show active configuration
        cmr config headers show -v       # Show with defaults and all details
    """
    try:
        from cmrlab.utils.patterns import get_header_validation_config
        from cmrlab.core.path_resolver import PathResolver
        
        # Get repository path
        repo_path = PathResolver.find_repo_root()
        
        console.print(f"\n[bold]Header Validation Configuration[/bold]")
        console.print(f"Repository: [cyan]{repo_path.name}[/cyan]\n")
        
        # Load configuration
        config = get_header_validation_config(repo_path)
        
        # Create table
        table = Table(title="Active Configuration")
        table.add_column("Setting", style="cyan", min_width=25)
        table.add_column("Value", style="yellow", min_width=15)
        table.add_column("Type", style="magenta", min_width=10)
        
        # Add rows
        table.add_row(
            "enforce_typed_headers",
            str(config.enforce_typed_headers),
            "boolean"
        )
        table.add_row(
            "require_emoji_prefix",
            str(config.require_emoji_prefix),
            "boolean"
        )
        table.add_row(
            "allow_custom_headers",
            str(config.allow_custom_headers),
            "boolean"
        )
        table.add_row(
            "custom_headers_patterns",
            str(len(config.custom_headers_patterns)) + " patterns",
            "list"
        )
        table.add_row(
            "ignored_files",
            str(len(config.ignored_files)) + " files",
            "list"
        )
        
        console.print(table)
        
        # Show detailed lists if verbose
        if verbose:
            if config.custom_headers_patterns:
                console.print("\n[bold]Custom Header Patterns:[/bold]")
                for i, pattern in enumerate(config.custom_headers_patterns, 1):
                    console.print(f"  {i}. [yellow]{pattern}[/yellow]")
            else:
                console.print("\n[dim]No custom header patterns configured[/dim]")
            
            if config.ignored_files:
                console.print("\n[bold]Ignored Files:[/bold]")
                for i, file_pattern in enumerate(config.ignored_files, 1):
                    console.print(f"  {i}. [yellow]{file_pattern}[/yellow]")
            else:
                console.print("\n[dim]No files ignored[/dim]")
            
            # Show typed headers count
            from cmrlab.core.typed_headers import TYPED_HEADERS
            console.print(f"\n[bold]Typed Headers Registry:[/bold]")
            console.print(f"  Total headers: [cyan]{len(TYPED_HEADERS)}[/cyan]")
            console.print(f"  Fixed headers: [cyan]{sum(1 for h in TYPED_HEADERS.values() if h.content_type.value == 'Fixed')}[/cyan]")
            console.print(f"  Variable headers: [cyan]{sum(1 for h in TYPED_HEADERS.values() if h.content_type.value == 'Variable')}[/cyan]")
        
        # Show configuration sources
        console.print("\n[bold]Configuration Sources:[/bold]")
        
        # Check template
        template_path = repo_path / "repository.template" / ".chimera-lab" / "settings.json"
        if template_path.exists():
            console.print("  [green]:check_mark:[/green] Template: Found")
        else:
            console.print("  [dim]:cross_mark: Template: Not found[/dim]")
        
        # Check org
        try:
            org_path = PathResolver.get_org_path()
            org_settings = org_path / ".chimera-lab" / "settings.json"
            if org_settings.exists():
                console.print("  [green]:check_mark:[/green] Organization: Found")
            else:
                console.print("  [dim]:cross_mark: Organization: Not found[/dim]")
        except:
            console.print("  [dim]:cross_mark: Organization: Not in org context[/dim]")
        
        # Check repo
        repo_settings = repo_path / ".chimera-lab" / "settings.json"
        if repo_settings.exists():
            console.print("  [green]:check_mark:[/green] Repository: Found")
        else:
            console.print("  [dim]:cross_mark: Repository: Not found[/dim]")
        
        console.print()
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
