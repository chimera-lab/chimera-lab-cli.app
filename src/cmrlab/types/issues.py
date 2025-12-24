from pydantic import BaseModel, Field
from typing import Optional, List

class IssueModel(BaseModel):
    """Issue data model"""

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

    class Config:
        extra = "forbid"

class IssueCollection(BaseModel):
    """List of IssueModel objects"""
    
    items: List[IssueModel] = []
