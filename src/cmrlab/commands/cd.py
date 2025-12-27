"""CD command for navigating repositories."""

from typing import List
from pathlib import Path

import typer
from rich.console import Console

from cmrlab.core.walker import Walker
from cmrlab.types.repository import RepoModel
from cmrlab.utils.console import require_org_path, select_with_preview

console = Console()
cd = typer.Typer(
    name="cd",
    help="Navigate to repositories",
)


def fuzzy_search(query: str, repos: List[RepoModel]) -> List[RepoModel]:
    """Search repositories by name with fuzzy matching.
    
    Args:
        query: Search query
        repos: List of repositories
        
    Returns:
        List of matching repositories
    """
    query_lower = query.lower()
    matches = []
    
    # Exact matches first
    for repo in repos:
        if repo.name.lower() == query_lower:
            return [repo]
    
    # Contains matches
    for repo in repos:
        if query_lower in repo.name.lower():
            matches.append(repo)
    
    # Partial matches (any word starts with query)
    if not matches:
        for repo in repos:
            words = repo.name.lower().split('-')
            if any(word.startswith(query_lower) for word in words):
                matches.append(repo)
    
    return matches


@cd.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    target: str = typer.Argument(..., help="Repository name or path to navigate to"),
) -> None:
    """Navigate to a repository within the organization.
    
    This command outputs the path to stdout. To actually change directory,
    you need a shell wrapper function.
    
    Installation (add to ~/.bashrc or ~/.zshrc):
        cmr() {
            if [ "$1" = "cd" ]; then
                local dest=$(command cmr cd "${@:2}")
                if [ -n "$dest" ] && [ -d "$dest" ]; then
                    builtin cd "$dest" || return 1
                fi
            else
                command cmr "$@"
            fi
        }
    
    After installation, use:
        cmr cd chimera-lab-cli.app    # Changes directory
        cmr cd cli                    # Fuzzy search
        cmr cd template.topic         # Navigate to template
    
    Without wrapper:
        cd $(cmr cd repository-name)  # Manual command substitution
    """
    # Get organization path
    org_path = require_org_path()
    
    # Special cases
    if target in ["org", ".", "root"]:
        print(org_path)
        return
    
    # Get all repositories
    repos = Walker.get_repos()
    if not repos:
        console.print("[red]Error:[/red] No repositories found")
        raise typer.Exit(1)
    
    # Search for matching repositories
    matches = fuzzy_search(target, repos)
    
    if not matches:
        console.print(f"[red]Error:[/red] No repository found matching '{target}'", style="bold red")
        console.print("\n[yellow]Tip:[/yellow] Use [cyan]cmr org list[/cyan] to see all repositories")
        raise typer.Exit(1)
    
    if len(matches) == 1:
        # Single match - print path
        print(matches[0].path)
        return
    
    # Interactive selection with arrow keys
    try:
        items = [
            {
                "title": f"{repo.name} ({repo.parent or 'root'}) - {repo.template}",
                "value": repo.path
            }
            for repo in matches
        ]
        
        selected_path = select_with_preview(
            f"Multiple repositories found matching '{target}'. Select one:",
            items
        )
        
        if selected_path is None:
            # User cancelled with Ctrl+C
            console.print("\n[yellow]Cancelled[/yellow]")
            raise typer.Exit(130)
        
        # Print selected path
        print(selected_path)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled[/yellow]")
        raise typer.Exit(130)
