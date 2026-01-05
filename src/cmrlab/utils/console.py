"""Utility functions shared across CLI commands."""

from pathlib import Path
from json import loads, dumps
from typing import Optional, Dict, Any, List
import typer
import questionary
from rich.console import Console as RichConsole
from cmrlab.utils.emoji import normalize_shortcodes_to_emoji
from cmrlab.core.metadata import load_repo_metadata as _load_repo_metadata, get_template_from_metadata as _get_template_from_metadata


class ConsoleWithEmojiSupport(RichConsole):
    """Extended Rich Console that converts emoji shortcodes to native emojis.
    
    This wrapper automatically converts emoji shortcodes (e.g., :check_mark:)
    to native emoji characters when printing, ensuring consistent emoji rendering
    across the CLI regardless of terminal support.
    """
    
    def print(self, *args, **kwargs) -> None:
        """Print with automatic emoji shortcode conversion.
        
        All arguments are scanned for emoji shortcodes and converted
        to native emoji characters before printing.
        """
        # Convert all string arguments
        converted_args = []
        for arg in args:
            if isinstance(arg, str):
                converted_args.append(normalize_shortcodes_to_emoji(arg))
            else:
                converted_args.append(arg)
        
        # Call parent print with converted args
        super().print(*converted_args, **kwargs)


console = ConsoleWithEmojiSupport()

# Questionary style configuration for consistent UI
QUESTIONARY_STYLE = questionary.Style([
    ('qmark', 'fg:#673ab7 bold'),
    ('question', 'bold'),
    ('answer', 'fg:#2196f3 bold'),
    ('pointer', 'fg:#673ab7 bold'),
    ('highlighted', 'fg:#673ab7 bold'),
    ('selected', 'fg:#2196f3'),
])


def require_org_path(error_message: Optional[str] = None) -> str:
    """Get organization path or exit with error.
    
    Args:
        error_message: Custom error message (optional)
        
    Returns:
        Organization path string
        
    Raises:
        typer.Exit: If organization path not found
    """
    from cmrlab.core.path_resolver import PathResolver
    
    org_path = PathResolver.get_org_path()
    if not org_path:
        msg = error_message or (
            "Unable to locate organization path. "
            "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
        )
        console.print(f"[bold red]Error:[/bold red] {msg}")
        raise typer.Exit(1)
    
    return org_path


def require_repo_path(error_message: Optional[str] = None) -> str:
    """Get repository path or exit with error.
    
    Args:
        error_message: Custom error message (optional)
        
    Returns:
        Repository path string
        
    Raises:
        typer.Exit: If repository path not found
    """
    from cmrlab.core.path_resolver import PathResolver
    
    repo_path = PathResolver.get_repo_path()
    if not repo_path:
        msg = error_message or "Not in a repository"
        console.print(f"[bold red]Error:[/bold red] {msg}")
        raise typer.Exit(1)
    
    return repo_path


def load_json_file(file_path: Path, error_message: Optional[str] = None) -> Dict[str, Any]:
    """Load JSON file or exit with error.
    
    Args:
        file_path: Path to JSON file
        error_message: Custom error message (optional)
        
    Returns:
        Parsed JSON as dictionary
        
    Raises:
        typer.Exit: If file doesn't exist or invalid JSON
    """
    if not file_path.exists():
        msg = error_message or f"File not found: {file_path}"
        console.print(f"[bold red]Error:[/bold red] {msg}")
        raise typer.Exit(1)
    
    try:
        return loads(file_path.read_text())
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] Invalid JSON in {file_path}: {e}")
        raise typer.Exit(1)


def save_json_file(file_path: Path, data: Dict[str, Any], indent: int = 2) -> None:
    """Save data to JSON file.
    
    Args:
        file_path: Path to save JSON file
        data: Data to serialize
        indent: JSON indentation level
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(dumps(data, indent=indent))


from cmrlab.core.metadata import load_repo_metadata as _load_repo_metadata

def load_repo_metadata(repo_path: Path) -> Dict[str, Any]:
    """Load repository metadata from .chimera-lab/meta.json.
    
    Deprecated: Use cmrlab.core.metadata.load_repo_metadata directly.
    This wrapper maintains backward compatibility for strict behavior.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Metadata dictionary
        
    Raises:
        typer.Exit: If metadata file not found or invalid
    """
    try:
        result = _load_repo_metadata(repo_path, strict=True)
        return result or {}
    except Exception as e:
        # Convert ConfigError to typer.Exit for backward compatibility
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


def load_repo_settings(repo_path: Path) -> Dict[str, Any]:
    """Load repository settings from .chimera-lab/settings.json.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Settings dictionary, or empty dict if file doesn't exist
    """
    settings_file = repo_path / ".chimera-lab" / "settings.json"
    if settings_file.exists():
        try:
            return loads(settings_file.read_text())
        except Exception:
            return {}
    return {}


def get_template_from_metadata(repo_path: Path) -> str:
    """Get template name from repository metadata.
    
    Deprecated: Use cmrlab.core.metadata.get_template_from_metadata directly.
    This wrapper maintains backward compatibility for strict behavior.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Template name
        
    Raises:
        typer.Exit: If metadata missing or no template specified
    """
    try:
        result = _get_template_from_metadata(repo_path)
        if result is None:
            console.print("[bold red]Error:[/bold red] No template specified in meta.json")
            raise typer.Exit(1)
        return result
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


def filter_repos_by_pattern(repos, pattern: str):
    """Filter repositories by suffix or glob pattern.
    
    Args:
        repos: List of RepoModel instances
        pattern: Filter pattern (.suffix or glob like cli*)
        
    Returns:
        Filtered list of repositories
    """
    if pattern.startswith("."):
        # Filter by suffix
        return [r for r in repos if r.name.endswith(pattern)]
    else:
        # Filter by glob pattern
        import fnmatch
        return [r for r in repos if fnmatch.fnmatch(r.name, pattern)]


def print_error(message: str, exit_code: int = 1) -> None:
    """Print error message and exit.
    
    Args:
        message: Error message
        exit_code: Exit code (default: 1)
    """
    console.print(f"[bold red]Error:[/bold red] {message}")
    raise typer.Exit(exit_code)


def print_success(message: str) -> None:
    """Print success message.
    
    Args:
        message: Success message
    """
    console.print(f"[bold green]Success![/bold green] {message}")


def print_warning(message: str) -> None:
    """Print warning message.
    
    Args:
        message: Warning message
    """
    console.print(f"[yellow]Warning:[/yellow] {message}")


def print_info(message: str) -> None:
    """Print info message.
    
    Args:
        message: Info message
    """
    console.print(f"[cyan]Info:[/cyan] {message}")


def select_from_list(
    question: str,
    choices: List[str],
    allow_cancel: bool = True
) -> Optional[str]:
    """Interactive selection from a list with arrow keys.
    
    Args:
        question: Question to display
        choices: List of options (can be strings or questionary.Choice objects)
        allow_cancel: Allow user to cancel with Ctrl+C
        
    Returns:
        Selected choice or None if cancelled
    """
    selected = questionary.select(
        question,
        choices=choices,
        style=QUESTIONARY_STYLE
    ).ask()
    
    if selected is None and not allow_cancel:
        print_error("Selection required", exit_code=1)
    
    return selected


def select_with_preview(
    question: str,
    items: List[Dict[str, str]],
    title_key: str = "title",
    value_key: str = "value",
    allow_cancel: bool = True
) -> Optional[str]:
    """Interactive selection with preview using questionary.Choice.
    
    Args:
        question: Question to display
        items: List of dicts with title and value keys
        title_key: Key for display title
        value_key: Key for return value
        allow_cancel: Allow user to cancel with Ctrl+C
        
    Returns:
        Selected value or None if cancelled
        
    Example:
        items = [
            {"title": "repo1 (root) - topic.template", "value": "/path/to/repo1"},
            {"title": "repo2 (parent) - app.template", "value": "/path/to/repo2"}
        ]
        path = select_with_preview("Select repo:", items)
    """
    choices = [
        questionary.Choice(title=item[title_key], value=item[value_key])
        for item in items
    ]
    
    selected = questionary.select(
        question,
        choices=choices,
        style=QUESTIONARY_STYLE
    ).ask()
    
    if selected is None and not allow_cancel:
        print_error("Selection required", exit_code=1)
    
    return selected


def get_chimera_lab_dir(repo_path: Path) -> Path:
    """Get .chimera-lab directory path for a repository.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Path to .chimera-lab directory
    """
    return repo_path / ".chimera-lab"


def ensure_chimera_lab_dir(repo_path: Path) -> Path:
    """Ensure .chimera-lab directory exists and return its path.
    
    Args:
        repo_path: Path to repository root
        
    Returns:
        Path to .chimera-lab directory
    """
    chimera_lab_dir = get_chimera_lab_dir(repo_path)
    chimera_lab_dir.mkdir(parents=True, exist_ok=True)
    return chimera_lab_dir


def get_chimera_lab_file(repo_path: Path, filename: str) -> Path:
    """Get path to a file in .chimera-lab directory.
    
    Args:
        repo_path: Path to repository root
        filename: Name of file (e.g., 'meta.json', 'settings.json')
        
    Returns:
        Path to file in .chimera-lab directory
    """
    return get_chimera_lab_dir(repo_path) / filename
