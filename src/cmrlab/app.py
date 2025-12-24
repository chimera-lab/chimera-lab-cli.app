from typer import Typer
from typing import Any
from cmrlab.cwd import cwd
from cmrlab.repo import repo
from cmrlab.docs import docs
from cmrlab.org import org
from cmrlab.template import template

"""Env variable name with the fallback path"""
config = "./.chimera-lab/config/repos.json"


"""Chimera-lab CLI app"""
class ChimeraLab(Typer):
    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.add_typer(cwd)
        self.add_typer(repo)
        self.add_typer(docs)
        self.add_typer(org)
        self.add_typer(template)
