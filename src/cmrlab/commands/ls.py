"""File listing command - lists files categorized by documentation status."""

from pathlib import Path
from typing import Any, List, Tuple
import typer
import subprocess
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns

from cmrlab.utils.console import console
from cmrlab.utils.patterns import get_doc_patterns


def _get_git_submodules(path: Path) -> List[Tuple[str, str, str]]:
    """Get git submodules that are directly in the given path.
    
    Only returns submodules whose path matches the current directory,
    not submodules in subdirectories or parent directories.
    
    Returns:
        List of tuples: (submodule_path, commit_hash, status)
    """
    submodules = []
    
    # Find the git repository root by walking up the directory tree
    git_root = path
    while git_root.parent != git_root:  # Stop at filesystem root
        if (git_root / ".git").exists():
            break
        git_root = git_root.parent
    
    # Check if we found a git repository
    gitmodules_file = git_root / ".gitmodules"
    if not (git_root / ".git").exists() or not gitmodules_file.exists():
        return submodules
    
    try:
        # Get submodule status from git root
        result = subprocess.run(
            ["git", "submodule", "status"],
            cwd=git_root,
            capture_output=True,
            text=True,
            check=True
        )
        
        for line in result.stdout.strip().split('\n'):
            if line.strip():
                # Parse git submodule status output
                # Format: [status_char]commit_hash path (tag/branch)
                parts = line.strip().split()
                if len(parts) >= 2:
                    status_char = line[0] if line[0] in [' ', '-', '+', 'U'] else ' '
                    commit_hash = parts[0].lstrip('-+U ')
                    submodule_relative_path = parts[1]
                    
                    # Convert submodule path to absolute path
                    submodule_abs_path = git_root / submodule_relative_path
                    
                    # Only include submodules that are directly in the current path
                    # Check if the submodule's parent directory matches our current path
                    if submodule_abs_path.parent.resolve() == path.resolve():
                        status = {
                            ' ': 'clean',
                            '-': 'not initialized',
                            '+': 'modified',
                            'U': 'conflicts'
                        }.get(status_char, 'unknown')
                        
                        submodules.append((submodule_abs_path.name, commit_hash[:8], status))
                    
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Git not available or not a git repo
        pass
    
    return submodules


class Ls(typer.Typer):
    """List files in current directory categorized by type."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        @self.callback(invoke_without_command=True)
        def default(
            path: Path = typer.Argument(
                Path.cwd(),
                help="Directory to list (default: current directory)"
            ),
            all: bool = typer.Option(
                False, "--all", "-a",
                help="Show hidden files"
            ),
            include_github: bool = typer.Option(
                False, "--include-github",
                help="Include .github patterns in documentation"
            ),
            include_docs: bool = typer.Option(
                True, "--include-docs/--no-docs",
                help="Show documentation files table"
            ),
            include_files: bool = typer.Option(
                True, "--include-files/--no-files",
                help="Show other files table"
            ),
            include_folders: bool = typer.Option(
                True, "--include-folders/--no-folders",
                help="Show folders table"
            ),
            include_submodules: bool = typer.Option(
                True, "--include-submodules/--no-submodules",
                help="Show git submodules table"
            ),
            size: bool = typer.Option(
                False, "--size", "-s",
                help="Show file sizes"
            )
        ) -> None:  # type: ignore[reportUnusedFunction]
            """List files categorized as documentation or non-documentation.
            
            Shows two panels:
            - Documentation files: Markdown, LICENSE, README, etc.
            - Non-documentation files: Source code, configs, etc.
            
            Uses repository's configured patterns from settings.json if available.
            
            Examples:
                cmr ls                    # List current directory
                cmr ls /path/to/repo     # List specific directory
                cmr ls --all             # Include hidden files
                cmr ls --include-github  # Include .github files in docs
            """
            if not path.exists():
                console.print(f"[bold red]Error:[/bold red] Path does not exist: {path}")
                raise typer.Exit(1)
            
            if not path.is_dir():
                console.print(f"[bold red]Error:[/bold red] Not a directory: {path}")
                raise typer.Exit(1)
            
            # Get documentation patterns from repository settings
            doc_patterns = get_doc_patterns(path, include_github=include_github)
            
            # Collect files and folders
            doc_files: List[Path] = []
            other_files: List[Path] = []
            folders: List[Path] = []
            
            # Get git submodules
            submodules = _get_git_submodules(path)
            
            try:
                for item in path.iterdir():
                    # Skip hidden files unless --all
                    if not all and item.name.startswith('.'):
                        continue
                    
                    # Separate folders from files
                    if item.is_dir():
                        folders.append(item)
                        continue
                    elif not item.is_file():
                        continue
                    
                    # Check if file matches documentation patterns
                    is_doc = False
                    for pattern in doc_patterns:
                        if item.match(pattern):
                            is_doc = True
                            break
                    
                    if is_doc:
                        doc_files.append(item)
                    else:
                        other_files.append(item)
            except PermissionError:
                console.print(f"[bold red]Error:[/bold red] Permission denied: {path}")
                raise typer.Exit(1)
            
            # Sort all lists
            doc_files.sort()
            other_files.sort()
            folders.sort()
            
            # Filter out folders that are submodules to avoid duplication
            if submodules:
                # Get submodule folder names
                submodule_names = {submodule_path for submodule_path, _, _ in submodules}
                # Filter folders that are not submodules
                folders = [folder for folder in folders if folder.name not in submodule_names]
            
            # Display results using compact tables
            # Create tables for each category
            tables = []
            
            # Docs table
            if include_docs:
                docs_table = Table(title="[bold cyan]Docs[/bold cyan]", show_header=False, box=None)
                docs_table.add_column("", style="cyan", no_wrap=True)
                if size:
                    docs_table.add_column("", style="dim", justify="right")
                
                if doc_files:
                    for file in doc_files:
                        if size:
                            file_size = _format_size(file.stat().st_size)
                            docs_table.add_row(file.name, f"({file_size})")
                        else:
                            docs_table.add_row(file.name, "")
                else:
                    docs_table.add_row("[dim]No documentation files[/dim]", "")
                
                tables.append(docs_table)
            
            # Files table
            if include_files:
                files_table = Table(title="[bold magenta]Files[/bold magenta]", show_header=False, box=None)
                files_table.add_column("", style="magenta", no_wrap=True)
                if size:
                    files_table.add_column("", style="dim", justify="right")
                
                if other_files:
                    for file in other_files:
                        if size:
                            file_size = _format_size(file.stat().st_size)
                            files_table.add_row(file.name, f"({file_size})")
                        else:
                            files_table.add_row(file.name, "")
                else:
                    files_table.add_row("[dim]No other files[/dim]", "")
                
                tables.append(files_table)
            
            # Folders table
            if include_folders:
                folders_table = Table(title="[bold yellow]Folders[/bold yellow]", show_header=False, box=None)
                folders_table.add_column("", style="yellow", no_wrap=True)
                folders_table.add_column("", style="dim", justify="right")
                
                if folders:
                    for folder in folders:
                        # Count items in folder for summary
                        try:
                            item_count = len(list(folder.iterdir()))
                            folders_table.add_row(f"{folder.name}/", f"({item_count} items)")
                        except (PermissionError, OSError):
                            folders_table.add_row(f"{folder.name}/", "(access denied)")
                else:
                    folders_table.add_row("[dim]No folders[/dim]", "")
                
                tables.append(folders_table)
            
            # Submodules table
            if include_submodules and submodules:
                submodules_table = Table(title="[bold green]Submodules[/bold green]", show_header=False, box=None)
                submodules_table.add_column("", style="green", no_wrap=True)
                submodules_table.add_column("", style="dim", justify="right")
                
                for submodule_path, commit_hash, status in submodules:
                    status_style = {
                        'clean': 'green',
                        'not initialized': 'red', 
                        'modified': 'yellow',
                        'conflicts': 'bold red'
                    }.get(status, 'white')
                    
                    submodules_table.add_row(
                        f"{submodule_path}/",
                        f"[{status_style}]{status}[/{status_style}] ({commit_hash})"
                    )
                
                tables.append(submodules_table)
            
            # Display tables side by side (only if there are tables to show)
            if tables:
                from rich.columns import Columns
                console.print(Columns(tables, equal=False, expand=False, padding=(0, 1)))
            else:
                console.print("[dim]No content to display with current options[/dim]")
            
            # Compact summary
            total_doc_size = sum(f.stat().st_size for f in doc_files)
            total_other_size = sum(f.stat().st_size for f in other_files)
            
            summary_parts = []
            
            if include_docs:
                if size:
                    summary_parts.append(f"{len(doc_files)} docs ({_format_size(total_doc_size)})")
                else:
                    summary_parts.append(f"{len(doc_files)} docs")
            
            if include_files:
                if size:
                    summary_parts.append(f"{len(other_files)} files ({_format_size(total_other_size)})")
                else:
                    summary_parts.append(f"{len(other_files)} files")
            
            if include_folders:
                summary_parts.append(f"{len(folders)} folders")
            
            if include_submodules and submodules:
                summary_parts.append(f"{len(submodules)} submodules")
            
            if summary_parts:
                console.print(f"[bold]Summary:[/bold] {' | '.join(summary_parts)}")


def _format_size(size: int) -> str:
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


ls = Ls(
    name="ls",
    help="List files categorized by documentation status",
    invoke_without_command=True,
    no_args_is_help=False
)
