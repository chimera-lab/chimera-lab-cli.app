from pydantic import BaseModel

class RepoModel(BaseModel):
    """Repository data model"""


    """Repository Name"""
    name: str = ""
    """Parent Repository Name"""
    parent: str = ""
    """Repository Template"""
    template: str = ""
    """Repository Path"""
    path: str = ""
    """Repository depth level related to root organization"""
    level: int = 0
    """Repository only exists for planning. It is not yet created."""
    is_planned: bool = False
    """Repository is used as template"""
    is_template: bool = False

    def __init__(
            self,
            name: str,
            parent: str,
            template: str = "",
            path: str = "",
            level: int = 0,
            is_planned: bool = True,
            is_template: bool = False
    ) -> None :
        self.name = name
        self.parent = parent
        self.template = template
        self.path = path
        self.level = level
        self.is_planned = is_planned
        self.is_template = is_template
