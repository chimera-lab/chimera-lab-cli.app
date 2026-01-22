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
from typing import Dict, List, Optional, Tuple

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.path_resolver import PathResolver
from cmrlab.core.document_manager import DocumentManager
from cmrlab.types.agents import (
    DocumentStatus,
    Frontmatter,
    PromptDocument,
)
from cmrlab.utils.console import console
from cmrlab.utils.document_renderer import DocumentRenderer
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser
from cmrlab.utils.patterns import get_prompt_patterns

app = typer.Typer(help="Manage reusable prompt template documents")

# Initialize document manager for discovery
_prompt_manager = DocumentManager(
    doc_type="prompts",
    org_subdir=".chimera-lab/prompts",
    repo_subdir=".github/prompts",
    loader=lambda path: PromptDocument.from_file(path),
    patterns_func=get_prompt_patterns
)


# ============================================================================
# Helper Functions - Using DocumentPathResolver
# ============================================================================


def get_org_prompts_dir() -> Optional[Path]:
    """Get organization prompts directory.
    
    Returns:
        Path to org prompts directory or None if not found
    """
    return PathResolver.get_org_dir("prompts")


def get_repo_prompts_dir(create: bool = False) -> Optional[Path]:
    """Get repository prompts directory.
    
    Args:
        create: Create directory if it doesn't exist
    
    Returns:
        Path to repo prompts directory or None if not found
    """
    return PathResolver.get_repo_dir(".github/prompts", create=create)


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
    ),
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format (table, json)"
    )
):
    """List available and installed prompts.
    
    Shows prompts from both organization defaults and repository,
    with their status (available, installed, outdated, customized, local).
    """
    try:
        # Get directories and root paths
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        org_dir = get_org_prompts_dir()
        repo_dir = get_repo_prompts_dir(create=False)
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No prompt directories found[/yellow]")
            console.print("\nLooking for:")
            console.print("  - {org_root}/.chimera-lab/prompts/")
            console.print("  - {repo}/.github/prompts/")
            raise typer.Exit(1)
        
        # Discover prompts using DocumentManager
        org_prompts = _prompt_manager.discover_documents(org_dir, repo_path=org_root) if org_dir else {}
        repo_prompts = _prompt_manager.discover_documents(repo_dir, repo_path=repo_root) if repo_dir else {}
        
        # Filter by flags
        if org_only:
            repo_prompts = {}
        elif repo_only:
            org_prompts = {}
        
        # Use DocumentRenderer for output
        DocumentRenderer.render_list_table(
            org_docs=org_prompts,
            repo_docs=repo_prompts,
            title="Prompt Templates",
            document_type="prompts",
            format=format
        )
        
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
        # Normalize prompt name (ensure .prompt.md extension)
        if name.endswith(".prompt.md"):
            name_with_ext = name
            name = name[:-10]  # Remove .prompt.md
        elif name.endswith(".md"):
            name_with_ext = name
            name = name[:-3]  # Remove .md
        else:
            name_with_ext = f"{name}.prompt.md"
        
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
        # Version field removed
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
            console.print(f"[green]:check_mark: Installed prompt '{name}')[/green]")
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
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        org_dir = get_org_prompts_dir()
        if not org_dir:
            console.print("[bold red]Error:[/bold red] Organization prompts directory not found")
            raise typer.Exit(1)
        
        repo_dir = get_repo_prompts_dir()
        if not repo_dir:
            console.print("[yellow]No repository prompts directory found[/yellow]")
            raise typer.Exit(1)
        
        # Discover prompts using DocumentManager
        org_prompts = _prompt_manager.discover_documents(org_dir, repo_path=org_root)
        repo_prompts = _prompt_manager.discover_documents(repo_dir, repo_path=repo_root)
        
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


@app.command()
def validate(
    name: Optional[str] = typer.Argument(
        None,
        help="Prompt name to validate (all if not specified)"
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
    """Validate prompt document structure and frontmatter.
    
    Checks:
    - YAML frontmatter validity
    - Required fields present (name, version, description)
    - Version format
    - Required sections (Purpose, Input, Output, Examples)
    - Variable extraction ({variable} syntax)
    """
    try:
        # Get directories and root paths
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        
        # Get directories based on location and patterns from settings
        org_dir = None
        repo_dir = None
        
        if location in ("org", "all") and org_root:
            org_dir = org_root / ".chimera-lab" / "prompts"
            if not org_dir.exists():
                org_dir = None
        
        if location in ("repo", "all") and repo_root:
            # Get prompt patterns from settings.json dynamically
            from cmrlab.utils.patterns import get_prompt_patterns
            patterns = get_prompt_patterns(repo_root)
            
            # Extract base directory from first pattern
            # Examples: ".github/prompts/*.prompt.md" -> ".github/prompts"
            #          "**/*.prompt.md" -> None (search everywhere)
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
                repo_dir = repo_root / ".github" / "prompts"
                if not repo_dir.exists():
                    repo_dir = None
        
        if not org_dir and not repo_dir:
            console.print("[yellow]No prompt directories found[/yellow]")
            raise typer.Exit(1)
        
        # Collect prompts to validate
        prompts_to_validate: List[Tuple[str, PromptDocument, str]] = []
        
        if name:
            # Single prompt
            if name.endswith(".prompt.md"):
                name_with_ext = name
                name = name[:-10]
            elif name.endswith(".md"):
                name_with_ext = name
                name = name[:-3]
            else:
                name_with_ext = f"{name}.prompt.md"
            
            # Try repo first
            if repo_dir:
                prompt_file_path = repo_dir / name_with_ext
                if prompt_file_path.exists():
                    prompt = load_prompt_document(prompt_file_path)
                    if prompt:
                        prompts_to_validate.append((prompt.frontmatter.name, prompt, "repo"))
            
            # Try org if not found
            if not prompts_to_validate and org_dir:
                prompt_file_path = org_dir / name_with_ext
                if prompt_file_path.exists():
                    prompt = load_prompt_document(prompt_file_path)
                    if prompt:
                        prompts_to_validate.append((prompt.frontmatter.name, prompt, "org"))
            
            if not prompts_to_validate:
                console.print(f"[bold red]Error:[/bold red] Prompt '{name}' not found")
                raise typer.Exit(1)
        else:
            # All prompts
            if repo_dir:
                repo_prompts = _prompt_manager.discover_documents(repo_dir, repo_path=repo_root)
                for prompt_name, prompt in repo_prompts.items():
                    prompts_to_validate.append((prompt_name, prompt, "repo"))
            
            if org_dir:
                org_prompts = _prompt_manager.discover_documents(org_dir, repo_path=org_root)
                for prompt_name, prompt in org_prompts.items():
                    # Avoid duplicates
                    if not any(p[0] == prompt_name and p[2] == "repo" for p in prompts_to_validate):
                        prompts_to_validate.append((prompt_name, prompt, "org"))
        
        if not prompts_to_validate:
            console.print("[yellow]No prompts found to validate[/yellow]")
            return
        
        console.print("[yellow]💡 Use 'cmr docs validate --only prompts' for unified validation[/yellow]\n")
        
        # Quick check without full validation infrastructure
        # Get prompt files
        if repo_dir:
            prompt_files = list(repo_dir.rglob("*.md"))
        elif org_dir:
            prompt_files = list(org_dir.rglob("*.md"))
        else:
            console.print("[yellow]No prompt directories found[/yellow]")
            return
        
        console.print(f"[bold]💬 Prompts:[/bold] {len(prompt_files)} file(s) found")
        console.print("[dim]Run 'cmr docs validate --only prompts' for full validation[/dim]")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


def _validate_prompts(name: Optional[str] = None, location: str = "repo", silent: bool = False) -> Tuple[int, int, List[Tuple[str, List[str], str]]]:
    """Reusable prompt validation function.
    
    Args:
        name: Optional prompt name to validate (all if None)
        location: Where to validate (org, repo, all)
        silent: If True, suppress console output
    
    Returns:
        Tuple of (valid_count, error_count, results)
        results = List[Tuple[prompt_name, errors, location]]
    """
    # Get directories and root paths
    org_root = PathResolver.find_org_root()
    repo_root = PathResolver.find_repo_root()
    org_dir = get_org_prompts_dir() if location in ("org", "all") else None
    repo_dir = get_repo_prompts_dir() if location in ("repo", "all") else None
    
    if not org_dir and not repo_dir:
        return 0, 0, []
    
    # Collect prompts to validate
    prompts_to_validate: List[Tuple[str, PromptDocument, str]] = []
    
    if name:
        # Single prompt
        if name.endswith(".prompt.md"):
            file_name = name
            name = name[:-10]
        elif name.endswith(".md"):
            file_name = name
            name = name[:-3]
        else:
            file_name = f"{name}.prompt.md"
        
        # Try repo first
        if repo_dir:
            doc_path = repo_dir / file_name
            if doc_path.exists():
                prompt = load_prompt_document(doc_path)
                if prompt:
                    prompts_to_validate.append((prompt.frontmatter.name, prompt, "repo"))
        
        # Try org if not found
        if not prompts_to_validate and org_dir:
            doc_path = org_dir / file_name
            if doc_path.exists():
                prompt = load_prompt_document(doc_path)
                if prompt:
                    prompts_to_validate.append((prompt.frontmatter.name, prompt, "org"))
    else:
        # All prompts
        if repo_dir:
            repo_prompts = _prompt_manager.discover_documents(repo_dir, repo_path=repo_root)
            for prompt_name, prompt in repo_prompts.items():
                prompts_to_validate.append((prompt_name, prompt, "repo"))
        
        if org_dir:
            org_prompts = _prompt_manager.discover_documents(org_dir, repo_path=org_root)
            for prompt_name, prompt in org_prompts.items():
                # Avoid duplicates
                if not any(p[0] == prompt_name and p[2] == "repo" for p in prompts_to_validate):
                    prompts_to_validate.append((prompt_name, prompt, "org"))
    
    if not prompts_to_validate:
        return 0, 0, []
    
    # Validate prompts
    valid_count = 0
    error_count = 0
    results = []
    
    for prompt_name, prompt, loc in prompts_to_validate:
        errors = prompt.validate_structure()
        results.append((prompt_name, errors, loc))
        
        if errors:
            error_count += 1
            if not silent:
                console.print(f"\n[yellow]:warning: {prompt_name}[/yellow] ({loc})")
                for error in errors:
                    console.print(f"  - {error}")
                # Show variables even with errors
                variables = prompt.extract_variables()
                if variables:
                    console.print(f"  Variables: {', '.join(variables)}")
        else:
            valid_count += 1
            if not silent:
                console.print(f"[green]:check_mark: {prompt_name}[/green] ({loc})")
                # Show variables even when valid
                variables = prompt.extract_variables()
                if variables:
                    console.print(f"  Variables: {', '.join(variables)}")
    
    return valid_count, error_count, results
