"""Typed models for service layer outputs.

This module defines Pydantic v2 models for service responses,
replacing untyped Dict[str, Any] returns with structured types.
"""

from typing import List, Optional, Set
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Template Detection Models
# ============================================================================

class TemplateDetectionResult(BaseModel):
    """Result of template detection for a repository.
    
    Captures the detected template name and the method used for detection.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    template_name: Optional[str] = Field(
        default=None,
        description="Detected template name (e.g., 'topic.template')"
    )
    detection_method: Optional[str] = Field(
        default=None,
        description="Method used: 'suffix', 'git_config', 'github_api', 'metadata', 'manual'"
    )
    confidence: str = Field(
        default="unknown",
        description="Confidence level: 'high', 'medium', 'low', 'unknown'"
    )
    
    @property
    def detected(self) -> bool:
        """Check if template was successfully detected."""
        return self.template_name is not None


# ============================================================================
# Markdown Validation Models
# ============================================================================

class MarkdownStructureReport(BaseModel):
    """Report of markdown structure validation against a template.
    
    Compares markdown files between repository and template.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    missing: List[Path] = Field(
        default_factory=list,
        description="Files in template but missing from repository"
    )
    extra: List[Path] = Field(
        default_factory=list,
        description="Files in repository but not in template"
    )
    matching: List[Path] = Field(
        default_factory=list,
        description="Files present in both repository and template"
    )
    template_count: int = Field(
        default=0,
        description="Total files in template"
    )
    repo_count: int = Field(
        default=0,
        description="Total files in repository"
    )
    
    @property
    def is_valid(self) -> bool:
        """Check if structure is valid (no missing files)."""
        return len(self.missing) == 0


class FileHeaderReport(BaseModel):
    """Report of header validation for a single markdown file.
    
    Compares headers between repository file and template file.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    file_path: Path = Field(
        description="Relative path to the file being validated"
    )
    template_headers: List[str] = Field(
        default_factory=list,
        description="Headers from template file"
    )
    repo_headers: List[str] = Field(
        default_factory=list,
        description="Headers from repository file"
    )
    missing_headers: List[str] = Field(
        default_factory=list,
        description="Headers in template but missing from repository"
    )
    
    @property
    def is_valid(self) -> bool:
        """Check if file has all required headers."""
        return len(self.missing_headers) == 0


# ============================================================================
# Git Operation Models
# ============================================================================

class GitCommandResult(BaseModel):
    """Result of a git command execution.
    
    Captures stdout, stderr, and exit code from git operations.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    command: str = Field(
        description="Git command that was executed"
    )
    returncode: int = Field(
        description="Exit code (0 = success)"
    )
    stdout: str = Field(
        default="",
        description="Standard output from command"
    )
    stderr: str = Field(
        default="",
        description="Standard error from command"
    )
    timeout: bool = Field(
        default=False,
        description="Whether command timed out"
    )
    
    @property
    def success(self) -> bool:
        """Check if command succeeded."""
        return self.returncode == 0 and not self.timeout
    
    @property
    def output(self) -> str:
        """Get combined output (stdout + stderr)."""
        return self.stdout + self.stderr


class RepoInitResult(BaseModel):
    """Result of repository initialization.
    
    Captures the outcome of initializing chimera-lab structure.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    repo_path: Path = Field(
        description="Path to the initialized repository"
    )
    template: str = Field(
        description="Template used for initialization"
    )
    structure_created: bool = Field(
        default=False,
        description="Whether .chimera-lab structure was created"
    )
    files_copied: int = Field(
        default=0,
        description="Number of files copied from template"
    )
    validation_passed: bool = Field(
        default=True,
        description="Whether validation passed after initialization"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Warning messages during initialization"
    )
    
    @property
    def success(self) -> bool:
        """Check if initialization succeeded."""
        return self.validation_passed and len(self.warnings) == 0


# ============================================================================
# Organization Models
# ============================================================================

class OrgStatsResult(BaseModel):
    """Statistics about an organization's repositories.
    
    Provides summary metrics for organization analysis.
    """
    
    model_config = ConfigDict(extra='ignore')
    
    total_repos: int = Field(
        default=0,
        description="Total number of repositories"
    )
    by_template: dict[str, int] = Field(
        default_factory=dict,
        description="Repository count by template type"
    )
    by_level: dict[int, int] = Field(
        default_factory=dict,
        description="Repository count by hierarchy level"
    )
    template_repos: int = Field(
        default=0,
        description="Number of template repositories"
    )
    planned_repos: int = Field(
        default=0,
        description="Number of planned repositories"
    )


# ============================================================================
# Submodule Operation Models
# ============================================================================

class SubmoduleInfo(BaseModel):
    """Information about a git submodule."""
    
    model_config = ConfigDict(extra='ignore')
    
    path: Path = Field(
        description="Relative path of the submodule from repository root"
    )
    branch: str = Field(
        default="?",
        description="Current branch of the submodule"
    )
    commit: str = Field(
        default="?",
        description="Current commit hash (short)"
    )
    dirty: bool = Field(
        default=False,
        description="Whether the submodule has uncommitted changes"
    )
    ahead: int = Field(
        default=0,
        description="Number of commits ahead of origin"
    )
    behind: int = Field(
        default=0,
        description="Number of commits behind origin"
    )
    error: str = Field(
        default="",
        description="Error message if status check failed"
    )


class SubmoduleUpdateResult(BaseModel):
    """Result of updating a single submodule."""
    
    model_config = ConfigDict(extra='ignore')
    
    path: Path = Field(
        description="Relative path of the submodule"
    )
    status: str = Field(
        description="Status message: 'Updated', 'Error: ...', etc."
    )
    success: bool = Field(
        default=True,
        description="Whether the update succeeded"
    )


class SubmoduleCommitResult(BaseModel):
    """Result of committing changes in a single submodule."""
    
    model_config = ConfigDict(extra='ignore')
    
    path: Path = Field(
        description="Relative path of the submodule"
    )
    status: str = Field(
        description="Status message: 'Committed', 'Clean', 'Error: ...', etc."
    )
    success: bool = Field(
        default=True,
        description="Whether the commit succeeded"
    )
    pushed: bool = Field(
        default=False,
        description="Whether changes were pushed to remote"
    )


class SubmoduleSyncResult(BaseModel):
    """Result of syncing a single submodule (update + commit + push)."""
    
    model_config = ConfigDict(extra='ignore')
    
    path: Path = Field(
        description="Relative path of the submodule"
    )
    update_status: str = Field(
        description="Status of the update operation"
    )
    commit_status: str = Field(
        description="Status of the commit operation"
    )
    success: bool = Field(
        default=True,
        description="Whether the entire sync succeeded"
    )
