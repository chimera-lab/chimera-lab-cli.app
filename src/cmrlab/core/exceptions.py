"""Enhanced exceptions for structured error handling in chimera-lab-cli.

This module provides structured exceptions that replace generic Exception handling
throughout the codebase, enabling better error messages and user guidance.

REFACTORING (2026): This module addresses inconsistent error patterns:
- 20+ commands using direct typer.Exit with inconsistent formatting
- 10+ commands using print_error() helper with manual exit codes  
- Generic Exception handlers with unclear error messages

Impact: Consistent error handling with structured exceptions.
Benefits: User-friendly hints, proper exit codes, emoji support,
automatic formatting through CLI error handlers.

Per REFACTORING_ANALYSIS.md Area 6: Error Handling Pattern Unification
"""

from typing import Optional


class ChimeraLabError(Exception):
    """Base exception for all chimera-lab-cli errors.
    
    Provides structured error handling with hints and error codes.
    """
    
    def __init__(
        self, 
        message: str, 
        hint: Optional[str] = None,
        error_code: int = 1
    ):
        """Initialize structured error.
        
        Args:
            message: Primary error message
            hint: Optional hint for user guidance
            error_code: Exit code for CLI commands
        """
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.error_code = error_code
    
    def __str__(self) -> str:
        """Return formatted error message."""
        if self.hint:
            return f"{self.message}\nHint: {self.hint}"
        return self.message


class ConfigError(ChimeraLabError):
    """Raised when configuration files are missing, invalid, or malformed.
    
    Common scenarios:
    - Missing .chimera-lab/meta.json
    - Invalid JSON format
    - Missing required configuration fields
    - Environment variables not set
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        super().__init__(message, hint, error_code=1)


class GitOperationError(ChimeraLabError):
    """Raised when Git operations fail or repository state is invalid.
    
    Common scenarios:
    - Not in a Git repository
    - Git commands fail to execute
    - Repository in invalid state (no remotes, uncommitted changes)
    - Submodule operations fail
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        super().__init__(message, hint, error_code=1)


class GitHubAPIError(ChimeraLabError):
    """Raised when GitHub API operations fail.
    
    Common scenarios:
    - Authentication failures
    - Rate limiting
    - Network errors
    - API endpoint not found
    - Invalid API responses
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        super().__init__(message, hint, error_code=1)


class ValidationError(ChimeraLabError):
    """Raised when input validation fails.
    
    Common scenarios:
    - Invalid command arguments
    - Missing required parameters
    - Path validation failures
    - Template validation errors
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        super().__init__(message, hint, error_code=1)


class PathNotFoundError(ChimeraLabError):
    """Raised when required paths or files are not found.
    
    Common scenarios:
    - Repository root not found
    - Organization path not set
    - Template files missing
    - Configuration directories missing
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        super().__init__(message, hint, error_code=1)
