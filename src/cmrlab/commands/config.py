"""Configuration management commands.

Commands for managing organization and repository configurations:
- cmr config org init/show/edit/validate
- cmr config repo init/show/edit/validate

Configurations are stored in:
- Organization: {org_root}/.chimera-lab/config/org.json
- Repository: {repo}/.chimera-lab/config/repo.json
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.exceptions import ConfigError

from cmrlab.core.helpers import find_repo_root
from cmrlab.types.config import (
    AgentsDefaults,
    DocsDefaults,
    EffectiveConfig,
    IssuesDefaults,
    KnowledgeDefaults,
    LabelsDefaults,
    MilestonesDefaults,
    OrgConfig,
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

app.add_typer(org_app, name="org")
app.add_typer(repo_app, name="repo")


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
            if config_dir.exists():
                return parent
    
    return None


def load_org_config(org_root: Path) -> Optional[OrgConfig]:
    """Load organization configuration.
    
    Args:
        org_root: Organization root path
        
    Returns:
        OrgConfig instance or None if not found
    """
    config_path = get_org_config_path(org_root)
    
    if not config_path.exists():
        return None
    
    try:
        data = json.loads(config_path.read_text())
        return OrgConfig.model_validate(data)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        # For service functions, we return None instead of raising
        console.print(f"[bold red]Error loading org config:[/bold red] {e}")
        return None
    except Exception as e:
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
    
    Creates .chimera-lab/config/org.json with organization settings and defaults.
    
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
    
    if config_path.exists() and not force:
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
        defaults=OrgConfig.OrgDefaults(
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
    repo_name: str = typer.Option(..., "--name", help="Repository name"),
    github_repo: str = typer.Option(..., "--github", help="GitHub repository"),
    description: Optional[str] = typer.Option(None, "--description", help="Description"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing config"),
):
    """Initialize repository configuration.
    
    Creates .chimera-lab/config/repo.json with repository settings and overrides.
    
    Example:
        cmr config repo init --name "chimera-lab-cli.app" --github chimera-lab/chimera-lab-cli.app
    """
    repo_root = find_repo_root()
    
    if not repo_root:
        console.print(
            "[bold red]Error:[/bold red] Not in a git repository.\n"
            "Initialize git first: git init"
        )
        raise typer.Exit(1)
    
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
        
        # Check for org config
        org_root = find_org_root()
        if org_root:
            org_config = load_org_config(org_root)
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
    repo_root = find_repo_root()
    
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
        
        table.add_row("Name", config_to_show.repo_name)
        if hasattr(config_to_show, "description") and config_to_show.description:
            table.add_row("Description", config_to_show.description)
        if hasattr(config_to_show, "template") and config_to_show.template:
            table.add_row("Template", config_to_show.template)
        table.add_row("Version", str(config_to_show.version))
        table.add_row("Updated", str(config_to_show.updated_at))
        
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
    repo_root = find_repo_root()
    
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
    repo_root = find_repo_root()
    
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
