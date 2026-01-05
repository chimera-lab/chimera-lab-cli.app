"""CLI exception hierarchy for chimera-lab.

Provides structured exceptions for different types of CLI errors
with proper exit codes and user-friendly error messages.
"""

from typing import Optional


class CLIError(Exception):
    """Base exception for all CLI errors.
    
    All CLI errors inherit from this class and can specify an exit code
    for the application.
    
    Attributes:
        exit_code: Exit code to return when this error is raised (default: 1)
        hint: Optional hint to help user resolve the error
    """
    
    exit_code: int = 1
    
    def __init__(self, message: str, hint: Optional[str] = None):
        """Initialize CLI error.
        
        Args:
            message: Error message to display
            hint: Optional hint for resolving the error
        """
        self.message = message
        self.hint = hint
        super().__init__(message)
    
    def __str__(self) -> str:
        """Return formatted error message."""
        if self.hint:
            return f"{self.message}\n\nHint: {self.hint}"
        return self.message


class PathNotFoundError(CLIError):
    """Raised when a required path (org root, repo root) cannot be found.
    
    Examples:
        - Organization root not found
        - Repository root not found
        - Configuration directory missing
    """
    
    def __init__(self, message: str, hint: Optional[str] = None):
        """Initialize path not found error.
        
        Args:
            message: Error message describing what path was not found
            hint: Optional hint (defaults to suggesting environment variable)
        """
        if hint is None:
            hint = "Try setting CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab directory"
        super().__init__(message, hint)


class ConfigError(CLIError):
    """Raised when configuration loading, saving, or validation fails.
    
    Examples:
        - Missing configuration file
        - Invalid JSON in configuration
        - Schema validation failure
        - Configuration permission errors
    """
    pass


class ValidationError(CLIError):
    """Raised when data validation fails.
    
    Examples:
        - Invalid issue/milestone/label data
        - Missing required fields in metadata
        - Type mismatches in structured data
    """
    pass


class GitOperationError(CLIError):
    """Raised when git operations fail.
    
    Examples:
        - Git command execution failure
        - Not a git repository
        - Submodule operation failure
        - Remote operation failure
    """
    pass


class GitHubAPIError(CLIError):
    """Raised when GitHub API operations fail.
    
    Examples:
        - API request failures
        - Authentication errors
        - Rate limiting issues
        - Network connectivity problems
    """
    pass


class RateLimitError(GitHubAPIError):
    """Raised when GitHub API rate limit is exceeded.
    
    This is a specialized GitHub API error for rate limiting scenarios
    that may require specific handling (waiting, retry logic, etc.).
    """
    pass


class AuthenticationError(GitHubAPIError):
    """Raised when GitHub API authentication fails.
    
    Examples:
        - Invalid or expired token
        - Insufficient permissions
        - Token not provided
    """
    pass


class TemplateError(CLIError):
    """Raised when template operations fail.
    
    Examples:
        - Template not found
        - Template structure invalid
        - Template application failure
    """
    pass


class FileOperationError(CLIError):
    """Raised when file operations fail.
    
    Examples:
        - File not found
        - Permission denied
        - Invalid file format
    """
    pass
