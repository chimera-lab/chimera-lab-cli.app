from pydantic import BaseModel, ConfigDict, Field
from pydantic_extra_types.color import Color
from typing import Optional, List

class LabelModel(BaseModel):
    """Label data model"""

    model_config = ConfigDict(
        extra="forbid",
        json_encoders={Color: lambda c: c.as_hex()},  # type: ignore[arg-type]
    )

    """Label name"""
    name: str = ""

    """Label Label"""
    description: Optional[str] = None

    """Label color"""
    color: Optional[Color] = None

class LabelCollection(BaseModel):
    """List of LabelModel objects"""

    items: List[LabelModel] = Field(default_factory=list)
