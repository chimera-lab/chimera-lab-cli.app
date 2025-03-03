from typer import Typer
"""Env variable name with the fallback path
"""
config = "./.chimera-lab/config/repos.json"

class ChimeraLab(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from cli.wd import wd
        self.add_typer(wd)
        from cli.graph import graph
        self.add_typer(graph)
