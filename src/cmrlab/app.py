from typer import Typer
from cmrlab.graph import graph
from cmrlab.wd import wd

"""Env variable name with the fallback path
"""
config = "./.chimera-lab/config/repos.json"

class ChimeraLab(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_typer(wd)
        self.add_typer(graph)
