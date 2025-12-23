from pydantic import BaseModel, ConfigDict
from typing import Optional


class RepoModel(BaseModel):
    """Repository data model."""

    model_config = ConfigDict(extra='ignore')

    """Repository name"""
    name: str = ""

    """Parent repository name"""
    parent: str = ""

    """Repository template"""
    template: str = ""

    """Repository path"""
    path: str = ""

    """Repository depth level related to root organization"""
    level: int = 0

    """Repository only exists for planning; it is not yet created."""
    is_planned: bool = False

    """Repository is used as template"""
    is_template: bool = False
