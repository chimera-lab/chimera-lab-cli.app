"""Error display utilities for consistent CLI error handling.

Provides Rich-formatted error messages with emoji support and a decorator
for automatic error handling in Typer commands.
"""

from functools import wraps
from typing import Callable, Optional

import typer

from cmrlab.exceptions import CLIError
from cmrlab.utils.console import console


def print_error(message: str, hint: Optional[str] = None) -> None:
    """Print error message with consistent formatting.
    
    Args:
        message: The error message to display
        hint: Optional hint for resolving the error
    """
    console.print(f"[bold red]:cross_mark: Error:[/bold red] {message}")
    if hint:
        console.print(f"[dim]:bulb: Hint:[/dim] {hint}")


def print_warning(message: str, hint: Optional[str] = None) -> None:
    """Print warning message with consistent formatting.
    
    Args:
        message: The warning message to display
        hint: Optional additional context
    """
    console.print(f"[yellow]:warning: Warning:[/yellow] {message}")
    if hint:
        console.print(f"[dim]:information: Info:[/dim] {hint}")


def print_success(message: str) -> None:
    """Print success message with consistent formatting.
    
    Args:
        message: The success message to display
    """
    console.print(f"[bold green]:check_mark: Success:[/bold green] {message}")


def handle_cli_error(error: CLIError) -> None:
    """Handle CLIError by printing formatted message and exiting.
    
    Args:
        error: The CLIError to handle
    """
    from cmrlab.exceptions import GitHubAPIError, RateLimitError, AuthenticationError
    
    # Special handling for GitHub API errors
    if isinstance(error, RateLimitError):
        print_error(
            str(error), 
            "Wait for rate limit reset or use a different GitHub token"
        )
    elif isinstance(error, AuthenticationError):
        print_error(
            str(error),
            "Check CHIMERA_LAB_CLI_GITHUB_API environment variable"
        )
    elif isinstance(error, GitHubAPIError):
        print_error(
            str(error),
            "Check GitHub API status and network connectivity"
        )
    else:
        print_error(str(error), error.hint)
    
    raise typer.Exit(error.exit_code)


def cli_error_handler(func: Callable) -> Callable:
    """Decorator that catches CLIError exceptions and converts them to proper output.
    
    This decorator wraps Typer command functions to automatically handle CLIError
    exceptions, displaying them with consistent formatting and exiting with the
    appropriate exit code.
    
    Example:
        @app.command()
        @cli_error_handler
        def my_command(arg: str):
            if not arg:
                raise ValidationError("Argument cannot be empty")
            # ... command logic
    
    Args:
        func: The Typer command function to wrap
        
    Returns:
        Wrapped function with error handling
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except CLIError as e:
            handle_cli_error(e)
        except Exception as e:
            # Catch unexpected exceptions and wrap them
            print_error(
                f"Unexpected error: {e}",
                hint="This is likely a bug. Please report it."
            )
            raise typer.Exit(1)
    
    return wrapper
