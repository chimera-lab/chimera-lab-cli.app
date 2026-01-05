"""Agent management commands.

Commands for managing AI agent documents:
- cmr agents list - List available and installed agents
- cmr agents show - Show agent details
- cmr agents install - Install agent from org defaults
- cmr agents update - Update installed agents
- cmr agents validate - Validate agent structure

Agents are stored in:
- Organization defaults: {org_root}/.chimera-lab/agents/
- Repository: {repo}/.github/agents/
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.helpers import find_repo_root
from cmrlab.services.knowledge_service import KnowledgeService
from cmrlab.types.agents import (
    AgentDocument,
    DocumentStatus,
    Frontmatter,
)
from cmrlab.utils.console import console
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser

app = typer.Typer(help="Manage AI agent documents")

# Initialize knowledge service for discovery
_knowledge_service = KnowledgeService()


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


def get_org_agents_dir() -> Optional[Path]:
    """Get organization agents directory.
    
    Returns:
        Path to org agents directory or None if not found
    """
    org_root = find_org_root()
    if not org_root:
        return None
    
    agents_dir = org_root / ".chimera-lab" / "agents"
    return agents_dir if agents_dir.exists() else None


def get_repo_agents_dir(create: bool = False) -> Optional[Path]:
    """Get repository agents directory.
    
    Args:
        create: Create directory if it doesn't exist
    
    Returns:
        Path to repo agents directory or None if not found
    """
    repo_root = find_repo_root()
    if not repo_root:
        return None
    
    agents_dir = repo_root / ".github" / "agents"
    
    if create and not agents_dir.exists():
        agents_dir.mkdir(parents=True, exist_ok=True)
    
    return agents_dir if agents_dir.exists() or create else None


def load_agent_document(file_path: Path) -> Optional[AgentDocument]:
    """Load agent document from file.
    
    Args:
        file_path: Path to agent markdown file
    
    Returns:
        AgentDocument instance or None if loading fails
    """
    try:
        content = file_path.read_text()
        parse_result = FrontmatterParser.extract(content)
        if not parse_result:
            console.print(f"[yellow]Warning:[/yellow] No frontmatter found in {file_path.name}")
            return None

        frontmatter = Frontmatter.model_validate(parse_result.metadata)
        agent = AgentDocument(
            frontmatter=frontmatter,
            content=parse_result.body.strip(),
            file_path=file_path,
            status=DocumentStatus.LOCAL
        )

        return agent
    except FrontmatterError as exc:
        console.print(f"[yellow]Warning:[/yellow] Invalid frontmatter in {file_path.name}: {exc}")
        return None
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Failed to load {file_path.name}: {e}")
        return None


def load_agents_from_directory(directory: Path, repo_path: Optional[Path] = None) -> Dict[str, AgentDocument]:
    """Load all agent documents from a directory using configurable patterns.
    
    Args:
        directory: Directory to search for agent files
        repo_path: Repository path for loading patterns (uses directory parent if None)
    
    Returns:
        Dictionary of agent name to AgentDocument
    """
    agents = {}
    
    if not directory.exists():
        return agents
    
    # Determine repository path for pattern loading
    if repo_path is None:
        repo_path = directory.parent
    
    patterns = get_agent_patterns(repo_path)
    
    for pattern in patterns:
        for file_path in directory.glob(pattern):
            if file_path.is_file():
                agent = load_agent_document(file_path)
                if agent:
                    agents[agent.frontmatter.name] = agent
    
    return agents


def compare_agents(org_agent: AgentDocument, repo_agent: AgentDocument) -> DocumentStatus:
    """Compare org and repo agents to determine status.
    
    Args:
        org_agent: Agent from org defaults
        repo_agent: Agent from repo
    
    Returns:
        DocumentStatus indicating relationship
    """
    # Check if versions differ
    if org_agent.frontmatter.version != repo_agent.frontmatter.version:
        # Check if repo version is older
        if org_agent.frontmatter.is_newer_than(repo_agent.frontmatter.version):
            return DocumentStatus.OUTDATED
    
    # Check if content differs (customized)
    if org_agent.content != repo_agent.content:
        return DocumentStatus.CUSTOMIZED
    
    # Same version and content
    return DocumentStatus.INSTALLED


def get_agent_status(name: str, org_agents: Dict[str, AgentDocument], 
                     repo_agents: Dict[str, AgentDocument]) -> DocumentStatus:
    """Determine status of an agent.
    
    Args:
        name: Agent name
        org_agents: Agents from org defaults
        repo_agents: Agents from repo
    
    Returns:
        DocumentStatus for the agent
    """
    in_org = name in org_agents
    in_repo = name in repo_agents
    
    if not in_repo and in_org:
        return DocumentStatus.AVAILABLE
    
    if in_repo and not in_org:
        return DocumentStatus.LOCAL
    
    if in_repo and in_org:
        return compare_agents(org_agents[name], repo_agents[name])
    
    # Should not reach here
    return DocumentStatus.AVAILABLE


# ============================================================================
# Commands
# ============================================================================


@app.command("list")
def list_agents(
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show detailed information"
    ),
    org_only: bool = typer.Option(
        False, "--org-only",
        help="Show only org defaults"
    ),
    repo_only: bool = typer.Option(
        False, "--repo-only",
        help="Show only repo agents"
    )
):
    """List available and installed agents.
    
    Shows agents from both organization defaults and repository,
    with their status (available, installed, outdated, customized, local).
    """
    try:
        # Get directories and root paths
        org_root = find_org_root()
        repo_root = find_repo_root()
        org_dir = get_org_agents_dir()
        repo_dir = get_repo_agents_dir(create=False)
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No agent directories found[/yellow]")
            console.print("\nLooking for:")
            console.print("  - {org_root}/.chimera-lab/agents/")
            console.print("  - {repo}/.github/agents/")
            raise typer.Exit(1)
        
        # Discover agents
        org_agents = _knowledge_service.discover_agents(org_dir, repo_path=org_root) if org_dir else {}
        repo_agents = _knowledge_service.discover_agents(repo_dir, repo_path=repo_root) if repo_dir else {}
        
        # Get all unique agent names
        all_names = set(org_agents.keys()) | set(repo_agents.keys())
        
        if not all_names:
            console.print("[yellow]No agents found[/yellow]")
            return
        
        # Filter by flags
        if org_only:
            all_names = set(org_agents.keys())
        elif repo_only:
            all_names = set(repo_agents.keys())
        
        # Build table
        table = Table(title="AI Agents")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Version", style="magenta")
        table.add_column("Status", style="green")
        
        if verbose:
            table.add_column("Description", style="white")
            table.add_column("Role", style="blue")
        
        # Sort names
        sorted_names = sorted(all_names)
        
        for name in sorted_names:
            # Determine which agent to show
            agent = repo_agents.get(name) or org_agents.get(name)
            status = get_agent_status(name, org_agents, repo_agents)
            
            # Format status with emoji
            status_display = {
                DocumentStatus.AVAILABLE: ":package: Available",
                DocumentStatus.INSTALLED: ":check_mark: Installed",
                DocumentStatus.OUTDATED: ":warning: Outdated",
                DocumentStatus.CUSTOMIZED: ":pencil: Customized",
                DocumentStatus.LOCAL: ":house: Local"
            }.get(status, str(status))
            
            row = [
                name,
                agent.frontmatter.version,
                status_display
            ]
            
            if verbose:
                row.append(agent.frontmatter.description[:50] + "..." 
                          if len(agent.frontmatter.description) > 50 
                          else agent.frontmatter.description)
                row.append(agent.frontmatter.role or "-")
            
            table.add_row(*row)
        
        console.print(table)
        
        # Summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Organization: {len(org_agents)} agents")
        console.print(f"  Repository: {len(repo_agents)} agents")
        console.print(f"  Total: {len(all_names)} unique agents")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def show(
    name: str = typer.Argument(
        ...,
        help="Agent name to show"
    ),
    location: str = typer.Option(
        "repo",
        "--location", "-l",
        help="Location to show from (org, repo, auto)"
    )
):
    """Show detailed information about an agent.
    
    Displays frontmatter, content, and validation status.
    """
    try:
        # Normalize agent name (ensure .md extension)
        if not name.endswith(".md"):
            name_with_ext = f"{name}.md"
        else:
            name_with_ext = name
            name = name[:-3]
        
        # Determine which location to check
        agent = None
        agent_path = None
        
        if location in ("auto", "repo"):
            repo_dir = get_repo_agents_dir()
            if repo_dir:
                repo_path = repo_dir / name_with_ext
                if repo_path.exists():
                    agent = load_agent_document(repo_path)
                    agent_path = repo_path
        
        if not agent and location in ("auto", "org"):
            org_dir = get_org_agents_dir()
            if org_dir:
                org_path = org_dir / name_with_ext
                if org_path.exists():
                    agent = load_agent_document(org_path)
                    agent_path = org_path
        
        if not agent:
            console.print(f"[bold red]Error:[/bold red] Agent '{name}' not found")
            console.print(f"\nSearched in:")
            if location in ("auto", "repo"):
                console.print(f"  - {{repo}}/.github/agents/{name_with_ext}")
            if location in ("auto", "org"):
                console.print(f"  - {{org}}/.chimera-lab/agents/{name_with_ext}")
            raise typer.Exit(1)
        
        # Display agent information
        console.print(f"[bold cyan]Agent:[/bold cyan] {agent.frontmatter.name}")
        console.print(f"[bold]Location:[/bold] {agent_path}")
        console.print()
        
        # Frontmatter table
        table = Table(title="Frontmatter", show_header=False, box=None)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Name", agent.frontmatter.name)
        table.add_row("Version", agent.frontmatter.version)
        table.add_row("Description", agent.frontmatter.description)
        
        if agent.frontmatter.role:
            table.add_row("Role", agent.frontmatter.role)
        if agent.frontmatter.mode:
            table.add_row("Mode", agent.frontmatter.mode)
        if agent.frontmatter.tags:
            table.add_row("Tags", ", ".join(agent.frontmatter.tags))
        if agent.frontmatter.dependencies:
            table.add_row("Dependencies", ", ".join(agent.frontmatter.dependencies))
        if agent.frontmatter.author:
            table.add_row("Author", agent.frontmatter.author)
        
        console.print(table)
        console.print()
        
        # Validation
        console.print("[bold]Validation:[/bold]")
        errors = agent.validate_structure()
        if errors:
            console.print("[yellow]Validation issues found:[/yellow]")
            for error in errors:
                console.print(f"  - {error}")
        else:
            console.print("[green]:check_mark: Agent structure valid[/green]")
        console.print()
        
        # Content preview
        console.print("[bold]Content Preview:[/bold]")
        preview_lines = agent.content.split("\n")[:20]
        preview = "\n".join(preview_lines)
        if len(agent.content.split("\n")) > 20:
            preview += "\n... (truncated)"
        
        syntax = Syntax(preview, "markdown", theme="monokai", line_numbers=False)
        console.print(syntax)
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def install(
    name: str = typer.Argument(
        ...,
        help="Agent name to install from org defaults"
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Overwrite existing agent"
    ),
    no_backup: bool = typer.Option(
        False, "--no-backup",
        help="Don't create backup of existing file"
    )
):
    """Install agent from organization defaults to repository.
    
    Copies agent from org .chimera-lab/agents/ to repo .github/agents/.
    Creates backup if agent already exists (unless --no-backup).
    """
    try:
        # Normalize agent name
        if not name.endswith(".md"):
            name_with_ext = f"{name}.md"
        else:
            name_with_ext = name
            name = name[:-3]
        
        # Get directories
        org_dir = get_org_agents_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization agents directory not found")
            console.print("\nExpected: {org_root}/.chimera-lab/agents/")
            raise typer.Exit(1)
        
        repo_dir = get_repo_agents_dir(create=True)
        if not repo_dir:
            console.print("[bold red]Error:[/bold red] Could not find or create repo agents directory")
            raise typer.Exit(1)
        
        # Check source exists
        source_path = org_dir / name_with_ext
        if not source_path.exists():
            console.print(f"[bold red]Error:[/bold red] Agent '{name}' not found in org defaults")
            console.print(f"\nSearched: {source_path}")
            raise typer.Exit(1)
        
        # Check target
        target_path = repo_dir / name_with_ext
        if target_path.exists() and not force:
            console.print(f"[bold red]Error:[/bold red] Agent '{name}' already exists in repository")
            console.print(f"\nUse --force to overwrite")
            raise typer.Exit(1)
        
        # Create backup if needed
        if target_path.exists() and not no_backup:
            backup_path = target_path.with_suffix(f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
            shutil.copy2(target_path, backup_path)
            console.print(f"[cyan]Created backup:[/cyan] {backup_path.name}")
        
        # Copy file
        shutil.copy2(source_path, target_path)
        
        # Load agent to get version
        agent = load_agent_document(target_path)
        if agent:
            console.print(f"[green]:check_mark: Installed agent '{name}' (v{agent.frontmatter.version})[/green]")
            console.print(f"[bold]Location:[/bold] {target_path}")
            
            # Show dependencies if any
            if agent.frontmatter.dependencies:
                console.print(f"\n[yellow]Dependencies required:[/yellow]")
                for dep in agent.frontmatter.dependencies:
                    console.print(f"  - {dep}")
                console.print("\nRun 'cmr docs agents install <dependency>' for each")
        else:
            console.print(f"[yellow]Warning:[/yellow] Agent copied but could not be validated")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def update(
    name: Optional[str] = typer.Argument(
        None,
        help="Agent name to update (all if not specified)"
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Update even if customized"
    ),
    no_backup: bool = typer.Option(
        False, "--no-backup",
        help="Don't create backup of existing files"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run",
        help="Show what would be updated without making changes"
    )
):
    """Update installed agents from organization defaults.
    
    Updates agents that are outdated. Skips customized agents unless --force.
    """
    try:
        # Get directories and root paths
        org_root = find_org_root()
        repo_root = find_repo_root()
        org_dir = get_org_agents_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization agents directory not found")
            raise typer.Exit(1)
        
        repo_dir = get_repo_agents_dir()
        if not repo_dir:
            console.print("[yellow]No repository agents directory found[/yellow]")
            raise typer.Exit(1)
        
        # Discover agents
        org_agents = _knowledge_service.discover_agents(org_dir, repo_path=org_root)
        repo_agents = _knowledge_service.discover_agents(repo_dir, repo_path=repo_root)
        
        if not repo_agents:
            console.print("[yellow]No agents installed in repository[/yellow]")
            return
        
        # Determine which agents to update
        agents_to_update = []
        
        if name:
            # Single agent update
            if name not in repo_agents:
                console.print(f"[bold red]Error:[/bold red] Agent '{name}' not found in repository")
                raise typer.Exit(1)
            
            if name not in org_agents:
                console.print(f"[yellow]Warning:[/yellow] Agent '{name}' not found in org defaults (local agent)")
                return
            
            status = get_agent_status(name, org_agents, repo_agents)
            if status in (DocumentStatus.OUTDATED, DocumentStatus.CUSTOMIZED) or force:
                agents_to_update.append(name)
            else:
                console.print(f"[green]Agent '{name}' is up to date[/green]")
                return
        else:
            # Update all outdated agents
            for agent_name in repo_agents.keys():
                if agent_name in org_agents:
                    status = get_agent_status(agent_name, org_agents, repo_agents)
                    if status == DocumentStatus.OUTDATED:
                        agents_to_update.append(agent_name)
                    elif status == DocumentStatus.CUSTOMIZED and force:
                        agents_to_update.append(agent_name)
        
        if not agents_to_update:
            console.print("[green]All agents are up to date[/green]")
            return
        
        # Display what will be updated
        table = Table(title="Agents to Update" if not dry_run else "Agents That Would Be Updated")
        table.add_column("Name", style="cyan")
        table.add_column("Current", style="yellow")
        table.add_column("New", style="green")
        table.add_column("Status", style="magenta")
        
        for agent_name in agents_to_update:
            repo_agent = repo_agents[agent_name]
            org_agent = org_agents[agent_name]
            status = get_agent_status(agent_name, org_agents, repo_agents)
            
            table.add_row(
                agent_name,
                repo_agent.frontmatter.version,
                org_agent.frontmatter.version,
                "Customized" if status == DocumentStatus.CUSTOMIZED else "Outdated"
            )
        
        console.print(table)
        
        if dry_run:
            console.print("\n[cyan]Dry run - no changes made[/cyan]")
            return
        
        # Perform updates
        updated_count = 0
        skipped_count = 0
        
        for agent_name in agents_to_update:
            source_path = org_dir / f"{agent_name}.md"
            target_path = repo_dir / f"{agent_name}.md"
            
            # Create backup if needed
            if not no_backup:
                backup_path = target_path.with_suffix(f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
                shutil.copy2(target_path, backup_path)
                console.print(f"[cyan]Backup:[/cyan] {agent_name} -> {backup_path.name}")
            
            # Copy file
            try:
                shutil.copy2(source_path, target_path)
                updated_count += 1
                console.print(f"[green]:check_mark: Updated:[/green] {agent_name}")
            except Exception as e:
                console.print(f"[red]:cross_mark: Failed:[/red] {agent_name} - {e}")
                skipped_count += 1
        
        # Summary
        console.print(f"\n[bold]Update Summary:[/bold]")
        console.print(f"  Updated: {updated_count}")
        console.print(f"  Failed: {skipped_count}")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def validate(
    name: Optional[str] = typer.Argument(
        None,
        help="Agent name to validate (all if not specified)"
    ),
    location: str = typer.Option(
        "repo",
        "--location", "-l",
        help="Location to validate (org, repo, all)"
    ),
    strict: bool = typer.Option(
        False, "--strict",
        help="Fail on any validation errors"
    )
):
    """Validate agent document structure and frontmatter.
    
    Checks:
    - YAML frontmatter validity
    - Required fields present
    - Version format
    - Header structure
    - Dependencies exist
    """
    try:
        # Get directories and root paths
        org_root = find_org_root()
        repo_root = find_repo_root()
        org_dir = get_org_agents_dir() if location in ("org", "all") else None
        repo_dir = get_repo_agents_dir() if location in ("repo", "all") else None
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No agent directories found[/yellow]")
            raise typer.Exit(1)
        
        # Collect agents to validate
        agents_to_validate: List[Tuple[str, AgentDocument, str]] = []
        
        if name:
            # Single agent
            if not name.endswith(".md"):
                name_with_ext = f"{name}.md"
            else:
                name_with_ext = name
            
            # Try repo first
            if repo_dir:
                agent_file_path = repo_dir / name_with_ext
                if agent_file_path.exists():
                    agent = load_agent_document(agent_file_path)
                    if agent:
                        agents_to_validate.append((agent.frontmatter.name, agent, "repo"))
            
            # Try org if not found
            if not agents_to_validate and org_dir:
                agent_file_path = org_dir / name_with_ext
                if agent_file_path.exists():
                    agent = load_agent_document(agent_file_path)
                    if agent:
                        agents_to_validate.append((agent.frontmatter.name, agent, "org"))
            
            if not agents_to_validate:
                console.print(f"[bold red]Error:[/bold red] Agent '{name}' not found")
                raise typer.Exit(1)
        else:
            # All agents
            if repo_dir:
                repo_agents = _knowledge_service.discover_agents(repo_dir, repo_path=repo_root)
                for agent_name, agent in repo_agents.items():
                    agents_to_validate.append((agent_name, agent, "repo"))
            
            if org_dir:
                org_agents = _knowledge_service.discover_agents(org_dir, repo_path=org_root)
                for agent_name, agent in org_agents.items():
                    # Avoid duplicates
                    if not any(a[0] == agent_name and a[2] == "repo" for a in agents_to_validate):
                        agents_to_validate.append((agent_name, agent, "org"))
        
        if not agents_to_validate:
            console.print("[yellow]No agents found to validate[/yellow]")
            return
        
        # Validate agents
        has_errors = False
        valid_count = 0
        error_count = 0
        
        for agent_name, agent, loc in agents_to_validate:
            errors = agent.validate_structure()
            
            if errors:
                has_errors = True
                error_count += 1
                console.print(f"\n[yellow]:warning: {agent_name}[/yellow] ({loc})")
                for error in errors:
                    console.print(f"  - {error}")
            else:
                valid_count += 1
                console.print(f"[green]:check_mark: {agent_name}[/green] ({loc})")
        
        # Summary
        console.print(f"\n[bold]Validation Summary:[/bold]")
        console.print(f"  Total: {len(agents_to_validate)}")
        console.print(f"  Valid: {valid_count}")
        console.print(f"  Errors: {error_count}")
        
        if strict and has_errors:
            raise typer.Exit(1)
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)
