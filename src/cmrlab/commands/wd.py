"""Working directory command - unified cd and cwd functionality."""

from typing import List, Any, Optional
from pathlib import Path

import typer

from cmrlab.core.path_resolver import PathResolver, Walker
from cmrlab.core.command_utils import format_error_message, handle_command_error
from cmrlab.types.repository import RepoModel
from cmrlab.utils.console import require_org_path, select_with_preview, filter_repos_by_pattern, console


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


class Wd(typer.Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback(invoke_without_command=True)
        def default(
            ctx: typer.Context,
            target: Optional[str] = typer.Argument(None, help="Repository name to navigate to (optional)")
        ) -> None: #type: ignore[reportUnusedFunction]
            """Display or navigate to working directory paths.
            
            Without arguments: Shows current organization path
            With target: Navigates to repository (prints path)
            
            Examples:
                cmr utils wd                  # Show current org path
                cmr utils wd org              # Show current org path (explicit)
                cmr utils wd repo             # Show current repo path
                cmr utils wd cli              # Navigate to matching repo (fuzzy)
                cmr utils wd chimera-lab-cli.app  # Navigate to exact repo
            
            Note: wd is now part of the utils/ command group.
            """
            if target is None:
                # No argument - show org path
                org_path = Walker.get_org_path()
                if not org_path:
                    Console(stderr=True).print("[red]Error:[/red] Unable to find organization path")
                    raise typer.Exit(1)
                print(org_path)
                return
            
            # Handle special keywords
            if target == "org":
                org_path = Walker.get_org_path()
                if not org_path:
                    Console(stderr=True).print("[red]Error:[/red] Unable to find organization path")
                    raise typer.Exit(1)
                print(org_path)
                return
            
            if target == "repo":
                repo_path = Walker.get_repo_path()
                if not repo_path:
                    Console(stderr=True).print("[red]Error:[/red] Unable to find repository path")
                    raise typer.Exit(1)
                print(repo_path)
                return
            
            # Navigate to repository
            self._navigate_to_repo(target)
        
        @self.command()
        def org() -> None: #type: ignore[reportUnusedFunction]
            """Display path of the current working organization."""
            org_path = Walker.get_org_path()
            if not org_path:
                Console(stderr=True).print("[red]Error:[/red] Unable to find organization path")
                raise typer.Exit(1)
            print(org_path)
        
        @self.command()
        def repo() -> None: #type: ignore[reportUnusedFunction]
            """Display path of the current working repository."""
            repo_path = Walker.get_repo_path()
            if not repo_path:
                Console(stderr=True).print("[red]Error:[/red] Unable to find repository path")
                raise typer.Exit(1)
            print(repo_path)
    
    def _navigate_to_repo(self, target: str) -> None:
        """Navigate to a repository by name.
        
        Args:
            target: Repository name or search query
        """
        # Get organization path
        org_path = require_org_path()
        
        # Special case: root/org
        if target in [".", "root"]:
            print(org_path)
            return
        
        # Get all repositories
        repos = Walker.get_repos()
        if not repos:
            console.print("[red]Error:[/red] No repositories found")
            raise typer.Exit(1)
        
        # Search for matching repositories
        # If target looks like a filter pattern (suffix or glob), use pattern filter
        pattern_chars = set("*?[")
        if target.startswith(".") or any(ch in target for ch in pattern_chars):
            matches = filter_repos_by_pattern(repos, target)
        else:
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


wd = Wd(
    name="wd",
    help="Display or navigate to working directory paths",
    invoke_without_command=True,
)
