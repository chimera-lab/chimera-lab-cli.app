"""Validation result models for documentation checks."""

from typing import List, Optional
from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    """Single validation finding with severity and location."""

    severity: str = Field(description="Severity level, e.g., ERROR or WARNING")
    check_type: str = Field(description="Validation category, e.g., README, LINK")
    file_path: str = Field(description="Path of the file with the issue")
    line_number: Optional[int] = Field(default=None, description="Line number if available")
    message: str = Field(description="Human-friendly description of the issue")
    fixable: bool = Field(default=False, description="Whether this issue can be auto-fixed")


class ValidationResult(BaseModel):
    """Aggregated validation output."""

    issues: List[ValidationIssue] = Field(default_factory=list)
    total_errors: int = 0
    total_warnings: int = 0
