"""Variable substitution models for documentation and template formatting.

Provides typed models for variable resolution and substitution:
- Variable syntax: {org.value}, {repo.value}, {this-repo.value}
- Nested path support: {org.contact_email}, {repo.description}
- Validation for missing variables
- Conditional rendering support
- Preview/dry-run mode

Architecture:
- VariableContext: Container for org and repo configs
- Variable: Parsed variable with path resolution
- SubstitutionResult: Result of substitution operation
- ValidationResult: Result of variable validation

Usage:
    context = VariableContext.from_configs(org_config, repo_config)
    result = context.substitute("Welcome to {org.org_name}!")
"""

from __future__ import annotations

import re
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ============================================================================
# Variable Syntax
# ============================================================================


class VariableScope(str, Enum):
    """Scope of a variable reference.
    
    Scopes:
        - org: Organization-level value from org config
        - repo: Repository-level value from repo config (with org fallback)
        - this_repo: Repository-specific value (no org fallback)
        - env: Environment variable
    """

    ORG = "org"
    REPO = "repo"
    THIS_REPO = "this-repo"
    ENV = "env"


class VariableFormat(str, Enum):
    """Output format for variable values.
    
    Formats:
        - raw: No formatting (default)
        - upper: Convert to uppercase
        - lower: Convert to lowercase
        - title: Convert to title case
        - capitalize: Capitalize first letter
    """

    RAW = "raw"
    UPPER = "upper"
    LOWER = "lower"
    TITLE = "title"
    CAPITALIZE = "capitalize"


# ============================================================================
# Variable Model
# ============================================================================


class Variable(BaseModel):
    """Parsed variable with scope, path, and format.
    
    Syntax:
        {scope.path.to.value}
        {scope.path.to.value:format}
        {scope.path.to.value|default_value}
        {scope.path.to.value:format|default_value}
    
    Examples:
        {org.org_name}
        {org.contact_email:lower}
        {repo.description}
        {repo.version|1.0.0}
        {this-repo.custom_field:upper|DEFAULT}
    """

    model_config = ConfigDict(extra="ignore")

    # Raw variable text (including braces)
    raw: str = Field(
        description="Original variable text including braces"
    )

    # Parsed components
    scope: VariableScope = Field(
        description="Variable scope (org/repo/this-repo/env)"
    )
    path: str = Field(
        description="Dot-separated path to value (e.g., 'contact_email')"
    )
    format: VariableFormat = Field(
        default=VariableFormat.RAW,
        description="Output format for value"
    )
    default: Optional[str] = Field(
        default=None,
        description="Default value if variable not found"
    )

    # Position in source text
    start_pos: int = Field(
        default=0,
        description="Start position in source text",
        ge=0
    )
    end_pos: int = Field(
        default=0,
        description="End position in source text",
        ge=0
    )

    @classmethod
    def parse(cls, match: re.Match[str]) -> Variable:
        """Parse variable from regex match.
        
        Args:
            match: Regex match object
            
        Returns:
            Parsed Variable instance
            
        Raises:
            ValueError: If variable syntax is invalid
        """
        raw_text = match.group(0)
        inner_text = match.group(1)  # Text inside braces
        
        # Split by pipe for default value
        parts = inner_text.split("|", 1)
        variable_part = parts[0]
        default_value = parts[1] if len(parts) > 1 else None
        
        # Split by colon for format
        parts = variable_part.split(":", 1)
        path_part = parts[0]
        format_str = parts[1] if len(parts) > 1 else "raw"
        
        # Split path into scope and path
        path_components = path_part.split(".", 1)
        if len(path_components) < 2:
            raise ValueError(
                f"Invalid variable syntax: {raw_text}. "
                f"Expected format: {{scope.path.to.value}}"
            )
        
        scope_str = path_components[0]
        path_str = path_components[1]
        
        # Validate scope
        try:
            scope = VariableScope(scope_str)
        except ValueError:
            raise ValueError(
                f"Invalid variable scope: {scope_str}. "
                f"Valid scopes: {', '.join(s.value for s in VariableScope)}"
            )
        
        # Validate format
        try:
            var_format = VariableFormat(format_str)
        except ValueError:
            raise ValueError(
                f"Invalid variable format: {format_str}. "
                f"Valid formats: {', '.join(f.value for f in VariableFormat)}"
            )
        
        return cls(
            raw=raw_text,
            scope=scope,
            path=path_str,
            format=var_format,
            default=default_value,
            start_pos=match.start(),
            end_pos=match.end()
        )

    def apply_format(self, value: str) -> str:
        """Apply format to value.
        
        Args:
            value: Value to format
            
        Returns:
            Formatted value
        """
        if self.format == VariableFormat.UPPER:
            return value.upper()
        elif self.format == VariableFormat.LOWER:
            return value.lower()
        elif self.format == VariableFormat.TITLE:
            return value.title()
        elif self.format == VariableFormat.CAPITALIZE:
            return value.capitalize()
        else:
            return value


# ============================================================================
# Variable Context
# ============================================================================


class VariableContext(BaseModel):
    """Context for resolving variables from org and repo configs.
    
    Provides variable resolution with proper fallback:
    - org.* → org config
    - repo.* → repo config (falls back to org if not found)
    - this-repo.* → repo config only (no fallback)
    - env.* → environment variables
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    # Configuration sources
    org_data: Dict[str, Any] = Field(
        description="Organization configuration as flat dict"
    )
    repo_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Repository configuration as flat dict"
    )
    env_data: Optional[Dict[str, str]] = Field(
        default=None,
        description="Environment variables"
    )

    # Variable syntax configuration
    variable_prefix: str = Field(
        default="{",
        description="Variable prefix (opening brace)"
    )
    variable_suffix: str = Field(
        default="}",
        description="Variable suffix (closing brace)"
    )

    @classmethod
    def from_configs(
        cls,
        org_config: Any,
        repo_config: Optional[Any] = None,
        env_data: Optional[Dict[str, str]] = None
    ) -> VariableContext:
        """Create context from config objects.
        
        Args:
            org_config: OrgConfig instance or dict
            repo_config: Optional RepoConfig instance or dict
            env_data: Optional environment variables dict
            
        Returns:
            VariableContext with flattened config data
        """
        # Flatten org config
        if hasattr(org_config, "model_dump"):
            org_dict = org_config.model_dump()
        else:
            org_dict = dict(org_config) if org_config else {}
        
        # Flatten repo config
        repo_dict = None
        if repo_config:
            if hasattr(repo_config, "model_dump"):
                repo_dict = repo_config.model_dump()
            else:
                repo_dict = dict(repo_config)
        
        return cls(
            org_data=cls._flatten_dict(org_dict),
            repo_data=cls._flatten_dict(repo_dict) if repo_dict else None,
            env_data=env_data
        )

    @staticmethod
    def _flatten_dict(
        data: Dict[str, Any],
        parent_key: str = "",
        sep: str = "."
    ) -> Dict[str, Any]:
        """Flatten nested dict to dot-notation keys.
        
        Example:
            {"a": {"b": {"c": 1}}} -> {"a.b.c": 1}
        
        Args:
            data: Dictionary to flatten
            parent_key: Parent key prefix
            sep: Separator for keys
            
        Returns:
            Flattened dictionary
        """
        items: List[Tuple[str, Any]] = []
        
        for key, value in data.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key
            
            if isinstance(value, dict):
                items.extend(
                    VariableContext._flatten_dict(value, new_key, sep).items()
                )
            elif isinstance(value, list):
                # Convert list to indexed dict
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        items.extend(
                            VariableContext._flatten_dict(
                                item, f"{new_key}.{i}", sep
                            ).items()
                        )
                    else:
                        items.append((f"{new_key}.{i}", item))
            else:
                items.append((new_key, value))
        
        return dict(items)

    def resolve(self, variable: Variable) -> Optional[str]:
        """Resolve variable to value.
        
        Args:
            variable: Variable to resolve
            
        Returns:
            Resolved value as string, or None if not found
        """
        value = None
        
        if variable.scope == VariableScope.ORG:
            # Resolve from org config
            value = self.org_data.get(variable.path)
        
        elif variable.scope == VariableScope.REPO:
            # Try repo config first, then org config (fallback)
            if self.repo_data:
                value = self.repo_data.get(variable.path)
            if value is None:
                value = self.org_data.get(variable.path)
        
        elif variable.scope == VariableScope.THIS_REPO:
            # Repo config only (no fallback)
            if self.repo_data:
                value = self.repo_data.get(variable.path)
        
        elif variable.scope == VariableScope.ENV:
            # Environment variable
            if self.env_data:
                value = self.env_data.get(variable.path)
        
        # Convert value to string
        if value is not None:
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif not isinstance(value, str):
                value = str(value)
        
        # Apply default if value not found
        if value is None and variable.default is not None:
            value = variable.default
        
        # Apply format if value found
        if value is not None:
            value = variable.apply_format(value)
        
        return value

    def get_regex_pattern(self) -> re.Pattern[str]:
        """Get regex pattern for finding variables.
        
        Returns:
            Compiled regex pattern
        """
        # Escape special regex characters in prefix/suffix
        prefix = re.escape(self.variable_prefix)
        suffix = re.escape(self.variable_suffix)
        
        # Pattern matches: {scope.path.to.value:format|default}
        # Captures everything inside braces
        pattern = f"{prefix}([^{suffix}]+){suffix}"
        return re.compile(pattern)


# ============================================================================
# Substitution Result
# ============================================================================


class SubstitutionResult(BaseModel):
    """Result of variable substitution operation.
    
    Provides information about variables found, resolved, and any errors.
    """

    model_config = ConfigDict(extra="ignore")

    success: bool = Field(
        description="Whether substitution completed successfully"
    )
    original_text: str = Field(
        description="Original text before substitution"
    )
    substituted_text: str = Field(
        description="Text after substitution"
    )
    
    # Statistics
    variables_found: int = Field(
        default=0,
        description="Number of variables found",
        ge=0
    )
    variables_resolved: int = Field(
        default=0,
        description="Number of variables successfully resolved",
        ge=0
    )
    variables_unresolved: int = Field(
        default=0,
        description="Number of variables that could not be resolved",
        ge=0
    )
    
    # Details
    resolved_variables: List[Variable] = Field(
        default_factory=list,
        description="List of successfully resolved variables"
    )
    unresolved_variables: List[Variable] = Field(
        default_factory=list,
        description="List of unresolved variables"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Errors encountered during substitution"
    )

    def has_unresolved(self) -> bool:
        """Check if there are unresolved variables."""
        return self.variables_unresolved > 0

    def has_errors(self) -> bool:
        """Check if errors occurred."""
        return len(self.errors) > 0

    def is_modified(self) -> bool:
        """Check if text was modified."""
        return self.original_text != self.substituted_text


# ============================================================================
# Validation Result
# ============================================================================


class ValidationResult(BaseModel):
    """Result of variable validation (checking for undefined variables).
    
    Used for validating documents before applying substitution.
    """

    model_config = ConfigDict(extra="ignore")

    valid: bool = Field(
        description="Whether all variables can be resolved"
    )
    file_path: Optional[Path] = Field(
        default=None,
        description="Path to validated file (if applicable)"
    )
    
    # Statistics
    total_variables: int = Field(
        default=0,
        description="Total number of variables found",
        ge=0
    )
    valid_variables: int = Field(
        default=0,
        description="Number of valid variables",
        ge=0
    )
    invalid_variables: int = Field(
        default=0,
        description="Number of invalid variables",
        ge=0
    )
    
    # Details
    undefined_variables: List[Variable] = Field(
        default_factory=list,
        description="Variables that cannot be resolved"
    )
    invalid_syntax: List[str] = Field(
        default_factory=list,
        description="Variables with invalid syntax"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Validation warnings (non-fatal)"
    )

    def get_undefined_paths(self) -> Set[str]:
        """Get set of undefined variable paths.
        
        Returns:
            Set of paths like "org.missing_field"
        """
        return {
            f"{var.scope.value}.{var.path}"
            for var in self.undefined_variables
        }


# ============================================================================
# Conditional Rendering
# ============================================================================


class Condition(BaseModel):
    """Conditional rendering condition.
    
    Syntax:
        {{#if variable}}content{{/if}}
        {{#unless variable}}content{{/unless}}
        {{#if variable == value}}content{{/if}}
        {{#if variable != value}}content{{else}}alt{{/if}}
    
    Note: This is a placeholder for future conditional rendering support.
    Not required for MVP but designed for extensibility.
    """

    model_config = ConfigDict(extra="ignore")

    condition_type: str = Field(
        description="Type of condition (if/unless/eq/ne/gt/lt)"
    )
    variable: Variable = Field(
        description="Variable being tested"
    )
    comparison_value: Optional[str] = Field(
        default=None,
        description="Value to compare against (for eq/ne/gt/lt)"
    )
    content: str = Field(
        description="Content to render if condition is true"
    )
    else_content: Optional[str] = Field(
        default=None,
        description="Content to render if condition is false"
    )

    def evaluate(self, context: VariableContext) -> str:
        """Evaluate condition and return appropriate content.
        
        Args:
            context: Variable resolution context
            
        Returns:
            Content to render based on condition evaluation
        """
        # Resolve variable
        value = context.resolve(self.variable)
        
        # Evaluate condition
        result = False
        
        if self.condition_type == "if":
            # Truthy check
            result = bool(value)
        
        elif self.condition_type == "unless":
            # Falsy check
            result = not bool(value)
        
        elif self.condition_type == "eq":
            # Equality check
            result = value == self.comparison_value
        
        elif self.condition_type == "ne":
            # Inequality check
            result = value != self.comparison_value
        
        elif self.condition_type == "gt":
            # Greater than (numeric)
            try:
                result = float(value) > float(self.comparison_value)
            except (ValueError, TypeError):
                result = False
        
        elif self.condition_type == "lt":
            # Less than (numeric)
            try:
                result = float(value) < float(self.comparison_value)
            except (ValueError, TypeError):
                result = False
        
        # Return appropriate content
        if result:
            return self.content
        elif self.else_content is not None:
            return self.else_content
        else:
            return ""


# ============================================================================
# Preview/Diff Support
# ============================================================================


class SubstitutionChange(BaseModel):
    """Represents a single substitution change for preview/diff.
    
    Shows before/after for each variable substitution.
    """

    model_config = ConfigDict(extra="ignore")

    line_number: int = Field(
        description="Line number where change occurs (1-based)",
        ge=1
    )
    variable: Variable = Field(
        description="Variable being substituted"
    )
    before: str = Field(
        description="Text before substitution (with variable)"
    )
    after: str = Field(
        description="Text after substitution (with resolved value)"
    )
    resolved_value: Optional[str] = Field(
        default=None,
        description="Resolved variable value"
    )


class SubstitutionPreview(BaseModel):
    """Preview of substitution changes before applying.
    
    Used for dry-run mode to show what would change.
    """

    model_config = ConfigDict(extra="ignore")

    file_path: Path = Field(
        description="Path to file being previewed"
    )
    total_changes: int = Field(
        default=0,
        description="Total number of changes",
        ge=0
    )
    changes: List[SubstitutionChange] = Field(
        default_factory=list,
        description="List of changes"
    )
    unresolved_variables: List[Variable] = Field(
        default_factory=list,
        description="Variables that would not be resolved"
    )

    def has_unresolved(self) -> bool:
        """Check if there are unresolved variables."""
        return len(self.unresolved_variables) > 0

    def would_modify(self) -> bool:
        """Check if file would be modified."""
        return self.total_changes > 0


# ============================================================================
# Batch Operations
# ============================================================================


class BatchSubstitutionResult(BaseModel):
    """Result of batch substitution across multiple files.
    
    Provides summary of operations across all files.
    """

    model_config = ConfigDict(extra="ignore")

    success: bool = Field(
        description="Whether all substitutions succeeded"
    )
    
    # File statistics
    files_processed: int = Field(
        default=0,
        description="Number of files processed",
        ge=0
    )
    files_modified: int = Field(
        default=0,
        description="Number of files modified",
        ge=0
    )
    files_skipped: int = Field(
        default=0,
        description="Number of files skipped",
        ge=0
    )
    files_failed: int = Field(
        default=0,
        description="Number of files with errors",
        ge=0
    )
    
    # Variable statistics
    total_variables: int = Field(
        default=0,
        description="Total variables found across all files",
        ge=0
    )
    total_resolved: int = Field(
        default=0,
        description="Total variables resolved",
        ge=0
    )
    total_unresolved: int = Field(
        default=0,
        description="Total variables unresolved",
        ge=0
    )
    
    # Details
    file_results: Dict[str, SubstitutionResult] = Field(
        default_factory=dict,
        description="Per-file substitution results"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Errors encountered"
    )

    def has_unresolved(self) -> bool:
        """Check if any files have unresolved variables."""
        return self.total_unresolved > 0

    def has_errors(self) -> bool:
        """Check if any errors occurred."""
        return len(self.errors) > 0 or self.files_failed > 0
