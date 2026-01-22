from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

class LocalIssueModel(BaseModel):
    """Local issue model for repository-specific issues."""
    
    model_config = ConfigDict(extra="forbid")
    
    id: int = Field(..., description="Issue ID")
    title: str = Field(..., description="Issue title")
    milestone: Optional[str] = Field(None, description="Issue milestone")
    estimate_hours: Optional[int] = Field(None, description="Estimation in hours")
    labels: List[str] = Field(default_factory=list, description="Issue labels")
    assignees: List[str] = Field(default_factory=list, description="Issue assignees")
    body: Optional[str] = Field(None, description="Issue body/description")
    state: str = Field(default="open", description="Issue state (open/closed)")
    is_created: bool = Field(default=False, description="Whether created on GitHub")
    github_id: Optional[int] = Field(None, description="GitHub issue number")
    modified: bool = Field(default=False, description="Whether issue has local modifications")

class IssueCollection(BaseModel):
    """Issues collection with org-wide and local issues.
    
    Structure:
        {
            "org": ["default", "app"],  # References to org groups
            "local": [...]               # Local issues
        }
    """
    
    model_config = ConfigDict(extra="ignore")
    
    org: List[str] = Field(
        default_factory=list, 
        description="References to organization-wide issue groups"
    )
    local: List[LocalIssueModel] = Field(
        default_factory=list,
        description="Local repository-specific issues"
    )
