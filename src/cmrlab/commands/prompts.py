"""Prompt management commands.

Commands for managing reusable prompt template documents:
- cmr docs prompts list - List available and installed prompts
- cmr docs prompts show - Show prompt details
- cmr docs prompts install - Install prompt from org defaults
- cmr docs prompts update - Update installed prompts

Note: Prompts are now part of the unified docs/ command group.

Prompts are stored in:
- Organization defaults: {org_root}/.chimera-lab/prompts/
- Repository: {repo}/.github/prompts/
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.helpers import find_repo_root
from cmrlab.services.knowledge_service import KnowledgeService
from cmrlab.types.agents import (
    DocumentStatus,
    Frontmatter,
    PromptDocument,
)
from cmrlab.utils.console import console
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser

app = typer.Typer(help="Manage reusable prompt template documents")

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


def get_org_prompts_dir() -> Optional[Path]:
    """Get organization prompts directory.
    
    Returns:
        Path to org prompts directory or None if not found
    """
    org_root = find_org_root()
    if not org_root:
        return None
    
    prompts_dir = org_root / ".chimera-lab" / "prompts"
    return prompts_dir if prompts_dir.exists() else None


def get_repo_prompts_dir(create: bool = False) -> Optional[Path]:
    """Get repository prompts directory.
    
    Args:
        create: Create directory if it doesn't exist
    
    Returns:
        Path to repo prompts directory or None if not found
    """
    repo_root = find_repo_root()
    if not repo_root:
        return None
    
    prompts_dir = repo_root / ".github" / "prompts"
    
    if create and not prompts_dir.exists():
        prompts_dir.mkdir(parents=True, exist_ok=True)
    
    return prompts_dir if prompts_dir.exists() or create else None


def load_prompt_document(file_path: Path) -> Optional[PromptDocument]:
    """Load prompt document from file.
    
    Args:
        file_path: Path to prompt markdown file
    
    Returns:
        PromptDocument instance or None if loading fails
    """
    try:
        content = file_path.read_text()
        parse_result = FrontmatterParser.extract(content)

        if not parse_result:
            console.print(f"[yellow]Warning:[/yellow] No frontmatter found in {file_path.name}")
            return None

        frontmatter = Frontmatter.model_validate(parse_result.metadata)
        prompt = PromptDocument(
            frontmatter=frontmatter,
            content=parse_result.body.strip(),
            file_path=file_path,
            status=DocumentStatus.LOCAL
        )

        return prompt
    except FrontmatterError as exc:
        console.print(f"[yellow]Warning:[/yellow] Invalid frontmatter in {file_path.name}: {exc}")
        return None
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Failed to load {file_path.name}: {e}")
        return None


def load_prompts_from_directory(directory: Path, repo_path: Optional[Path] = None) -> Dict[str, PromptDocument]:
    """Load all prompt documents from a directory using configurable patterns.
    
    Args:
        directory: Directory to search for prompt files
        repo_path: Repository path for loading patterns (uses directory parent if None)
    
    Returns:
        Dictionary of prompt name to PromptDocument
    """
    prompts = {}
    
    if not directory.exists():
        return prompts
    
    # Determine repository path for pattern loading
    if repo_path is None:
        repo_path = directory.parent
    
    patterns = get_prompt_patterns(repo_path)
    
    for pattern in patterns:
        for file_path in directory.glob(pattern):
            if file_path.is_file():
                prompt = load_prompt_document(file_path)
                if prompt:
                    prompts[prompt.frontmatter.name] = prompt
    
    return prompts


def compare_prompts(org_prompt: PromptDocument, repo_prompt: PromptDocument) -> DocumentStatus:
    """Compare org and repo prompts to determine status.
    
    Args:
        org_prompt: Prompt from org defaults
        repo_prompt: Prompt from repo
    
    Returns:
        DocumentStatus indicating relationship
    """
    # Check if versions differ
    if org_prompt.frontmatter.version != repo_prompt.frontmatter.version:
        # Check if repo version is older
        if org_prompt.frontmatter.is_newer_than(repo_prompt.frontmatter.version):
            return DocumentStatus.OUTDATED
    
    # Check if content differs (customized)
    if org_prompt.content != repo_prompt.content:
        return DocumentStatus.CUSTOMIZED
    
    # Same version and content
    return DocumentStatus.INSTALLED


def get_prompt_status(name: str, org_prompts: Dict[str, PromptDocument], 
                      repo_prompts: Dict[str, PromptDocument]) -> DocumentStatus:
    """Determine status of a prompt.
    
    Args:
        name: Prompt name
        org_prompts: Prompts from org defaults
        repo_prompts: Prompts from repo
    
    Returns:
        DocumentStatus for the prompt
    """
    in_org = name in org_prompts
    in_repo = name in repo_prompts
    
    if not in_repo and in_org:
        return DocumentStatus.AVAILABLE
    
    if in_repo and not in_org:
        return DocumentStatus.LOCAL
    
    if in_repo and in_org:
        return compare_prompts(org_prompts[name], repo_prompts[name])
    
    # Should not reach here
    return DocumentStatus.AVAILABLE


# ============================================================================
# Commands
# ============================================================================


@app.command("list")
def list_prompts(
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
        help="Show only repo prompts"
    )
):
    """List available and installed prompts.
    
    Shows prompts from both organization defaults and repository,
    with their status (available, installed, outdated, customized, local).
    """
    try:
        # Get directories and root paths
        org_root = find_org_root()
        repo_root = find_repo_root()
        org_dir = get_org_prompts_dir()
        repo_dir = get_repo_prompts_dir(create=False)
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No prompt directories found[/yellow]")
            console.print("\nLooking for:")
            console.print("  - {org_root}/.chimera-lab/prompts/")
            console.print("  - {repo}/.github/prompts/")
            raise typer.Exit(1)
        
        # Discover prompts
        org_prompts = _knowledge_service.discover_prompts(org_dir, repo_path=org_root) if org_dir else {}
        repo_prompts = _knowledge_service.discover_prompts(repo_dir, repo_path=repo_root) if repo_dir else {}
        
        # Get all unique prompt names
        all_names = set(org_prompts.keys()) | set(repo_prompts.keys())
        
        if not all_names:
            console.print("[yellow]No prompts found[/yellow]")
            return
        
        # Filter by flags
        if org_only:
            all_names = set(org_prompts.keys())
        elif repo_only:
            all_names = set(repo_prompts.keys())
        
        # Build table
        table = Table(title="Prompt Templates")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Version", style="magenta")
        table.add_column("Status", style="green")
        
        if verbose:
            table.add_column("Description", style="white")
            table.add_column("Variables", style="blue")
        
        # Sort names
        sorted_names = sorted(all_names)
        
        for name in sorted_names:
            # Determine which prompt to show
            prompt = repo_prompts.get(name) or org_prompts.get(name)
            status = get_prompt_status(name, org_prompts, repo_prompts)
            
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
                prompt.frontmatter.version,
                status_display
            ]
            
            if verbose:
                row.append(prompt.frontmatter.description[:50] + "..." 
                          if len(prompt.frontmatter.description) > 50 
                          else prompt.frontmatter.description)
                # Extract variables from prompt
                variables = prompt.extract_variables()
                row.append(", ".join(list(variables)[:3]) if variables else "-")
            
            table.add_row(*row)
        
        console.print(table)
        
        # Summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Organization: {len(org_prompts)} prompts")
        console.print(f"  Repository: {len(repo_prompts)} prompts")
        console.print(f"  Total: {len(all_names)} unique prompts")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def show(
    name: str = typer.Argument(
        ...,
        help="Prompt name to show"
    ),
    location: str = typer.Option(
        "repo",
        "--location", "-l",
        help="Location to show from (org, repo, auto)"
    )
):
    """Show detailed information about a prompt.
    
    Displays frontmatter, content preview, variables, and validation status.
    """
    try:
        # Normalize prompt name (ensure .md extension)
        if not name.endswith(".md"):
            name_with_ext = f"{name}.md"
        else:
            name_with_ext = name
            name = name[:-3]
        
        # Determine which location to check
        prompt = None
        prompt_path = None
        
        if location in ("auto", "repo"):
            repo_dir = get_repo_prompts_dir()
            if repo_dir:
                repo_path = repo_dir / name_with_ext
                if repo_path.exists():
                    prompt = load_prompt_document(repo_path)
                    prompt_path = repo_path
        
        if not prompt and location in ("auto", "org"):
            org_dir = get_org_prompts_dir()
            if org_dir:
                org_path = org_dir / name_with_ext
                if org_path.exists():
                    prompt = load_prompt_document(org_path)
                    prompt_path = org_path
        
        if not prompt:
            console.print(f"[bold red]Error:[/bold red] Prompt '{name}' not found")
            console.print(f"\nSearched in:")
            if location in ("auto", "repo"):
                console.print(f"  - {{repo}}/.github/prompts/{name_with_ext}")
            if location in ("auto", "org"):
                console.print(f"  - {{org}}/.chimera-lab/prompts/{name_with_ext}")
            raise typer.Exit(1)
        
        # Display prompt information
        console.print(f"[bold cyan]Prompt:[/bold cyan] {prompt.frontmatter.name}")
        console.print(f"[bold]Location:[/bold] {prompt_path}")
        console.print()
        
        # Frontmatter table
        table = Table(title="Frontmatter", show_header=False, box=None)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Name", prompt.frontmatter.name)
        table.add_row("Version", prompt.frontmatter.version)
        table.add_row("Description", prompt.frontmatter.description)
        
        if prompt.frontmatter.tags:
            table.add_row("Tags", ", ".join(prompt.frontmatter.tags))
        if prompt.frontmatter.dependencies:
            table.add_row("Dependencies", ", ".join(prompt.frontmatter.dependencies))
        if prompt.frontmatter.author:
            table.add_row("Author", prompt.frontmatter.author)
        
        console.print(table)
        console.print()
        
        # Variables
        variables = prompt.extract_variables()
        if variables:
            console.print("[bold]Template Variables:[/bold]")
            for var in sorted(variables):
                console.print(f"  - {{{var}}}")
            console.print()
        
        # Validation
        console.print("[bold]Validation:[/bold]")
        errors = prompt.validate_structure()
        if errors:
            console.print("[yellow]Validation issues found:[/yellow]")
            for error in errors:
                console.print(f"  - {error}")
        else:
            console.print("[green]:check_mark: Prompt structure valid[/green]")
        console.print()
        
        # Content preview
        console.print("[bold]Content Preview:[/bold]")
        preview_lines = prompt.content.split("\n")[:20]
        preview = "\n".join(preview_lines)
        if len(prompt.content.split("\n")) > 20:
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
        help="Prompt name to install from org defaults"
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Overwrite existing prompt"
    ),
    no_backup: bool = typer.Option(
        False, "--no-backup",
        help="Don't create backup of existing file"
    )
):
    """Install prompt from organization defaults to repository.
    
    Copies prompt from org .chimera-lab/prompts/ to repo .github/prompts/.
    Creates backup if prompt already exists (unless --no-backup).
    """
    try:
        # Normalize prompt name
        if not name.endswith(".md"):
            name_with_ext = f"{name}.md"
        else:
            name_with_ext = name
            name = name[:-3]
        
        # Get directories
        org_dir = get_org_prompts_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization prompts directory not found")
            console.print("\nExpected: {org_root}/.chimera-lab/prompts/")
            raise typer.Exit(1)
        
        repo_dir = get_repo_prompts_dir(create=True)
        if not repo_dir:
            console.print("[bold red]Error:[/bold red] Could not find or create repo prompts directory")
            raise typer.Exit(1)
        
        # Check source exists
        source_path = org_dir / name_with_ext
        if not source_path.exists():
            console.print(f"[bold red]Error:[/bold red] Prompt '{name}' not found in org defaults")
            console.print(f"\nSearched: {source_path}")
            raise typer.Exit(1)
        
        # Check target
        target_path = repo_dir / name_with_ext
        if target_path.exists() and not force:
            console.print(f"[bold red]Error:[/bold red] Prompt '{name}' already exists in repository")
            console.print(f"\nUse --force to overwrite")
            raise typer.Exit(1)
        
        # Create backup if needed
        if target_path.exists() and not no_backup:
            backup_path = target_path.with_suffix(f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
            shutil.copy2(target_path, backup_path)
            console.print(f"[cyan]Created backup:[/cyan] {backup_path.name}")
        
        # Copy file
        shutil.copy2(source_path, target_path)
        
        # Load prompt to get version
        prompt = load_prompt_document(target_path)
        if prompt:
            console.print(f"[green]:check_mark: Installed prompt '{name}' (v{prompt.frontmatter.version})[/green]")
            console.print(f"[bold]Location:[/bold] {target_path}")
            
            # Show variables if any
            variables = prompt.extract_variables()
            if variables:
                console.print(f"\n[yellow]Template variables:[/yellow]")
                for var in sorted(variables):
                    console.print(f"  - {{{var}}}")
            
            # Show dependencies if any
            if prompt.frontmatter.dependencies:
                console.print(f"\n[yellow]Dependencies required:[/yellow]")
                for dep in prompt.frontmatter.dependencies:
                    console.print(f"  - {dep}")
        else:
            console.print(f"[yellow]Warning:[/yellow] Prompt copied but could not be validated")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@app.command()
def update(
    name: Optional[str] = typer.Argument(
        None,
        help="Prompt name to update (all if not specified)"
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
    """Update installed prompts from organization defaults.
    
    Updates prompts that are outdated. Skips customized prompts unless --force.
    """
    try:
        # Get directories and root paths
        org_root = find_org_root()
        repo_root = find_repo_root()
        org_dir = get_org_prompts_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization prompts directory not found")
            raise typer.Exit(1)
        
        repo_dir = get_repo_prompts_dir()
        if not repo_dir:
            console.print("[yellow]No repository prompts directory found[/yellow]")
            raise typer.Exit(1)
        
        # Discover prompts
        org_prompts = _knowledge_service.discover_prompts(org_dir, repo_path=org_root)
        repo_prompts = _knowledge_service.discover_prompts(repo_dir, repo_path=repo_root)
        
        if not repo_prompts:
            console.print("[yellow]No prompts installed in repository[/yellow]")
            return
        
        # Determine which prompts to update
        prompts_to_update = []
        
        if name:
            # Single prompt update
            if name not in repo_prompts:
                console.print(f"[bold red]Error:[/bold red] Prompt '{name}' not found in repository")
                raise typer.Exit(1)
            
            if name not in org_prompts:
                console.print(f"[yellow]Warning:[/yellow] Prompt '{name}' not found in org defaults (local prompt)")
                return
            
            status = get_prompt_status(name, org_prompts, repo_prompts)
            if status in (DocumentStatus.OUTDATED, DocumentStatus.CUSTOMIZED) or force:
                prompts_to_update.append(name)
            else:
                console.print(f"[green]Prompt '{name}' is up to date[/green]")
                return
        else:
            # Update all outdated prompts
            for prompt_name in repo_prompts.keys():
                if prompt_name in org_prompts:
                    status = get_prompt_status(prompt_name, org_prompts, repo_prompts)
                    if status == DocumentStatus.OUTDATED:
                        prompts_to_update.append(prompt_name)
                    elif status == DocumentStatus.CUSTOMIZED and force:
                        prompts_to_update.append(prompt_name)
        
        if not prompts_to_update:
            console.print("[green]All prompts are up to date[/green]")
            return
        
        # Display what will be updated
        table = Table(title="Prompts to Update" if not dry_run else "Prompts That Would Be Updated")
        table.add_column("Name", style="cyan")
        table.add_column("Current", style="yellow")
        table.add_column("New", style="green")
        table.add_column("Status", style="magenta")
        
        for prompt_name in prompts_to_update:
            repo_prompt = repo_prompts[prompt_name]
            org_prompt = org_prompts[prompt_name]
            status = get_prompt_status(prompt_name, org_prompts, repo_prompts)
            
            table.add_row(
                prompt_name,
                repo_prompt.frontmatter.version,
                org_prompt.frontmatter.version,
                "Customized" if status == DocumentStatus.CUSTOMIZED else "Outdated"
            )
        
        console.print(table)
        
        if dry_run:
            console.print("\n[cyan]Dry run - no changes made[/cyan]")
            return
        
        # Perform updates
        updated_count = 0
        skipped_count = 0
        
        for prompt_name in prompts_to_update:
            source_path = org_dir / f"{prompt_name}.md"
            target_path = repo_dir / f"{prompt_name}.md"
            
            # Create backup if needed
            if not no_backup:
                backup_path = target_path.with_suffix(f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
                shutil.copy2(target_path, backup_path)
                console.print(f"[cyan]Backup:[/cyan] {prompt_name} -> {backup_path.name}")
            
            # Copy file
            try:
                shutil.copy2(source_path, target_path)
                updated_count += 1
                console.print(f"[green]:check_mark: Updated:[/green] {prompt_name}")
            except Exception as e:
                console.print(f"[red]:cross_mark: Failed:[/red] {prompt_name} - {e}")
                skipped_count += 1
        
        # Summary
        console.print(f"\n[bold]Update Summary:[/bold]")
        console.print(f"  Updated: {updated_count}")
        console.print(f"  Failed: {skipped_count}")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)
