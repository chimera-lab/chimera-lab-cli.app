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
from typing import Dict, List, Optional, Tuple

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.path_resolver import PathResolver
from cmrlab.core.document_manager import DocumentManager
from cmrlab.types.agents import (
    AgentDocument,
    DocumentStatus,
    Frontmatter,
)
from cmrlab.utils.console import console
from cmrlab.utils.document_renderer import DocumentRenderer
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser
from cmrlab.utils.patterns import get_agent_patterns

app = typer.Typer(help="Manage AI agent documents")

# Initialize document manager for discovery
_agent_manager = DocumentManager(
    doc_type="agents",
    org_subdir=".chimera-lab/agents",
    repo_subdir=".github/agents",
    loader=lambda path: AgentDocument.from_file(path),
    patterns_func=get_agent_patterns
)


# ============================================================================
# Helper Functions - Using DocumentPathResolver
# ============================================================================


def get_org_agents_dir() -> Optional[Path]:
    """Get organization agents directory.
    
    Returns:
        Path to org agents directory or None if not found
    """
    return PathResolver.get_org_dir("agents")


def get_repo_agents_dir(create: bool = False) -> Optional[Path]:
    """Get repository agents directory.
    
    Args:
        create: Create directory if it doesn't exist
    
    Returns:
        Path to repo agents directory or None if not found
    """
    return PathResolver.get_repo_dir(".github/agents", create=create)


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
    ),
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format (table, json)"
    )
):
    """List available and installed agents.
    
    Shows agents from both organization defaults and repository,
    with their status (available, installed, outdated, customized, local).
    """
    try:
        # Get directories and root paths
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        org_dir = get_org_agents_dir()
        repo_dir = get_repo_agents_dir(create=False)
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No agent directories found[/yellow]")
            console.print("\nLooking for:")
            console.print("  - {org_root}/.chimera-lab/agents/")
            console.print("  - {repo}/.github/agents/")
            raise typer.Exit(1)
        
        # Discover agents using DocumentManager
        org_agents = _agent_manager.discover_documents(org_dir, repo_path=org_root) if org_dir else {}
        repo_agents = _agent_manager.discover_documents(repo_dir, repo_path=repo_root) if repo_dir else {}
        
        # Filter by flags
        if org_only:
            repo_agents = {}
        elif repo_only:
            org_agents = {}
        
        # Use DocumentRenderer for output
        DocumentRenderer.render_list_table(
            org_docs=org_agents,
            repo_docs=repo_agents,
            title="AI Agents",
            document_type="agents",
            format=format
        )
        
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
        # Normalize agent name (ensure .agent.md extension)
        if name.endswith(".agent.md"):
            name_with_ext = name
            name = name[:-9]  # Remove .agent.md
        elif name.endswith(".md"):
            name_with_ext = name
            name = name[:-3]  # Remove .md
        else:
            name_with_ext = f"{name}.agent.md"
        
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
        
        # Use DocumentRenderer for display
        DocumentRenderer.render_document_details(agent, f"Agent: {agent.frontmatter.name}")
        
        # Validation note
        console.print("[bold]Validation:[/bold]")
        console.print("[dim]Use 'cmr docs check' for comprehensive validation (TypedHeaderValidator, links, etc.)[/dim]")
        console.print()
        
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
        
        # Load agent to verify installation
        agent = load_agent_document(target_path)
        if agent:
            console.print(f"[green]:check_mark: Installed agent '{name}')[/green]")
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
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        org_dir = get_org_agents_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization agents directory not found")
            raise typer.Exit(1)
        
        repo_dir = get_repo_agents_dir()
        if not repo_dir:
            console.print("[yellow]No repository agents directory found[/yellow]")
            raise typer.Exit(1)
        
        # Discover agents using DocumentManager
        org_agents = _agent_manager.discover_documents(org_dir, repo_path=org_root)
        repo_agents = _agent_manager.discover_documents(repo_dir, repo_path=repo_root)
        
        if not repo_agents:
            console.print("[yellow]No agents installed in repository[/yellow]")
            return
        
        # Determine which agents to update using DocumentRenderer status logic
        agents_to_update = []
        
        if name:
            # Single agent update
            if name not in repo_agents:
                console.print(f"[bold red]Error:[/bold red] Agent '{name}' not found in repository")
                raise typer.Exit(1)
            
            if name not in org_agents:
                console.print(f"[yellow]Warning:[/yellow] Agent '{name}' not found in org defaults (local agent)")
                return
            
            status = DocumentRenderer._determine_status(org_agents.get(name), repo_agents.get(name))
            if status in (DocumentStatus.OUTDATED, DocumentStatus.CUSTOMIZED) or force:
                agents_to_update.append(name)
            else:
                console.print(f"[green]Agent '{name}' is up to date[/green]")
                return
        else:
            # Update all outdated agents
            for agent_name in repo_agents.keys():
                if agent_name in org_agents:
                    status = DocumentRenderer._determine_status(org_agents[agent_name], repo_agents[agent_name])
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
            status = DocumentRenderer._determine_status(org_agent, repo_agent)
            
            table.add_row(
                agent_name,
                "-",  # version removed
                "-",  # version removed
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
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        
        # Get directories based on location and patterns from settings
        org_dir = None
        repo_dir = None
        
        if location in ("org", "all") and org_root:
            org_dir = org_root / ".chimera-lab" / "agents"
            if not org_dir.exists():
                org_dir = None
        
        if location in ("repo", "all") and repo_root:
            # Get agent patterns from settings.json dynamically
            from cmrlab.utils.patterns import get_agent_patterns
            patterns = get_agent_patterns(repo_root)
            
            # Extract base directory from first pattern
            # Examples: ".github/agents/*.agent.md" -> ".github/agents"
            #          "**/*.agent.md" -> None (search everywhere)
            repo_dir = None
            if patterns:
                import os
                first_pattern = patterns[0]
                
                # If pattern is specific (not starting with **), extract directory
                if not first_pattern.startswith("**"):
                    base_dir = os.path.dirname(first_pattern.rstrip("*"))
                    if base_dir:
                        repo_dir = repo_root / base_dir.rstrip("/")
                        if not repo_dir.exists():
                            repo_dir = None
            
            # Fallback to common location if pattern-based search fails
            if not repo_dir:
                repo_dir = repo_root / ".github" / "agents"
                if not repo_dir.exists():
                    repo_dir = None
        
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
                repo_agents = _agent_manager.discover_documents(repo_dir, repo_path=repo_root)
                for agent_name, agent in repo_agents.items():
                    agents_to_validate.append((agent_name, agent, "repo"))
            
            if org_dir:
                org_agents = _agent_manager.discover_documents(org_dir, repo_path=org_root)
                for agent_name, agent in org_agents.items():
                    # Avoid duplicates
                    if not any(a[0] == agent_name and a[2] == "repo" for a in agents_to_validate):
                        agents_to_validate.append((agent_name, agent, "org"))
        
        if not agents_to_validate:
            console.print("[yellow]No agents found to validate[/yellow]")
            return
        
        console.print("[yellow]💡 Use 'cmr docs validate --only agents' for unified validation[/yellow]\n")
        
        # Quick check without full validation infrastructure
        from cmrlab.core.file_filter import get_markdown_files_with_patterns
        
        # Get agent files
        if repo_dir:
            agent_files = list(repo_dir.rglob("*.md"))
        elif org_dir:
            agent_files = list(org_dir.rglob("*.md"))
        else:
            console.print("[yellow]No agent directories found[/yellow]")
            return
        
        console.print(f"[bold]🤖 Agents:[/bold] {len(agent_files)} file(s) found")
        console.print("[dim]Run 'cmr docs validate --only agents' for full validation[/dim]")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


def _validate_agents(name: Optional[str] = None, location: str = "repo", silent: bool = False) -> Tuple[int, int, List[Tuple[str, List[str], str]]]:
    """Reusable agent validation function.
    
    Args:
        name: Optional agent name to validate (all if None)
        location: Where to validate (org, repo, all)
        silent: If True, suppress console output
    
    Returns:
        Tuple of (valid_count, error_count, results)
        results = List[Tuple[agent_name, errors, location]]
    """
    # Get directories and root paths
    org_root = PathResolver.find_org_root()
    repo_root = PathResolver.find_repo_root()
    org_dir = get_org_agents_dir() if location in ("org", "all") else None
    repo_dir = get_repo_agents_dir() if location in ("repo", "all") else None
    
    if not org_dir and not repo_dir:
        return 0, 0, []
    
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
    else:
        # All agents
        if repo_dir:
            repo_agents = _agent_manager.discover_documents(repo_dir, repo_path=repo_root)
            for agent_name, agent in repo_agents.items():
                agents_to_validate.append((agent_name, agent, "repo"))
        
        if org_dir:
            org_agents = _agent_manager.discover_documents(org_dir, repo_path=org_root)
            for agent_name, agent in org_agents.items():
                # Avoid duplicates
                if not any(a[0] == agent_name and a[2] == "repo" for a in agents_to_validate):
                    agents_to_validate.append((agent_name, agent, "org"))
    
    if not agents_to_validate:
        return 0, 0, []
    
    # Validate agents
    valid_count = 0
    error_count = 0
    results = []
    
    for agent_name, agent, loc in agents_to_validate:
        errors = agent.validate_structure()
        results.append((agent_name, errors, loc))
        
        if errors:
            error_count += 1
            if not silent:
                console.print(f"\n[yellow]:warning: {agent_name}[/yellow] ({loc})")
                for error in errors:
                    console.print(f"  - {error}")
        else:
            valid_count += 1
            if not silent:
                console.print(f"[green]:check_mark: {agent_name}[/green] ({loc})")
    
    return valid_count, error_count, results
