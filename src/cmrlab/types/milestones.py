from pydantic import BaseModel
from typing import Optional, List

class MilestoneModel(BaseModel):
    """Milestone data model"""

    """Milestone title"""
    title: str = ""

    """Milestone repository milestone"""
    description: Optional[str] = None

    class Config:
        extra = "forbid"

class MilestoneCollection(BaseModel):
    """List of MilestoneModel objects"""
    
    items: List[MilestoneModel] = []
