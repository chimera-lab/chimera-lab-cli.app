"""Command utilities for common patterns across CLI commands."""

from pathlib import Path
from typing import Optional, Callable, Any
import typer
from cmrlab.utils.console import console


def require_repo_path(path: Optional[Path] = None) -> Path:
    """Require repository path with standard error handling.
    
    Args:
        path: Optional path to validate. If None, tries to find repo root.
        
    Returns:
        Validated Path to repository root
        
    Raises:
        typer.Exit: If repository path cannot be determined
    """
    if path is None:
        from cmrlab.commands.repo import find_repo_root
        path = find_repo_root()
    
    if path is None:
        console.print(
            "[bold red]Error:[/bold red] Could not determine repository path. "
            "Run from within a repository or specify --repo-path"
        )
        raise typer.Exit(1)
    
    return path


def handle_command_error(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator for standardized command error handling.
    
    Wraps command functions to catch common exceptions and format error messages
    consistently across all CLI commands.
    
    Args:
        func: Command function to wrap
        
    Returns:
        Wrapped function with error handling
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SystemExit:
            # Re-raise SystemExit without modification (from require_repo_path)
            raise
        except FileNotFoundError as e:
            console.print(f"[bold red]Error:[/bold red] File not found: {e}")
            raise typer.Exit(1)
        except ValueError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            raise typer.Exit(1)
        except Exception as e:
            console.print(f"[bold red]Unexpected error:[/bold red] {e}")
            raise typer.Exit(1)
    
    return wrapper


def format_error_message(message: str) -> str:
    """Standardize error message formatting.
    
    Args:
        message: Error message text
        
    Returns:
        Formatted error message with consistent styling
    """
    return f"[bold red]Error:[/bold red] {message}"


def format_warning_message(message: str) -> str:
    """Standardize warning message formatting.
    
    Args:
        message: Warning message text
        
    Returns:
        Formatted warning message with consistent styling
    """
    return f"[yellow]Warning:[/yellow] {message}"


def format_success_message(message: str) -> str:
    """Standardize success message formatting.
    
    Args:
        message: Success message text
        
    Returns:
        Formatted success message with consistent styling
    """
    return f"[bold green]Success:[/bold green] {message}"


def format_info_message(message: str) -> str:
    """Standardize info message formatting.
    
    Args:
        message: Info message text
        
    Returns:
        Formatted info message with consistent styling
    """
    return f"[blue]Info:[/blue] {message}"
