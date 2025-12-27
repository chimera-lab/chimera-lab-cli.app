from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

class IssueModel(BaseModel):
    """Issue data model"""

    model_config = ConfigDict(extra="forbid")

    """Issue title"""
    title: str = ""

    """Issue ID"""
    id: Optional[int] = None

    """Issue repository milestone"""
    milestone: Optional[str] = None

    """Issue estimation in hours"""
    estimate_hours: Optional[int] = None

    """Issue estimation in hours"""
    is_created: bool = False

    """Issue labels"""
    labels: List[str] = Field(default_factory=list)

    """Issue assignees"""
    assignees: List[str] = Field(default_factory=list)

class IssueCollection(BaseModel):
    """List of IssueModel objects"""

    items: List[IssueModel] = Field(default_factory=list)
