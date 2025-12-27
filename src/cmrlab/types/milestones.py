from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List

class MilestoneModel(BaseModel):
    """Milestone data model"""

    model_config = ConfigDict(extra="forbid")

    """Milestone title"""
    title: str = ""

    """Milestone repository milestone"""
    description: Optional[str] = None

class MilestoneCollection(BaseModel):
    """List of MilestoneModel objects"""

    items: List[MilestoneModel] = Field(default_factory=list)
