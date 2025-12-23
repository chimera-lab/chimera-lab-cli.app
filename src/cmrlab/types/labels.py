from pydantic import BaseModel
from pydantic_extra_types.color import Color
from typing import Optional, List

class LabelModel(BaseModel):
    """Label data model"""

    """Label name"""
    name: str = ""

    """Label Label"""
    description: Optional[str] = None

    """Label color"""
    color: Optional[Color] = None

    class Config:
        extra = "forbid"
        json_encoders = { Color: lambda c: c.as_hex() } #type: ignore

class LabelCollection(BaseModel):
    """List of LabelModel objects"""

    items: List[LabelModel] = []
