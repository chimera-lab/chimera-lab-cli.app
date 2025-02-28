from typing_extensions import Annotated
from typing import Optional
from typer import Typer, Argument, Exit, Context
from os import getenv
from walker import Walker
from cli.wd import wd
from cli.graph import graph

class ChimeraLab(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_typer(wd)
        self.add_typer(graph)

if __name__ == "__main__":
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs"
    )
    app()
